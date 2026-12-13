#!/usr/bin/env python3
"""Assemble the GitHub Pages site in ./site: index.html with link-preview tags, plus data.json.
Run after build_data.py, and after render.mjs has written site/og.png and site/swarm.mp4.
Usage: python3 build_site.py https://OWNER.github.io/REPO/
"""
import html, json, math, os, shutil, sys, time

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
        f"and {merged:,} pull requests merged, reviewing SHRINCS. Watch the swarm and scrub the timeline. Data as of {asof}.")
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
    '<meta property="og:image:alt" content="An abstract dark network: operators on an outer ring send glowing trails to task nodes and into a central merged count, framed by live figures, a leaderboard and an activity timeline.">',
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
    '<meta name="theme-color" content="#07080b">',
    '<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 32 32%22%3E%3Crect width=%2232%22 height=%2232%22 rx=%226%22 fill=%22%2307080b%22/%3E%3Ccircle cx=%2216%22 cy=%2216%22 r=%225%22 fill=%22%237ee2b8%22/%3E%3Ccircle cx=%2216%22 cy=%224%22 r=%222.5%22 fill=%22%23e8a87c%22/%3E%3Ccircle cx=%2227%22 cy=%2220%22 r=%222.5%22 fill=%22%236fd3c4%22/%3E%3Ccircle cx=%226%22 cy=%2224%22 r=%222.5%22 fill=%22%23c39bf0%22/%3E%3C/svg%3E">',
]

share = []
if has_video:
    share.append(f'<hr><p class="small">Or take the latest server render (720p, 45 s, rebuilt with the data):</p><a class="prebuilt" href="swarm.mp4?v={v}" download="shrincs-swarm.mp4">↓ Download latest render</a>')

page = open('index.html').read()
page = page.replace('<!--OG-->', '\n'.join(og), 1).replace('<!--SHARE-->', '\n'.join(share), 1)
os.makedirs('site', exist_ok=True)
open('site/index.html', 'w').write(page)
shutil.copy('data.json', 'site/data.json')
open('site/.nojekyll', 'w').close()
print('site/ ready:', desc)
