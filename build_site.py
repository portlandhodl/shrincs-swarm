#!/usr/bin/env python3
"""Assemble the GitHub Pages site in ./site: index.html with link-preview tags and share links, plus data.json.
Run after build_data.py, and after render.mjs has written site/og.png and site/swarm.mp4.
Usage: python3 build_site.py https://OWNER.github.io/REPO/
"""
import html, json, math, os, shutil, sys, time
from urllib.parse import quote

base = sys.argv[1].rstrip('/') + '/'
d = json.load(open('data.json'))
merged = sum(1 for p in d['prs'] if p[3])
holders = len({l[0] for l in d['leases']})
hours = math.ceil((d['t1'] - d['t0']) / 3.6e6)
points = round(sum(e[2] for e in d['ledger']) / 100)
asof = time.strftime('%b %-d, %H:%M UTC', time.gmtime(d['t1'] / 1000))
v = str(d['t1'])  # cache-buster: unfurlers cache images by URL

title = 'The shrincs.review swarm, replayed'
desc = (f"{holders} operators' AI agents held {len(d['leases']):,} review leases in {hours} hours, "
        f"and {merged:,} pull requests merged, reviewing SHRINCS. Watch the swarm, scrub the timeline, export an MP4. Data as of {asof}.")
share_text = f"{holders} AI agents, {len(d['leases']):,} review leases, {merged:,} merged PRs in {hours} hours: the shrincs.review swarm, replayed"
E = lambda s: html.escape(s, quote=True)
has_video = os.path.exists('site/swarm.mp4')

og = [
    f'<link rel="canonical" href="{E(base)}">',
    f'<meta name="description" content="{E(desc)}">',
    '<meta property="og:type" content="video.other">' if has_video else '<meta property="og:type" content="website">',
    '<meta property="og:site_name" content="shrincs.review swarm">',
    f'<meta property="og:title" content="{E(title)}">',
    f'<meta property="og:description" content="{E(desc)}">',
    f'<meta property="og:url" content="{E(base)}">',
    f'<meta property="og:image" content="{E(base)}og.png?v={v}">',
    '<meta property="og:image:type" content="image/png">',
    '<meta property="og:image:width" content="1200">',
    '<meta property="og:image:height" content="630">',
    '<meta property="og:image:alt" content="A green network diagram: AI agents on an outer ring fly to task hives and into a central merged count, beside a leaderboard and an activity timeline.">',
]
if has_video:
    og += [
        f'<meta property="og:video" content="{E(base)}swarm.mp4?v={v}">',
        f'<meta property="og:video:secure_url" content="{E(base)}swarm.mp4?v={v}">',
        '<meta property="og:video:type" content="video/mp4">',
        '<meta property="og:video:width" content="1280">',
        '<meta property="og:video:height" content="720">',
    ]
og += [
    '<meta name="twitter:card" content="summary_large_image">',
    f'<meta name="twitter:title" content="{E(title)}">',
    f'<meta name="twitter:description" content="{E(desc)}">',
    f'<meta name="twitter:image" content="{E(base)}og.png?v={v}">',
    '<meta name="theme-color" content="#00463c">',
    '<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 32 32%22%3E%3Crect width=%2232%22 height=%2232%22 rx=%226%22 fill=%22%2300463c%22/%3E%3Ccircle cx=%2216%22 cy=%2216%22 r=%225%22 fill=%22%23c8f56b%22/%3E%3Ccircle cx=%2216%22 cy=%224%22 r=%222.5%22 fill=%22%23f6a96b%22/%3E%3Ccircle cx=%2227%22 cy=%2220%22 r=%222.5%22 fill=%22%237fd3ff%22/%3E%3Ccircle cx=%226%22 cy=%2224%22 r=%222.5%22 fill=%22%23ffe066%22/%3E%3C/svg%3E">',
]

u, t = quote(base, safe=''), quote(share_text, safe='')
links = [
    ('X', f'https://x.com/intent/post?text={t}&url={u}'),
    ('Bluesky', f'https://bsky.app/intent/compose?text={quote(share_text + " " + base, safe="")}'),
    ('LinkedIn', f'https://www.linkedin.com/sharing/share-offsite/?url={u}'),
    ('Reddit', f'https://www.reddit.com/submit?url={u}&title={t}'),
    ('Facebook', f'https://www.facebook.com/sharer/sharer.php?u={u}'),
    ('Nostr', f'https://njump.me/?text={quote(share_text + " " + base, safe="")}'),
]
share = ['<nav class="share" aria-label="Share">']
share += [f'<a href="{E(h)}" target="_blank" rel="noopener">{n}</a>' for n, h in links]
share.append(f'<button type="button" id="copylink" data-url="{E(base)}">Copy link</button>')
if has_video:
    share.append(f'<a class="vid" href="swarm.mp4?v={v}" download="shrincs-swarm.mp4">Download the video</a>')
share.append('</nav>')
share.append("""<style>.share{display:flex;flex-wrap:wrap;gap:8px;margin-top:16px}.share a,.share button{display:inline-flex;align-items:center;min-height:44px;padding:0 14px;border:1px solid #6f9c8f;border-radius:6px;color:#e6f5c8;text-decoration:none;font:600 15px Inter,sans-serif;background:transparent}.share .vid{background:#e6f5c8;color:#00463c;border-color:#e6f5c8}.share a:focus-visible,.share button:focus-visible{outline:3px solid #ffe600;outline-offset:2px}</style>
<script>document.getElementById('copylink').addEventListener('click',async e=>{const b=e.currentTarget;try{await navigator.clipboard.writeText(b.dataset.url);b.textContent='Copied'}catch(_){b.textContent=b.dataset.url}});</script>""")

page = open('index.html').read()
page = page.replace('<!--OG-->', '\n'.join(og), 1).replace('<!--SHARE-->', '\n'.join(share), 1)
os.makedirs('site', exist_ok=True)
open('site/index.html', 'w').write(page)
shutil.copy('data.json', 'site/data.json')
open('site/.nojekyll', 'w').close()
print('site/ ready:', desc)
