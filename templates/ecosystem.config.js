// PM2 config: runs one ticker every 30 minutes. Start with:
//   pm2 start templates/ecosystem.config.js && pm2 save
// autorestart is off on purpose: the ticker is a short job, not a daemon.
// cron_restart re-launches it on schedule; a crash shows up as a failed tick in
// `pm2 logs brief-ticker` and in the next summary, never as a silent gap.
module.exports = {
  apps: [
    {
      name: "brief-ticker",
      script: "skills/brief-ticker/scripts/ticker.py",
      args: "--config ticker.json",
      interpreter: "python3",
      cwd: __dirname + "/..",
      cron_restart: "*/30 * * * *",
      autorestart: false,
      windowsHide: true,
      env: {
        // Prefer exporting these in your shell profile over writing them here.
        TELEGRAM_BOT_TOKEN: process.env.TELEGRAM_BOT_TOKEN,
        TELEGRAM_CHAT_ID: process.env.TELEGRAM_CHAT_ID,
      },
    },
  ],
};
