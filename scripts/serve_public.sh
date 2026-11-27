#!/usr/bin/env bash
# Share the running Smog-KG app (:8810) via ngrok. Start scripts/run_app.sh first.
set -euo pipefail
curl -sf -m 3 http://127.0.0.1:8810/api/health >/dev/null || { echo "Server not running on :8810 - start scripts/run_app.sh first"; exit 1; }
pgrep -x ngrok >/dev/null || nohup ngrok http 8810 --log=stdout > /tmp/smogkg_ngrok.log 2>&1 &
for i in $(seq 1 20); do
  url=$(curl -s http://127.0.0.1:4040/api/tunnels | python3 -c "import sys,json;t=json.load(sys.stdin)['tunnels'];print(next(x['public_url'] for x in t if x['public_url'].startswith('https')))" 2>/dev/null) && [ -n "$url" ] && { echo "Public URL: $url"; exit 0; }
  sleep 1
done
echo "ngrok did not report a URL; see /tmp/smogkg_ngrok.log"; exit 1
