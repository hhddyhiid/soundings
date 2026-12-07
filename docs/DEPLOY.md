# Deploying Soundings (for the operator)

The app is one Python process with no dependencies. It serves the last
`report.json` and, optionally, measures mints on demand.

## 1. Build the report once

```bash
./run.sh demo                  # deterministic snapshot → demo_output/
# or, for a live snapshot at deploy time:
python3 -m soundings scan --live --out live_output
```

`demo_output/` holds only what `./run.sh demo` produces: the deterministic
replay that CI compares byte-for-byte, and what `serve --out demo_output`
reads. A live run writes `live_output/` and is kept beside it, never over it —
a deploy-time scan must not replace the reproducible baseline the README and the
demo video quote.

Commit or upload `demo_output/` with the code: the dashboard reads
`demo_output/report.json`.

## 2. Run it behind a path prefix

The reference deployment lives at `https://check.amerb.com/soundings/`. Two
settings make that work:

```bash
SOUNDINGS_BASE_PATH=/soundings \
PORT=8000 \
python3 -m soundings serve --host 127.0.0.1 --out demo_output
```

- `PORT` (or `SOUNDINGS_PORT`) is read when `--port` is not given — hosting
  platforms set it.
- `SOUNDINGS_BASE_PATH` (or `--base-path`) puts the prefix on the mint-box form
  action and on the "back to the desk" link. Without it, a proxy that forwards
  `/soundings/scan` will get a form posting to `/scan` and a 404.

Reverse-proxy example (nginx):

```nginx
location /soundings/ {
    proxy_pass http://127.0.0.1:8000/;
    proxy_set_header Host $host;
    # Overwrite, never append: the app rate-limits per visitor using this header,
    # and the append form keeps whatever the client sent, so a visitor could
    # spoof a new address per request and bypass the limit (v6).
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-For $remote_addr;
    proxy_read_timeout 120s;
}
```

The app accepts both the prefixed path and the stripped path, so either proxy
style works. Bind the app to `127.0.0.1` (as above): if the port is reachable
directly, the rate limit keys on the socket address and the headers above never
come into play.

If the site sits behind Cloudflare as well, Cloudflare sets `CF-Connecting-IP`;
keep nginx's overwrite for `X-Forwarded-For` and `X-Real-IP` so a client cannot
inject either, and make sure only Cloudflare's ranges can reach the origin.

## 3. The mint box

`serve` enables the box by default and measures **live** (`Settings.from_env(mode="live")`),
so the deployment needs outbound HTTPS to GeckoTerminal, Jupiter and Solana RPC.
A live scan takes 5–30 seconds; the server is threaded, so one slow scan does not
block other visitors. Results are cached for 5 minutes and limited to 12 scans
per client address per hour:

```bash
python3 -m soundings serve --no-scan          # report only, no outbound calls
python3 -m soundings serve --offline-scan     # box replays fixtures (demo only)
```

If the host has no outbound access, deploy with `--no-scan`; the rest of the
product works.

## 4. Health and checks after deploy

```bash
curl -s https://check.amerb.com/soundings/health
# {"ok": true, "version": "0.6.10", "generated_at": "...", "mode": "offline"}

curl -sI https://check.amerb.com/soundings/ | grep -i 'content-security-policy\|x-content-type'
curl -s  https://check.amerb.com/soundings/api/report | python3 -m json.tool | head
curl -s "https://check.amerb.com/soundings/scan?mint=6GmAFSYs4gk3FDao5FzzySQpPZaWsa4rUJHacpMpUNgx" | head
```

Expected: `200` and the desk on `/soundings/`; the form action and back link
carry `/soundings`; `/soundings/scan?mint=<valid mint>` returns a measured page
(or a clear error, never a traceback).

## 5. Updating

```bash
git pull
./run.sh demo
# restart the process (systemd, supervisor, platform restart button)
```

`demo_output/` is part of the repository, so a deploy that forgets to rerun the
demo still serves the committed snapshot rather than an empty page. The page
states the snapshot's age, so a stale deployment cannot silently read as
today's market.
