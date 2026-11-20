# Feed URL patterns (no API key needed)

| Source type | URL pattern | Notes |
|---|---|---|
| Any blog | look for `/feed`, `/rss`, `/atom.xml`, `/index.xml`, or `<link rel="alternate" type="application/rss+xml">` in the page head | most CMSs expose one |
| Substack | `https://NAME.substack.com/feed` | full posts |
| Reddit subreddit | `https://www.reddit.com/r/NAME/top/.rss?t=day` | send a real User-Agent; the script does |
| Reddit search | `https://www.reddit.com/search.rss?q=QUERY&sort=new` | |
| Hacker News | `https://hnrss.org/frontpage?points=150` or `https://hnrss.org/newest?q=QUERY` | third-party, free |
| GitHub releases | `https://github.com/OWNER/REPO/releases.atom` | best signal for tools you depend on |
| GitHub commits | `https://github.com/OWNER/REPO/commits/BRANCH.atom` | noisy, use weight 1 |
| YouTube channel | `https://www.youtube.com/feeds/videos.xml?channel_id=ID` | ID starts with `UC` |
| YouTube playlist | `https://www.youtube.com/feeds/videos.xml?playlist_id=ID` | |
| Google News query | `https://news.google.com/rss/search?q=QUERY&hl=en` | wide, use tight queries |
| Product Hunt | `https://www.producthunt.com/feed` | |
| Medium tag | `https://medium.com/feed/tag/TAG` | |

## Weights

- **3 always show:** a competitor's changelog, a tool you are built on. Shown even when the score is low, flagged as "watch".
- **2 must-read:** a few high-signal newsletters.
- **1 normal:** broad sources. Most of your list.

## Keeping the list healthy

- Start with 5 to 10 sources. More sources means more dedupe work and lower average quality.
- A source that produced zero kept signals in 30 days is a candidate for removal. The weekly review asks.
- A source failing 3 days in a row gets fixed or removed. Do not leave it red.

## Sources without feeds

Write a small script that outputs the same item shape the fetcher produces (`title`, `url`, `published`, `summary`) into a JSON file, run it as a ticker step before `signals`, and point a source at it with `"url": "file:path/to/items.json"`. The fetcher reads `file:` URLs as a JSON list of items.
