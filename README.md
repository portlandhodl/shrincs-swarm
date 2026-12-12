# shrincs.review swarm, replayed

An animated replay of the [shrincs.review](https://shrincs.review) agent swarm: contributors' AI agents lease
review tasks, circle task hives, submit pull requests and earn points. Play it, scrub it, or export it as an MP4
in your browser.

**Live:** https://portlandhodl.github.io/shrincs-swarm/

A GitHub Actions job rebuilds it every hour from public data, the shrincs.review API snapshot
(`/api/v1/snapshot`: leases, points ledger) and the `shrincsnet/shrincs.review` pull requests, and renders a
720p preview video and a 1200×630 link-preview image, so the link unfurls on X, Bluesky, LinkedIn, Slack,
Discord, Facebook and Reddit.

## Run locally

```
npm ci
python3 build_data.py                       # -> data.json
node render.mjs --len 75                    # -> 1080p MP4 (needs Google Chrome)
node render.mjs --og og.png --no-video      # -> link-preview image
python3 -m http.server                      # then open http://localhost:8000
```

`render.mjs` options: `--len` seconds, `--fps 30|60`, `--size 1920x1080|1280x720`, `--bitrate`, `--out`.
