#!/usr/bin/env python3
"""Fetch the sources you chose, keep only new items, dedupe, write a candidate list.

The model does the judging (which item matters to you and why). This script does the
mechanical part so the model never reads the same story twice:
  - fetches RSS 2.0 and Atom feeds (Reddit, YouTube channels, Substack, most blogs and
    GitHub releases all expose one), with a timeout and one retry per source,
  - keeps items published inside the window (default 36 h),
  - canonicalises URLs (drops utm_*, ref, fbclid, fragments, trailing slash),
  - merges near-duplicate titles across sources (token Jaccard >= 0.75) and keeps the
    copy from the higher-weight source, counting how many sources carried it,
  - skips items already sent in an earlier digest (seen-state file, 30 days),
  - records a status per source (ok / empty / failed + reason) so a dead feed shows up
    in the digest instead of silently shrinking it.

Usage:
  python3 fetch_sources.py --sources sources.json --out state/2026-03-02-candidates.json
  python3 fetch_sources.py --sources sources.json --offline examples/feeds --out c.json
  python3 fetch_sources.py --sources sources.json --out c.json --mark-seen   # after sending
  python3 fetch_sources.py --mark-seen-from c.json --seen state/seen.json    # mark later

sources.json: {"window_hours": 36, "max_items": 40, "sources": [
   {"name": "Hacker News front", "url": "https://hnrss.org/frontpage", "weight": 2,
    "tags": ["tech"]}, ...]}
Optional tuning keys in the same file (defaults in templates/sources.example.json):
   dedupe_threshold 0.75, seen_keep_days 30, stop_words [...], drop_query_params "regex".
--config PATH reads the same tuning keys from another JSON file; it wins over sources.json.
--offline DIR reads DIR/<slug-of-name>.xml instead of the network (tests, examples).
A source whose url is "file:items.json" reads a JSON list of items (for scrapers).
Exit: 0 ok, 1 every source failed, 2 bad arguments.
"""
import argparse, datetime as dt, email.utils, hashlib, json, re, sys, time, urllib.error, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

UA = "daily-briefing-agent/0.1 (+personal digest)"
DROP_Q = re.compile(r"^(utm_.*|ref|ref_src|fbclid|gclid|mc_cid|mc_eid|si|igshid)$", re.I)
STOP = set("a an the of to in on for and or with is are was be by at from as this that how why what new".split())
CFG = {"dedupe_threshold": 0.75, "seen_keep_days": 30}


def read_config(path):
    """--config file: must exist and be a JSON object, else one line and exit 2."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        print(f"config: cannot read {path}: {e}", file=sys.stderr)
        sys.exit(2)
    if not isinstance(data, dict):
        print(f"config: {path} must hold a JSON object", file=sys.stderr)
        sys.exit(2)
    return data


def apply_config(data):
    """Tuning keys from sources.json or --config. Missing keys keep the built-in default,
    unknown keys are ignored, a bad value is one line and exit 2."""
    global STOP, DROP_Q
    try:
        if "dedupe_threshold" in data:
            v = float(data["dedupe_threshold"])
            if not 0 < v <= 1:
                raise ValueError("dedupe_threshold must be above 0 and at most 1")
            CFG["dedupe_threshold"] = v
        if "seen_keep_days" in data:
            v = float(data["seen_keep_days"])
            if v <= 0:
                raise ValueError("seen_keep_days must be above 0")
            CFG["seen_keep_days"] = v
        if "stop_words" in data:
            if not isinstance(data["stop_words"], list):
                raise ValueError("stop_words must be a list of words")
            STOP = {str(w).lower() for w in data["stop_words"]}
        if "drop_query_params" in data:
            DROP_Q = re.compile(str(data["drop_query_params"]), re.I)
    except (TypeError, ValueError, re.error) as e:
        print(f"config: {e}", file=sys.stderr)
        sys.exit(2)


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def canon(url):
    try:
        u = urllib.parse.urlsplit(url.strip())
    except ValueError:
        return url.strip()
    q = [(k, v) for k, v in urllib.parse.parse_qsl(u.query) if not DROP_Q.match(k)]
    path = u.path.rstrip("/") or "/"
    return urllib.parse.urlunsplit((u.scheme.lower(), u.netloc.lower().removeprefix("www."), path,
                                    urllib.parse.urlencode(q), ""))


def tokens(title):
    return {w for w in re.findall(r"[a-z0-9]+", title.lower()) if w not in STOP and len(w) > 1}


def jaccard(a, b):
    return len(a & b) / len(a | b) if a and b else 0.0


def parse_date(s):
    if not s:
        return None
    s = s.strip()
    try:
        d = email.utils.parsedate_to_datetime(s)
    except (TypeError, ValueError):
        try:
            d = dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
        except ValueError:
            return None
    if d.tzinfo is None:
        d = d.replace(tzinfo=dt.timezone.utc)
    return d


def strip_html(s):
    s = re.sub(r"<[^>]+>", " ", s or "")
    return re.sub(r"\s+", " ", s).strip()


def parse_feed(xml_text):
    root = ET.fromstring(xml_text)
    items = []
    for it in root.iter():
        tag = it.tag.split("}")[-1]
        if tag not in ("item", "entry"):
            continue
        def get(*names):
            for name in names:
                el = next((c for c in it if c.tag.split("}")[-1] == name), None)
                if el is not None:
                    return el
            return None
        t = get("title")
        link_el = get("link")
        link = ""
        if link_el is not None:
            link = link_el.get("href") or (link_el.text or "")
        date_el = get("pubDate", "published", "updated", "date")
        summ = get("description", "summary", "content")
        items.append({"title": strip_html(t.text if t is not None else ""), "url": link.strip(),
                      "published": parse_date(date_el.text if date_el is not None else ""),
                      "summary": strip_html(summ.text if summ is not None else "")[:400]})
    return items


def fetch(url):
    last = None
    for attempt in (1, 2):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=20) as r:
                return r.read().decode("utf-8", errors="replace")
        except (urllib.error.URLError, OSError) as e:
            last = e
            time.sleep(2)
    raise RuntimeError(str(last))


def load_items_file(path, sources_file):
    """A source with url "file:items.json" reads a JSON list of {title,url,published,summary}.
    Lets any scraper or connector feed the digest without speaking RSS."""
    p = Path(path)
    if not p.is_absolute():
        p = Path(sources_file).resolve().parent / p
    rows = json.loads(p.read_text(encoding="utf-8"))
    if not isinstance(rows, list):
        raise ValueError("file source must be a JSON list")
    return [{"title": str(r.get("title", "")).strip(), "url": r.get("url", ""),
             "published": parse_date(r.get("published")), "summary": str(r.get("summary", ""))[:400]}
            for r in rows]


def load_json(p, default):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def mark_seen(items, seen_path, keep_days=None):
    keep_days = CFG["seen_keep_days"] if keep_days is None else keep_days
    seen = load_json(seen_path, {})
    now = dt.datetime.now(dt.timezone.utc)
    for it in items:
        seen[it["id"]] = now.isoformat(timespec="seconds")
    cutoff = now - dt.timedelta(days=keep_days)
    seen = {k: v for k, v in seen.items() if dt.datetime.fromisoformat(v) >= cutoff}
    Path(seen_path).parent.mkdir(parents=True, exist_ok=True)
    Path(seen_path).write_text(json.dumps(seen, indent=0), encoding="utf-8")
    return len(seen)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sources")
    ap.add_argument("--out")
    ap.add_argument("--seen", default="state/seen.json")
    ap.add_argument("--offline", help="read <dir>/<slug>.xml instead of fetching")
    ap.add_argument("--now", help="ISO time to treat as now (tests)")
    ap.add_argument("--mark-seen", action="store_true", help="mark the written items as seen right away")
    ap.add_argument("--mark-seen-from", help="mark items of an existing candidates file as seen, then exit")
    ap.add_argument("--config", help="JSON with tuning keys (dedupe_threshold, seen_keep_days, stop_words, "
                                     "drop_query_params); wins over the same keys in --sources")
    a = ap.parse_args()
    extra = read_config(a.config) if a.config else {}

    if a.mark_seen_from:
        src_cfg = load_json(a.sources, {}) if a.sources else {}
        apply_config({**(src_cfg if isinstance(src_cfg, dict) else {}), **extra})
        items = load_json(a.mark_seen_from, {}).get("items", [])
        print(f"seen-state now holds {mark_seen(items, a.seen)} ids")
        return 0
    if not a.sources or not a.out:
        ap.error("--sources and --out are required")

    cfg = load_json(a.sources, None)
    if not cfg or "sources" not in cfg:
        print(f"cannot read sources from {a.sources}", file=sys.stderr)
        return 2
    apply_config({**cfg, **extra})
    now = dt.datetime.fromisoformat(a.now) if a.now else dt.datetime.now(dt.timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=dt.timezone.utc)
    window = dt.timedelta(hours=float(cfg.get("window_hours", 36)))
    seen = load_json(a.seen, {})
    status, pool = [], []

    for src in cfg["sources"]:
        name = src["name"]
        try:
            if src["url"].startswith("file:"):
                raw = load_items_file(src["url"][5:], a.sources)
            elif a.offline:
                raw = parse_feed((Path(a.offline) / f"{slug(name)}.xml").read_text(encoding="utf-8"))
            else:
                raw = parse_feed(fetch(src["url"]))
        except (OSError, RuntimeError, ValueError, ET.ParseError) as e:
            status.append({"source": name, "status": "failed", "reason": str(e)[:160]})
            continue
        fresh = [i for i in raw if i["url"] and (i["published"] is None or now - i["published"] <= window)]
        new = 0
        for i in fresh:
            cu = canon(i["url"])
            iid = hashlib.sha1(cu.encode()).hexdigest()[:16]
            if iid in seen:
                continue
            new += 1
            pool.append({"id": iid, "title": i["title"], "url": cu, "source": name,
                         "weight": float(src.get("weight", 1)), "tags": src.get("tags", []),
                         "published": i["published"].isoformat() if i["published"] else None,
                         "summary": i["summary"], "also_in": []})
        status.append({"source": name, "status": "ok" if new else "empty",
                       "fetched": len(raw), "in_window": len(fresh), "new": new})

    # cross-source dedupe on titles
    pool.sort(key=lambda x: -x["weight"])
    kept = []
    for it in pool:
        tk = tokens(it["title"])
        dup = next((k for k in kept if k["url"] == it["url"] or jaccard(tk, tokens(k["title"])) >= CFG["dedupe_threshold"]), None)
        if dup:
            if it["source"] not in dup["also_in"] and it["source"] != dup["source"]:
                dup["also_in"].append(it["source"])
        else:
            kept.append(it)
    dupes = len(pool) - len(kept)
    kept.sort(key=lambda x: (x["weight"] + len(x["also_in"]), x["published"] or ""), reverse=True)
    kept = kept[: int(cfg.get("max_items", 40))]

    out = {"generated": now.isoformat(timespec="seconds"), "window_hours": window.total_seconds() / 3600,
           "sources": status, "items": kept,
           "dropped_as_duplicates": dupes}
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    failed = [s for s in status if s["status"] == "failed"]
    print(f"{len(kept)} candidates from {len(status) - len(failed)}/{len(status)} sources "
          f"({len(failed)} failed) -> {a.out}")
    for s in failed:
        print(f"  FAILED {s['source']}: {s['reason']}")
    if a.mark_seen:
        mark_seen(kept, a.seen)
    return 1 if status and len(failed) == len(status) else 0


if __name__ == "__main__":
    sys.exit(main())
