#!/bin/sh
while true; do
  xray run -c /app/config.json
  sleep 1
done &

python3 /app/app.py &

if [ -n "$CF_TOKEN" ]; then
  while true; do
    cloudflared tunnel --no-autoupdate run --token "$CF_TOKEN"
    sleep 2
  done &
fi

sleep 1
exec python3 /app/proxy_wrapper.py
