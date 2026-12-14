#!/bin/sh
# Desktop notifications for transparent-scraper.service.
#   notify.sh start  - when the run starts
#   notify.sh stop   - when it ends: duration, result, new ads per source
stamp="${XDG_RUNTIME_DIR:-/tmp}/transparent-scraper.start"
title="Transparent.hr scraper"

if [ "$1" = start ]; then
    date +%s > "$stamp"
    notify-send -i system-run "$title" "Pokrenut (HZZ, StudentPosao) u $(date +%H:%M)."
    exit 0
fi

secs=$(( $(date +%s) - $(cat "$stamp" 2>/dev/null || date +%s) ))
duration="$((secs / 3600))h $((secs % 3600 / 60))min"
[ "$secs" -lt 3600 ] && duration="$((secs / 60))min"

# "✅ HZZ gotovo! Pregledano 1500, s plaćom 900, novih 122." -> "HZZ: 122 novih"
summary=$(journalctl --user -o cat _SYSTEMD_INVOCATION_ID="$INVOCATION_ID" 2>/dev/null \
    | sed -n 's/^✅ \(.*\) gotovo!.*novih \([0-9]*\).*/\1: \2 novih/p')

if [ "$SERVICE_RESULT" = success ]; then
    notify-send -i emblem-default "$title" "Gotovo za $duration.
$summary"
else
    notify-send -u critical -i dialog-error "$title" "Nije uspio (trajao $duration).
$summary
Log: journalctl --user -u transparent-scraper"
fi
rm -f "$stamp"
