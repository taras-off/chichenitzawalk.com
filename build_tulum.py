#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build Tulum article pages (8 languages) from the markdown masters.

Usage:  python3 build_tulum.py <md_dir> <slug> [<slug> ...]
  md_dir holds <slug>-<LANG>.md for RU, EN, DE, ES, FR, IT, PT, PL
  (the Google Docs export of the Tulum cluster).

Chrome (head CSS, header, footer, sticky bar, Bokun loader) is taken from the live
/chichen-itza-tickets/ page of the same language, so the Tulum pages look and behave
exactly like the rest of the site. The RU master defines the block structure: every
language must have the same sequence of blank-line separated blocks, and placeholders
such as "[Audio guide banner]" are recognised by their position in the RU file.

Links to Tulum articles that are not in PUBLISHED are unwrapped to plain text, and the
"Read next" list is dropped when none of its targets is live.
"""
import re, os, sys, json, html

ROOT = os.path.dirname(os.path.abspath(__file__))
BASE = 'https://chichenitzawalk.com'
LANGS = ['en', 'es', 'fr', 'de', 'it', 'pt', 'pl', 'ru']
CH = '028dc54f-646b-4b9d-a0f0-e1c5746da99a'
TULUM_ID, CHICHEN_ID = '993079', '790505'

# Tulum articles that are live (add a slug here when it is published)
PUBLISHED = ['tulum-ruins-self-guided-tour', 'tulum-ruins-tickets', 'how-to-get-to-tulum-ruins', 'tulum-ruins-best-time-to-visit', 'chichen-itza-and-tulum-in-one-day']
# Tulum articles whose in-text links to other Tulum articles (and "Read next") are switched on.
# Until a slug is here, links to sister Tulum articles stay plain text even if those are live.
LINKED = ['tulum-ruins-self-guided-tour', 'tulum-ruins-tickets', 'how-to-get-to-tulum-ruins', 'tulum-ruins-best-time-to-visit', 'chichen-itza-and-tulum-in-one-day']
# publication date of each article (byline and schema)
PUB_DATE = {'tulum-ruins-self-guided-tour': '2026-12-10', 'tulum-ruins-tickets': '2026-12-11',
            'how-to-get-to-tulum-ruins': '2026-12-12', 'tulum-ruins-best-time-to-visit': '2026-12-13',
            'chichen-itza-and-tulum-in-one-day': '2026-12-14'}
ALL_TULUM = ['tulum-ruins-self-guided-tour', 'tulum-ruins-tickets', 'how-to-get-to-tulum-ruins',
             'tulum-ruins-best-time-to-visit', 'chichen-itza-and-tulum-in-one-day']
DATE_FMT = {'en': '{d} December 2026', 'de': '{d}. Dezember 2026', 'es': '{d} de diciembre de 2026',
            'fr': '{d} décembre 2026', 'it': '{d} dicembre 2026', 'pt': '{d} de dezembro de 2026',
            'pl': '{d} grudnia 2026', 'ru': '{d} декабря 2026'}


def date_str(slug, lang):
    return DATE_FMT[lang].format(d=int(PUB_DATE[slug][-2:]))


TIMELINE = {
    'en': ('A day at the Tulum ruins', ['8:00 am', '~10:00 am', '3:30 pm', '5:00 pm'],
           ['Opening and cool air', 'More people and heat', 'Last entry', 'Closing']),
    'de': ('Ein Tag an den Ruinen von Tulum', ['8:00', '~10:00', '15:30', '17:00'],
           ['Öffnung und kühle Luft', 'Mehr Besucher und Hitze', 'Letzter Einlass', 'Schließung']),
    'es': ('Un día en las ruinas de Tulum', ['8:00', '~10:00', '15:30', '17:00'],
           ['Apertura y fresco', 'Más gente y calor', 'Última entrada', 'Cierre']),
    'fr': ('Une journée aux ruines de Tulum', ['8 h', '~10 h', '15 h 30', '17 h'],
           ['Ouverture et fraîcheur', 'Plus de monde et de chaleur', 'Dernière entrée', 'Fermeture']),
    'it': ('Una giornata alle rovine di Tulum', ['8:00', '~10:00', '15:30', '17:00'],
           ['Apertura e fresco', 'Più gente e caldo', 'Ultimo ingresso', 'Chiusura']),
    'pt': ('Um dia nas ruínas de Tulum', ['8h', '~10h', '15h30', '17h'],
           ['Abertura e frescor', 'Mais gente e calor', 'Última entrada', 'Fechamento']),
    'pl': ('Dzień w ruinach Tulum', ['8:00', '~10:00', '15:30', '17:00'],
           ['Otwarcie i chłód', 'Więcej ludzi i upał', 'Ostatnie wejście', 'Zamknięcie']),
    'ru': ('День у руин Тулума', ['8:00', '~10:00', '15:30', '17:00'],
           ['Открытие и прохлада', 'Больше людей и жары', 'Последний вход', 'Закрытие'])}
PARTNER_LABEL = {'en': 'Partner', 'de': 'Partner', 'es': 'Socio', 'fr': 'Partenaire', 'it': 'Partner',
                 'pt': 'Parceiro', 'pl': 'Partner', 'ru': 'Партнёр'}
# short label: dropdown entry and last breadcrumb
SHORT = {'tulum-ruins-self-guided-tour': {
    'en': 'Tulum Ruins on Your Own', 'de': 'Tulum auf eigene Faust', 'es': 'Tulum por tu cuenta',
    'fr': 'Tulum en autonomie', 'it': 'Tulum in autonomia', 'pt': 'Tulum por conta própria',
    'pl': 'Tulum na własną rękę', 'ru': 'Руины Тулума самостоятельно'},
    'tulum-ruins-tickets': {
    'en': 'Tulum Ruins Tickets', 'de': 'Tickets für Tulum', 'es': 'Entradas a Tulum',
    'fr': 'Billets pour Tulum', 'it': 'Biglietti per Tulum', 'pt': 'Ingressos para Tulum',
    'pl': 'Bilety do Tulum', 'ru': 'Билеты в Тулум'},
    'how-to-get-to-tulum-ruins': {
    'en': 'Getting to the Tulum Ruins', 'de': 'Anreise nach Tulum', 'es': 'Cómo llegar a Tulum',
    'fr': 'Aller à Tulum', 'it': 'Come arrivare a Tulum', 'pt': 'Como chegar a Tulum',
    'pl': 'Dojazd do Tulum', 'ru': 'Как добраться до Тулума'},
    'tulum-ruins-best-time-to-visit': {
    'en': 'Best Time for Tulum', 'de': 'Beste Zeit für Tulum', 'es': 'Mejor época para Tulum',
    'fr': 'Quand visiter Tulum', 'it': 'Quando visitare Tulum', 'pt': 'Melhor época para Tulum',
    'pl': 'Kiedy jechać do Tulum', 'ru': 'Когда ехать в Тулум'},
    'chichen-itza-and-tulum-in-one-day': {
    'en': 'Chichén Itzá and Tulum in One Day', 'de': 'Chichén Itzá und Tulum an einem Tag',
    'es': 'Chichén Itzá y Tulum en un día', 'fr': 'Chichén Itzá et Tulum en un jour',
    'it': 'Chichén Itzá e Tulum in un giorno', 'pt': 'Chichén Itzá e Tulum em um dia',
    'pl': 'Chichén Itzá i Tulum w jeden dzień', 'ru': 'Чичен-Ица и Тулум за один день'}}
TULUM_NAME = {'en': 'Tulum', 'de': 'Tulum', 'es': 'Tulum', 'fr': 'Tulum', 'it': 'Tulum',
              'pt': 'Tulum', 'pl': 'Tulum', 'ru': 'Тулум'}
# social preview (og:image) of each article, all different
OG_IMG = {'tulum-ruins-self-guided-tour': 'tulum-castillo', 'tulum-ruins-tickets': 'og-tulum-tickets',
          'how-to-get-to-tulum-ruins': 'og-how-to-get-tulum', 'tulum-ruins-best-time-to-visit': 'og-tulum-best-time',
          'chichen-itza-and-tulum-in-one-day': 'og-chichen-tulum-one-day'}
GALLERY_IMG = ['tulum-wall', 'tulum-castillo-2', 'tulum-wind', 'tulum-frescos']
PARTNER = ('getyourguide', 'tiqets', 'booking.com')

EXTRA_CSS = """
/* ---- Tulum articles ---- */
.tb-banner .btn{margin:4px 0 0}
.sec-btn{margin:1.2em 0 1.6em}
.sec-btn .btn{margin:0;display:block;width:100%;text-align:center}
.btn-cap{display:block;font-size:13px;color:var(--muted);margin-top:6px;text-align:center}
.gallery{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px;margin:1.4em 0}
.g-card{border:1px solid var(--line);border-radius:12px;overflow:hidden;background:#fff}
.g-card img{width:100%;aspect-ratio:4/3;object-fit:cover;border-radius:0!important}
.g-card div{padding:12px 16px 14px}.g-card h3{margin:0 0 4px!important;font-size:18px!important}
.g-card p{margin:0!important;font-size:15px;line-height:1.55}
figure.wide{margin:1.5em 0}figure.wide img{width:100%;aspect-ratio:3/2;object-fit:cover}
.note-banner{display:flex;gap:16px;align-items:center;justify-content:space-between;flex-wrap:wrap;background:linear-gradient(135deg,#5d8a4e,#33502c);color:#fff;border-radius:12px;padding:18px 20px;margin:1.6em 0}
.note-banner p{margin:0!important;font-weight:600;font-size:17px;max-width:46ch}
.note-banner.info p{max-width:none}
.note-banner.big p{font-size:22px;text-align:center;width:100%}
.note-banner .btn{background:#fff;color:var(--brand-d);margin:0}
.tb-banner.two{flex-direction:column;align-items:stretch}
.tb-half{display:flex;gap:16px;align-items:center}
.tb-half+.tb-half{border-top:1px solid #cde6f3;padding-top:14px}
.partner-card{display:flex;gap:16px;align-items:center;border:1px solid var(--line);border-radius:12px;padding:14px;background:var(--soft);margin:1.2em 0 1.6em}
.partner-card img{width:140px;height:100px;object-fit:cover;border-radius:8px;flex:0 0 auto}
.partner-card .btn{margin:6px 0 0}.partner-card .btn-cap{text-align:left}
.plabel{font-size:12px;color:var(--muted);margin:0!important;font-weight:600}
.ptitle{font-weight:700;margin:2px 0 4px!important}
.pair{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin:1.4em 0}
.pair figure{margin:0}.pair img{aspect-ratio:4/3;object-fit:cover;width:100%}
.pair figcaption{font-size:14px;color:var(--muted);margin-top:4px}
.timeline{border:1px solid var(--line);border-radius:12px;padding:16px 18px;margin:1.5em 0;background:var(--soft)}
.tl-title{font-weight:700;margin:0 0 12px!important}
.timeline ol{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(4,minmax(0,1fr));position:relative}
.timeline ol:before{content:"";position:absolute;left:8px;right:8px;top:8px;height:4px;border-radius:2px;background:linear-gradient(90deg,#5d8a4e,#e2b04a 40%,#d9772e 75%,#8b8b8b)}
.timeline li{position:relative;padding-top:26px;padding-right:8px;font-size:14px;line-height:1.35;margin:0}
.timeline li:before{content:"";position:absolute;top:2px;left:4px;width:12px;height:12px;border-radius:50%;background:#fff;border:3px solid #5d8a4e}
.timeline li.warm:before{border-color:#e2b04a}.timeline li.warn:before{border-color:#d9772e}.timeline li.end:before{border-color:#8b8b8b}
.timeline b{display:block;font-size:18px;white-space:nowrap}
.mini-cards{display:grid;grid-template-columns:1fr 1fr;gap:16px;margin:1.4em 0}
.mini-card{border:1px solid var(--line);border-radius:14px;overflow:hidden;box-shadow:0 8px 24px rgba(0,0,0,.07);background:#fff}
.mini-card img{width:100%;aspect-ratio:16/9;object-fit:cover;border-radius:0!important}
.mc-body{padding:14px 18px 18px}.mc-body h3{margin:0!important;font-size:18px!important}
.mc-meta{font-size:14px;color:var(--muted);margin:.3em 0!important}
.mc-body .btn{margin:0;width:100%;text-align:center}
.prose .cmp{min-width:560px}.prose .cmp tbody td:first-child{white-space:normal;min-width:9em}
@media(max-width:640px){.gallery,.mini-cards,.pair{grid-template-columns:1fr}.tb-half,.partner-card{align-items:flex-start}.tb-half .tb-banner-img,.partner-card img{width:96px;height:72px}.timeline ol{grid-template-columns:1fr 1fr;row-gap:14px}.timeline ol:before{display:none}}
"""


def path_for(lang, slug):
    return f'/{slug}/' if lang == 'en' else f'/{lang}/{slug}/'


def bokun(pid, lang, content, partial=False):
    q = []
    if partial:
        q.append('partialView=1')
    if lang != 'en':
        q.append(f'lang={lang}')
    q += ['utm_source=chichenitzawalk.com', 'utm_medium=referral', 'utm_campaign=tulum', f'utm_content={content}']
    return f'https://widgets.bokun.io/online-sales/{CH}/experience/{pid}?' + '&amp;'.join(q)


def bbtn(pid, lang, content, label, cls='btn bokunButton'):
    return (f'<a class="{cls}" href="{bokun(pid, lang, content)}" '
            f'data-src="{bokun(pid, lang, content, True)}">{label}</a>')


def blocks(md):
    body = md[md.index('\n## '):]
    return [b.strip('\n') for b in re.split(r'\n\s*\n|\n---\n', body) if b.strip() and b.strip() != '---']


def header_meta(md):
    meta = {}
    for l in md[:md.index('\n## ')].split('\n'):
        m = re.match(r'^\*\*([^*]+?)\s*:\*\*\s*(.*)$', l)
        if m:
            meta[m.group(1).strip()] = m.group(2).strip()
    title = next(v for k, v in meta.items() if 'itle' in k and not k.startswith('EN'))
    desc = next(v for k, v in meta.items() if 'escription' in k and not k.startswith('EN'))
    desc = re.sub(r'\s*\*\(\d+[^)]*\)\*\s*$', '', desc)
    return title, desc


class Page:
    def __init__(self, lang, slug, md, ru_blocks):
        self.lang, self.slug = lang, slug
        self.md = md
        self.b = blocks(md)
        self.rb = ru_blocks
        assert len(self.b) == len(self.rb), (lang, slug, len(self.b), len(self.rb))
        tpl_path = os.path.join(ROOT, 'public' + path_for(lang, 'chichen-itza-tickets') + 'index.html')
        self.tpl = open(tpl_path, encoding='utf-8').read()

    # ---------------------------------------------------------------- inline
    def link(self, text, url):
        m = re.match(r'^/(?:([a-z]{2})/)?([a-z0-9-]+)/$', url)
        if m and m.group(2) in ALL_TULUM and (m.group(2) not in PUBLISHED or self.slug not in LINKED):
            return text  # not live yet (or cross-links not switched on): keep the words, drop the link
        if url.startswith('/'):
            return f'<a href="{html.escape(url)}">{text}</a>'
        if 'bokun.io' in url:
            pid = TULUM_ID if TULUM_ID in url else CHICHEN_ID
            return bbtn(pid, self.lang, 'text', text, 'bokunButton inlinebuy') \
                .replace('<a ', '<a target="_blank" rel="noopener" ', 1)
        rel = 'noopener sponsored' if any(p in url for p in PARTNER) else 'noopener'
        return f'<a href="{html.escape(url)}" target="_blank" rel="{rel}">{text}</a>'

    def inline(self, t):
        links = []

        def keep(m):
            links.append((m.group(1), m.group(2)))
            return f'\x00{len(links)-1}\x00'
        t = re.sub(r'\[([^\]]+)\]\(([^)\s]+)\)', keep, t)
        t = html.escape(t, quote=False)
        t = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', t)
        t = re.sub(r'(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])', r'<em>\1</em>', t)
        t = t.replace('€', '&euro;')
        return re.sub(r'\x00(\d+)\x00',
                      lambda m: self.link(self.inline(links[int(m.group(1))][0]), links[int(m.group(1))][1]), t)

    # ---------------------------------------------------------- template bits
    def tget(self, pat, flags=re.S):
        m = re.search(pat, self.tpl, flags)
        assert m, (self.lang, pat)
        return m.group(1)

    def strings(self):
        s = {}
        s['buy'] = self.tget(r'<div class="hbtns">\s*<a class="btn bokunButton"[^>]*>(.*?)</a>')
        s['open'] = self.tget(r'<div class="tb-banner">.*?<a class="btn bokunButton"[^>]*>(.*?)</a>')
        s['sticky_btn'] = self.tget(r'<div class="stickybuy".*?<a class="btn bokunButton"[^>]*>(.*?)</a>')
        s['sticky_sub'] = self.tget(r'<div class="stickybuy".*?<small>(.*?)</small>')
        s['badge'] = self.tget(r'<span class="badge">(.*?)</span>')
        s['pc_price'] = self.tget(r'<div class="pc-price">(.*?)</div>')
        s['features'] = self.tget(r'(<ul class="features">.*?</ul>)')
        s['crumbs'] = self.tget(r'<nav class="crumbs">(.*?)</nav>')
        s['byline'] = self.tget(r'(<div class="byline">.*?</div>)')
        return s

    # ------------------------------------------------------------- blocks
    def banner_text(self):
        t = next((x for x, r in zip(self.b, self.rb) if '[Баннер аудиогида]' in r), None)
        if t is None:  # article with the two-guide banner only
            return 'Chichén Itzá · Tulum', []
        segs = [p.strip() for p in t.split(']**', 1)[1].split('·')]
        segs = [p for p in segs if 'bokunButton' not in p and 'Bókun' not in p]
        return segs[0], segs[1:]

    def render_blockquote(self, t, rt, S):
        if '[Баннер аудиогида]' in rt:
            head, rest = self.banner_text()
            rest = ' &middot; '.join(self.inline(x) for x in rest)
            return (f'<div class="tb-banner">\n<img class="tb-banner-img" width="132" height="96" loading="lazy" '
                    f'decoding="async" src="/img/tulum-castillo.webp" alt="{html.escape(head)}">\n'
                    f'<div class="tb-banner-body">\n<p class="tb-banner-head">{self.inline(head)}</p>\n<p>{rest}</p>\n'
                    f'{bbtn(TULUM_ID, self.lang, "banner", S["open"])}\n</div>\n</div>')
        if '[Баннер с двумя аудиогидами]' in rt:
            halves = []
            parts = [p.strip() for p in t.split(']**', 1)[1].split('|')]
            tail = [x.strip() for x in parts[1].split('·')]
            common = [x for x in tail[3:] if 'bokunButton' not in x and 'Bókun' not in x]
            for seg, pid, img in ((parts[0].split('·'), CHICHEN_ID, 'castillo-800'), (tail[:3], TULUM_ID, 'tulum-castillo')):
                seg = [x.strip() for x in seg if x.strip()]
                meta = ' &middot; '.join(self.inline(x) for x in seg[1:] + common)
                halves.append(f'<div class="tb-half"><img class="tb-banner-img" width="132" height="96" loading="lazy" '
                              f'decoding="async" src="/img/{img}.webp" alt="{html.escape(seg[0])}">\n'
                              f'<div class="tb-banner-body"><p class="tb-banner-head">{self.inline(seg[0])}</p><p>{meta}</p>\n'
                              f'{bbtn(pid, self.lang, "banner", S["open"])}</div></div>')
            return '<div class="tb-banner two">\n' + '\n'.join(halves) + '\n</div>'
        if '[Карточка партнёра' in rt:
            rest = t.split(']**', 1)[1]
            m = re.search(r'\[\*{0,2}(.+?)\*{0,2}\]\((https?://[^)]+)\)', rest)
            title = rest.split('[')[0].strip(' ·')
            cap = re.search(r'·[^«„“"]*[«„“"](.+?)[»“”"]\s*$', rest[m.end():])
            capt = f'<span class="btn-cap">{self.inline(cap.group(1))}</span>' if cap else ''
            label = html.escape(m.group(1).replace('↗', '').strip())
            return (f'<div class="partner-card"><img src="/img/partner-tiqets-800.webp" width="140" height="100" loading="lazy" '
                    f'decoding="async" alt="Tiqets">\n<div><p class="plabel">{PARTNER_LABEL[self.lang]} &middot; Tiqets</p>'
                    f'<p class="ptitle">{self.inline(title)}</p><a class="btn outline" href="{html.escape(m.group(2))}" '
                    f'target="_blank" rel="noopener sponsored">{label} &#8599;</a>{capt}</div></div>')
        if '[Баннер-заметка]' in rt:
            txt = re.sub(r'\s*·[^·]*bokunButton.*$', '', t.split(']**', 1)[1]).strip()
            if 'bokunButton' in t:
                return f'<div class="note-banner"><p>{self.inline(txt)}</p>{bbtn(TULUM_ID, self.lang, "note", S["buy"])}</div>'
            big = ' big' if len(txt) < 90 else ''
            return f'<div class="note-banner info{big}"><p>{self.inline(txt)}</p></div>'
        if '[Второстепенная кнопка]' in rt:
            rest = t.split(']**', 1)[1]
            m = re.search(r'\[\*{0,2}(.+?)\*{0,2}\]\((https?://[^)]+)\)', rest)
            cap = re.search(r'·[^«„“"]*[«„“"](.+?)[»“”"]\s*$', rest)
            capt = f'<span class="btn-cap">{self.inline(cap.group(1))}</span>' if cap else ''
            label = html.escape(m.group(1).replace('↗', '').strip())
            return (f'<div class="sec-btn"><a class="btn outline" href="{html.escape(m.group(2))}" target="_blank" '
                    f'rel="noopener sponsored">{label} &#8599;</a>{capt}</div>')
        raise ValueError('unknown blockquote: ' + rt[:60])

    def product_card(self, S):
        head, rest = self.banner_text()
        feats = S['features']
        items = re.findall(r'<li>.*?</li>', feats, re.S)
        keep = [items[0]] + [i for i in items if 'rect x="7"' in i]  # offline, iOS/Android
        clock = re.sub(r'</svg>.*?</li>', '</svg> ' + self.inline(rest[0]) + '</li>',
                       [i for i in items if 'M12 7v5l3 2' in i][0], flags=re.S)
        feats = '<ul class="features">\n' + '\n'.join(keep + [clock]) + '\n</ul>'
        return f'''</div></section>

<section id="product"><div class="wrap">
<div class="product-card">
<img class="pc-img" width="900" height="600" loading="lazy" decoding="async" src="/img/tulum-castillo-2.webp" alt="{html.escape(head)}">
<div class="pc-body" style="text-align:left">
<h3>{self.inline(head)}<span class="badge">{S["badge"]}</span></h3>
<div class="pc-price">{S["pc_price"]}</div>
{feats}
{bbtn(TULUM_ID, self.lang, "card", S["buy"], "btn bokunButton block")}
</div>
</div>
</div></section>

<section><div class="wrap prose">'''

    def two_cards(self, S):
        t = next(x for x, r in zip(self.b, self.rb) if '[Баннер с двумя аудиогидами]' in r)
        parts = [p.strip() for p in t.split(']**', 1)[1].split('|')]
        tail = [x.strip() for x in parts[1].split('·')]
        common = [x for x in tail[3:] if 'bokunButton' not in x and 'Bókun' not in x]
        cards = []
        for seg, pid, img in ((parts[0].split('·'), CHICHEN_ID, 'castillo-800'), (tail[:3], TULUM_ID, 'tulum-castillo')):
            seg = [x.strip() for x in seg if x.strip()]
            meta = ' &middot; '.join(self.inline(x) for x in seg[1:] + common)
            cards.append(f'<div class="mini-card"><img src="/img/{img}.webp" width="800" height="450" loading="lazy" decoding="async" '
                         f'alt="{html.escape(seg[0])}">\n<div class="mc-body"><h3>{self.inline(seg[0])}<span class="badge">{S["badge"]}</span></h3>\n'
                         f'<p class="mc-meta">{meta}</p>\n<div class="pc-price">{S["pc_price"]}</div>\n'
                         f'{bbtn(pid, self.lang, "card", S["buy"], "btn bokunButton block")}</div></div>')
        return f'''</div></section>

<section id="product"><div class="wrap">
<div class="mini-cards">
{chr(10).join(cards)}
</div>
</div></section>

<section><div class="wrap prose">'''

    def render_placeholder(self, t, rt, i):
        if rt.startswith('*[Одна горизонтальная') or rt.startswith('*[Горизонтальная'):
            return '<figure class="wide"><img src="/img/tulum-beach.webp" width="1200" height="800" loading="lazy" decoding="async" alt="Tulum"></figure>'
        if rt.startswith('*[Компактная карточка продукта'):
            return self.product_card(self.S)
        if rt.startswith('*[Схема-таймлайн'):
            title, times, labels = TIMELINE[self.lang]
            items = ''.join(f'<li class="{c}"><b>{a}</b><span>{html.escape(b)}</span></li>'
                            for a, b, c in zip(times, labels, ['good', 'warm', 'warn', 'end']))
            return f'<div class="timeline"><p class="tl-title">{html.escape(title)}</p><ol>{items}</ol></div>'
        if rt.startswith('*[Две фотографии'):
            return ('<div class="pair"><figure><img src="/img/castillo-800.webp" width="800" height="600" loading="lazy" decoding="async" '
                    'alt="Chichén Itzá"><figcaption>Chichén Itzá</figcaption></figure>\n<figure><img src="/img/tulum-castillo.webp" '
                    f'width="800" height="600" loading="lazy" decoding="async" alt="Tulum"><figcaption>{TULUM_NAME[self.lang]}</figcaption></figure></div>')
        if rt.startswith('*[Блок #product'):
            return self.two_cards(self.S)
        raise ValueError('unhandled placeholder: ' + rt[:70])

    def body(self):
        S = self.S = self.strings()
        out, mode, first_p, words, i = [], None, True, 0, 0
        h1 = self.b[0][3:].strip()
        n = len(self.b)
        final_idx = max(k for k, x in enumerate(self.rb) if x.startswith('**Финальный CTA'))
        related_idx = next(k for k, x in enumerate(self.rb) if x.strip() == '## Читайте также')
        faq_idx = next(k for k, x in enumerate(self.rb) if x.strip() == '## Частые вопросы')
        related_live = self.slug in LINKED and any(re.search(rf'/{s}/\)', self.b[related_idx + 1]) for s in PUBLISHED if s != self.slug)
        i = 1
        while i < n:
            t, rt = self.b[i], self.rb[i]
            if i == final_idx or 'LINK PENDING' in t:
                i += 1
                continue
            if i in (related_idx, related_idx + 1) and not related_live:
                i += 1
                continue
            words += len(re.sub(r'\(http[^)]*\)', '', t).split())
            if rt.startswith('## '):
                if mode == 'faq':
                    out.append('</div>')
                mode = 'faq' if i == faq_idx else 'related' if i == related_idx else None
                out.append(f'<h2>{self.inline(t[3:].strip())}</h2>')
                if mode == 'faq':
                    out.append('<div class="faq">')
            elif rt.startswith('### '):
                out.append(f'<h3>{self.inline(t[4:].strip())}</h3>')
            elif mode == 'faq':
                q, a = t.split('\n', 1)
                q = q.strip().strip('*')
                out.append(f'<details><summary>{self.inline(q)}</summary><p>{self.inline(" ".join(a.split()))}</p></details>')
            elif rt.startswith('|'):
                rows = [[c.strip() for c in l.strip().strip('|').split('|')] for l in t.split('\n') if l.strip()]
                th = ''.join(f'<th>{self.inline(c)}</th>' for c in rows[0])
                tb = ''.join('<tr>' + ''.join(f'<td>{self.inline(c)}</td>' for c in r) + '</tr>\n' for r in rows[2:])
                out.append(f'<div class="tablewrap"><table class="cmp"><thead><tr>{th}</tr></thead><tbody>\n{tb}</tbody></table></div>')
            elif rt.startswith('- '):
                cls = ' class="related"' if mode == 'related' else ''
                items = [x[2:].strip() for x in t.split('\n') if x.startswith('- ')]
                out.append(f'<ul{cls}>\n' + '\n'.join(f'<li>{self.inline(x)}</li>' for x in items) + '\n</ul>')
            elif rt.startswith('>'):
                out.append(self.render_blockquote(t, rt, S))
            elif rt.startswith('*[Галерея'):
                cards = []
                for k in range(4):
                    nb = ' '.join(self.b[i + 1 + k].split())
                    m = re.match(r'^\*\*(.+?)[.:]?\*\*\s*(.*)$', nb)
                    name, txt = m.group(1).rstrip('.'), m.group(2)
                    words += len(nb.split())
                    cards.append(f'<article class="g-card"><img src="/img/{GALLERY_IMG[k]}.webp" width="600" height="900" '
                                 f'loading="lazy" decoding="async" alt="{html.escape(name)}"><div><h3>{self.inline(name)}</h3>'
                                 f'<p>{self.inline(txt)}</p></div></article>')
                out.append('<div class="gallery">\n' + '\n'.join(cards) + '\n</div>')
                i += 5
                continue
            elif rt.startswith('*['):
                out.append(self.render_placeholder(t, rt, i))
            elif re.match(r'^\*[^*].*\*$', rt.strip()):
                out.append(f'<p class="disc">{self.inline(" ".join(t.split()).strip()[1:-1])}</p>')
            else:
                txt = ' '.join(t.split())
                if first_p:
                    out.append(f'<p class="lead">{self.inline(txt)}</p>')
                    first_p = False
                else:
                    out.append(f'<p>{self.inline(txt)}</p>')
            i += 1
        if mode == 'faq':
            out.append('</div>')

        # final CTA
        fin = self.b[final_idx]
        ftext = re.sub(r'^\*\*[^*]+\*\*\s*', '', fin).split('[')[0].strip()
        flinks = re.findall(r'\[\*\*(.+?)\*\*\]\((https://widgets[^)]+)\)', fin)
        fbtns = '\n'.join(bbtn(TULUM_ID if TULUM_ID in u else CHICHEN_ID, self.lang, 'final',
                               html.escape(l).replace('→', '&rarr;')) for l, u in flinks)

        crumbs = re.sub(r'&rsaquo;\s*[^<&]+$', '&rsaquo; ' + html.escape(SHORT[self.slug][self.lang]), S['crumbs'].strip())
        mins = max(1, round(words / 200))
        byline = re.sub(r'(&middot;[^&]*?)\b\d{1,2}\.? [^&]*?2026', lambda m: m.group(1) + date_str(self.slug, self.lang), S['byline'], count=1)
        byline = byline.replace('src="/img/author-eugene.webp"', 'src="/img/author-eugene.webp"')
        byline = re.sub(r'(&middot; )\d+( [^<]*</span>)', lambda m: m.group(1) + str(mins) + m.group(2), byline)
        hb = bbtn(TULUM_ID, self.lang, 'hero', S['buy'])
        return h1, f'''<div class="arthero"><div class="wrap">
<nav class="crumbs">{crumbs}</nav>
<h1>{self.inline(h1)}</h1>
{byline}
<div class="hbtns">
{hb}
</div>
</div></div>

<section><div class="wrap prose">
{chr(10).join(out)}
</div></section>

<section class="final"><div class="wrap">
<h2>{self.inline(ftext)}</h2>
{fbtns}
</div></section>'''

    # ---------------------------------------------------------------- page
    def jsonld(self, h1, desc, body):
        url = BASE + path_for(self.lang, self.slug)
        root = BASE + ('/' if self.lang == 'en' else f'/{self.lang}/')
        faq = []
        for m in re.finditer(r'<details><summary>(.*?)</summary><p>(.*?)</p></details>', body, re.S):
            faq.append((html.unescape(re.sub(r'<[^>]+>', '', m.group(1))), html.unescape(re.sub(r'<[^>]+>', '', m.group(2)))))
        cr = re.findall(r'<a href="[^"]*">([^<]*)</a>', self.S['crumbs'])
        g = [{"@type": "Article", "@id": url + "#article", "headline": h1, "description": desc,
              "inLanguage": self.lang, "datePublished": PUB_DATE[self.slug], "dateModified": PUB_DATE[self.slug],
              "mainEntityOfPage": {"@id": url}, "image": BASE + f"/img/{OG_IMG[self.slug]}.webp",
              "author": {"@type": "Person", "@id": BASE + "/#author", "name": "Eugene"},
              "publisher": {"@type": "Organization", "@id": BASE + "/#org", "name": "TouringBee", "url": "https://touringbee.com/"},
              "about": {"@type": "TouristAttraction", "name": TULUM_NAME[self.lang]}},
             {"@type": "FAQPage", "@id": url + "#faq", "inLanguage": self.lang,
              "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]},
             {"@type": "BreadcrumbList", "@id": url + "#crumbs", "itemListElement": [
                 {"@type": "ListItem", "position": 1, "name": html.unescape(cr[0]), "item": root},
                 {"@type": "ListItem", "position": 2, "name": html.unescape(cr[1]), "item": root + "guides/"},
                 {"@type": "ListItem", "position": 3, "name": SHORT[self.slug][self.lang]}]}]
        return json.dumps({"@context": "https://schema.org", "@graph": g}, ensure_ascii=False, separators=(',', ':'))

    def build(self):
        title, desc = header_meta(self.md)
        h1, body = self.body()
        tpl, lang, slug = self.tpl, self.lang, self.slug
        url = BASE + path_for(lang, slug)
        esc = lambda s: html.escape(s, quote=True)
        og_title = re.sub(r'\s*\|\s*TouringBee\s*$', '', title)
        head = tpl[:tpl.index('<style>')]
        head = re.sub(r'<title>.*?</title>', f'<title>{esc(title)}</title>', head)
        for prop, val in [('name="description"', desc), ('property="og:title"', og_title),
                          ('property="og:description"', desc), ('name="twitter:title"', og_title),
                          ('name="twitter:description"', desc)]:
            head = re.sub(rf'<meta {prop} content="[^"]*">', f'<meta {prop} content="{esc(val)}">', head)
        head = head.replace('/img/hero-1536.webp', f'/img/{OG_IMG[slug]}.webp')
        head = head.replace('chichen-itza-tickets/', slug + '/')
        css = re.search(r'<style>(.*?)</style>', tpl, re.S).group(1) + EXTRA_CSS
        ld = self.jsonld(h1, desc, body)
        hdr = re.search(r'<header class="top">.*?</header>', tpl, re.S).group(0)
        hdr = hdr.replace('chichen-itza-tickets/', slug + '/')  # language switcher
        rest = tpl[tpl.index('<footer>'):]
        rest = re.sub(r'(<div class="stickybuy" id="stickybuy">\s*<div class="p">).*?(</div>)',
                      lambda m: m.group(1) + html.escape(self.banner_text()[0]) + ' <small>'
                      + re.sub(r'\s*·[^·]*$', '', self.S['sticky_sub']) + '</small>' + m.group(2), rest, count=1, flags=re.S)
        rest = re.sub(r'(<div class="stickybuy".*?)<a class="btn bokunButton"[^>]*>(.*?)</a>',
                      lambda m: m.group(1) + bbtn(TULUM_ID, lang, 'sticky', m.group(2)), rest, count=1, flags=re.S)
        page = (head + f'<style>{css}</style>\n<script type="application/ld+json">\n{ld}\n</script>\n</head>\n<body>\n\n'
                + hdr + '\n\n' + body + '\n\n' + rest)
        out = os.path.join(ROOT, 'public' + path_for(lang, slug))
        os.makedirs(out, exist_ok=True)
        open(os.path.join(out, 'index.html'), 'w', encoding='utf-8').write(page)
        return out, len(page), body.count('<details>')


if __name__ == '__main__':
    md_dir, slugs = sys.argv[1], sys.argv[2:]
    for slug in slugs:
        ru = blocks(open(os.path.join(md_dir, f'{slug}-RU.md'), encoding='utf-8').read())
        for lang in LANGS:
            md = open(os.path.join(md_dir, f'{slug}-{lang.upper()}.md'), encoding='utf-8').read()
            print(lang, *Page(lang, slug, md, ru).build()[1:])
