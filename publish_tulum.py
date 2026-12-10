#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Publish one more Tulum article: python3 publish_tulum.py <md_dir> <slug> [--link-all]

1. adds <slug> to PUBLISHED in build_tulum.py (with --link-all every published slug also goes to LINKED,
   which switches on the links between Tulum articles and their "Read next" lists);
2. adds the article to the Guides dropdown of every page, to sitemap.xml and to llms.txt;
3. rebuilds every published Tulum article in 8 languages.
"""
import re, os, sys, glob, subprocess
ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
md_dir, slug = sys.argv[1], sys.argv[2]
link_all = '--link-all' in sys.argv
LLMS = {
    'tulum-ruins-tickets': ('Tulum ruins tickets', "what the 265-peso admission is made of, buying at the ticket office or online, where to exchange an online ticket, and the opening hours."),
    'how-to-get-to-tulum-ruins': ('How to get to the Tulum ruins', "from Tulum town, Playa del Carmen, Cancún and both airports by colectivo, ADO bus, car or transfer, and where the ruins actually are."),
    'tulum-ruins-best-time-to-visit': ('Best time to visit the Tulum ruins', "the best hour and season, crowds, sargassum, sea turtles and the hurricane months."),
    'chichen-itza-and-tulum-in-one-day': ('Chichén Itzá and Tulum in one day', "the one-hour time difference between the two states, why to start in Tulum, a sample schedule and the cost of the day."),
}
bt = os.path.join(ROOT, 'build_tulum.py')
src = open(bt, encoding='utf-8').read()
pub = eval(re.search(r'^PUBLISHED = (\[.*?\])$', src, re.M).group(1))
if slug not in pub:
    pub.append(slug)
src = re.sub(r'^PUBLISHED = \[.*?\]$', 'PUBLISHED = ' + repr(pub), src, flags=re.M)
if link_all:
    src = re.sub(r'^LINKED = .*$', 'LINKED = ' + repr(pub), src, flags=re.M)
open(bt, 'w', encoding='utf-8').write(src)

import importlib
bt_mod = importlib.import_module('build_tulum')
SHORT, BASE, LANGS, ISO = bt_mod.SHORT, bt_mod.BASE, bt_mod.LANGS, bt_mod.PUB_DATE[slug]
prev = pub[:-1]

# dropdown: insert after the last published Tulum entry of the same dropdown
n_dd = 0
for f in glob.glob(os.path.join(ROOT, 'public', '**', '*.html'), recursive=True):
    s = open(f, encoding='utf-8').read()
    if f'{slug}/">' in s and re.search(rf'<a href="(?:/[a-z]{{2}})?/{slug}/">[^<]*</a>\n<a class="all"', s):
        continue
    pat = r'(<a href="(/[a-z]{2})?/(?:' + '|'.join(map(re.escape, prev)) + r')/">[^<]*</a>\n)(?!<a href="(?:/[a-z]{2})?/(?:' + '|'.join(map(re.escape, prev)) + r')/")'
    m = re.search(pat, s)
    if not m:
        continue
    lang = (m.group(2) or '/en')[1:]
    entry = f'<a href="{bt_mod.path_for(lang, slug)}">{SHORT[slug][lang]}</a>\n'
    s = s[:m.end()] + entry + s[m.end():]
    open(f, 'w', encoding='utf-8').write(s)
    n_dd += 1

# sitemap
sm = os.path.join(ROOT, 'public', 'sitemap.xml')
s = open(sm, encoding='utf-8').read()
if f'/{slug}/</loc>' not in s:
    alts = ''.join(f'<xhtml:link rel="alternate" hreflang="{l}" href="{BASE}{bt_mod.path_for(l, slug)}"/>\n' for l in ['en', 'es', 'fr', 'de', 'it', 'pt', 'pl', 'ru'])
    alts += f'<xhtml:link rel="alternate" hreflang="x-default" href="{BASE}{bt_mod.path_for("en", slug)}"/>\n'
    blk = ''.join(f'<url>\n<loc>{BASE}{bt_mod.path_for(l, slug)}</loc>\n<lastmod>{ISO}</lastmod>\n<changefreq>monthly</changefreq>\n'
                  f'<priority>0.8</priority>\n{alts}</url>\n' for l in ['en', 'es', 'fr', 'de', 'it', 'pt', 'pl', 'ru'])
    last = max(s.rindex(f'/{p}/</loc>') for p in prev)
    i = s.index('</url>\n', last) + len('</url>\n')
    s = s[:i] + blk + s[i:]
    open(sm, 'w', encoding='utf-8').write(s)

# llms.txt
lt = os.path.join(ROOT, 'public', 'llms.txt')
s = open(lt, encoding='utf-8').read()
if f'/{slug}/)' not in s:
    lines = s.split('\n')
    last = max(i for i, l in enumerate(lines) if any(f'/{p}/)' in l for p in prev))
    t, d = LLMS[slug]
    lines.insert(last + 1, f'- [{t}]({BASE}/{slug}/): {d}')
    open(lt, 'w', encoding='utf-8').write('\n'.join(lines))

subprocess.run([sys.executable, bt, md_dir] + pub, check=True, stdout=subprocess.DEVNULL)
print('published:', pub, '| linked:', bt_mod.LINKED if not link_all else pub, '| dropdowns patched:', n_dd)
