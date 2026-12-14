# HZZ and StudentPosao scraper on a local machine

HZZ (burzarada.hzz.hr) does not accept connections from Render, in Oregon or in Frankfurt, and StudentPosao's Cloudflare is stricter towards cloud addresses. Render therefore runs only `posao,mojposao` (see `infra/scraper.Dockerfile`). These two sources run on a computer in Croatia through a systemd user timer: daily at 09:00, or soon after startup if the computer was off.

It reads `DATABASE_URL` from `backend/.env`. If SMTP_* and NOTIFY_EMAIL are also there, alerts and new-ad emails are sent. Otherwise a failed run only shows a desktop notification.

Install:

    ln -sf ~/jobsrh/infra/local-scraper/transparent-scraper.{service,timer} ~/.config/systemd/user/
    systemctl --user daemon-reload
    systemctl --user enable --now transparent-scraper.timer
    loginctl enable-linger "$USER"   # optional: also runs when you are not logged in

Check:

    systemctl --user list-timers transparent-scraper.timer
    journalctl --user -u transparent-scraper -n 50
    systemctl --user start transparent-scraper   # run it now
