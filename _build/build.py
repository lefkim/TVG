# -*- coding: utf-8 -*-
"""테오화랑 정적 사이트 생성기 (v1.0 · 2026.11 복원판)

    python3 _build/build.py          → 사이트 폴더(이 _build 의 바로 위)에 페이지를 다시 씁니다.
    python3 _build/build.py --check  → 쓰지 않고, 바뀔 파일 목록만 보여줍니다.

content/      데이터 (JSON) — 고칠 곳은 여기뿐입니다
images/       새 원본 사진을 넣는 곳 (예: images/exhibitions/<slug>/view-01.jpg)
images.json   이미지 목록 — 원본 크기와 만들어진 폭(400/800/1400). 자동 갱신됩니다
templates/    로고·달항아리 SVG

HTML 파일은 직접 고치지 않습니다. 직접 고치면 다음 빌드 때 덮어써집니다.
404.html · robots.txt · assets/ 는 빌드가 건드리지 않습니다.
"""
import json, os, glob, html, sys, datetime

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT  = os.path.normpath(os.path.join(ROOT, '..'))
CHECK = '--check' in sys.argv
TODAY = os.environ.get('TVG_TODAY') or datetime.date.today().isoformat()

def load(p): return json.load(open(os.path.join(ROOT, 'content', p), encoding='utf-8'))
def loadall(d): return [json.load(open(f, encoding='utf-8')) for f in sorted(glob.glob(os.path.join(ROOT, 'content', d, '*.json')))]

SITE   = load('site.json')
ABOUT  = load('about.json')
ABOUT_EN = load('about_en.json')
VISIT  = load('visit.json')
GUIDE  = load('guide.json')
RENTAL = load('rental.json')
EXH    = sorted(loadall('exhibitions'), key=lambda e: e['start'], reverse=True)
ART    = sorted(loadall('artists'), key=lambda a: a['order'])
BYSLUG = {a['slug']: a for a in ART}
BASE   = SITE['url'].rstrip('/')
LOGO   = open(os.path.join(ROOT, 'templates', 'logo_symbol.svg'), encoding='utf-8').read().strip()
JAR    = open(os.path.join(ROOT, 'templates', 'jar_path.svg'), encoding='utf-8').read().strip()

# ─────────────────────────── 이미지
MANIFEST_P = os.path.join(ROOT, 'images.json')
MANIFEST = json.load(open(MANIFEST_P, encoding='utf-8'))
WIDTHS = [400, 800, 1400]
_dirty = False

def _derive_new(src):
    """images.json 에 없는 이미지: _build/images/ 의 원본에서 400/800/1400 을 만든다."""
    global _dirty
    from PIL import Image
    rel = src.lstrip('/').replace('images/', '', 1)
    base, _ = os.path.splitext(rel)
    cands = [p for p in glob.glob(os.path.join(ROOT, 'images', base + '.*'))]
    if not cands:
        raise SystemExit(f'이미지 원본이 없습니다: _build/images/{rel}')
    im = Image.open(cands[0]); W, H = im.size
    outs = []
    for w in WIDTHS:
        if w > W and outs: break
        w = min(w, W)
        op = os.path.join(OUT, 'images', f'{base}-{w}.jpg')
        os.makedirs(os.path.dirname(op), exist_ok=True)
        if not CHECK and not os.path.exists(op):
            im2 = im.copy(); im2.thumbnail((w, w * 4), Image.LANCZOS)
            im2.convert('RGB').save(op, 'JPEG', quality=80, optimize=True, progressive=True)
        outs.append(w)
        if w >= W: break
    MANIFEST[src] = {'w': W, 'h': H, 'v': outs}
    _dirty = True

def variants(src):
    if src not in MANIFEST: _derive_new(src)
    m = MANIFEST[src]
    base = os.path.splitext(src)[0]
    outs = [(w, f'{base}-{w}.jpg') for w in m['v']]
    return outs, m['w'], m['h']

def _srcset(outs): return ', '.join(f'{u} {w}w' for w, u in outs)
def _fallback(outs): return outs[min(1, len(outs) - 1)][1]

def img(src, ratio=None, pos='center', alt='', cls='', lazy=True, ph='', sizes='100vw', zoom=None):
    st = f' style="aspect-ratio:{ratio}"' if ratio else ''
    if not src:
        return f'<div class="ph {cls}"{st} data-ph="{ph}"></div>'
    outs, W, H = variants(src)
    lz = ' loading="lazy" decoding="async"' if lazy else ' fetchpriority="high"'
    z = ''
    zc = ''
    if zoom is not None:
        zc = 'zoomable '
        z = f' data-full="{outs[-1][1]}" data-cap="{html.escape(zoom, quote=True)}"'
    return (f'<div class="ph hasim {zc}{cls}"{st}{z}>'
            f'<img class="im" src="{_fallback(outs)}" srcset="{_srcset(outs)}" sizes="{sizes}" width="{W}" height="{H}" '
            f'alt="{html.escape(alt, quote=True)}"{lz} style="object-position:{pos}"></div>')

def wim(src, cap, sizes):
    outs, W, H = variants(src)
    a = html.escape(cap, quote=True)
    return (f'<div class="wim zoomable" data-full="{outs[-1][1]}" data-cap="{a}">'
            f'<img src="{_fallback(outs)}" srcset="{_srcset(outs)}" sizes="{sizes}" width="{W}" height="{H}" '
            f'alt="{a}" loading="lazy" decoding="async"></div>')

# ─────────────────────────── 공통 틀
FONTS = ('<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/static/pretendard.min.css">\n'
         '<link rel="preconnect" href="https://fonts.googleapis.com">\n'
         '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>\n'
         '<link href="https://fonts.googleapis.com/css2?family=Noto+Serif+KR:wght@300;400;500;600;700&family=Libre+Baskerville:ital,wght@0,400;0,700;1,400&display=swap" rel="stylesheet">\n')

def head(title, desc, path, lang='ko', alternates=None, extra_style=''):
    url = BASE + path
    t = html.escape(title, quote=True); d = html.escape(desc, quote=True)
    site = SITE['og_site_name'] if lang == 'ko' else SITE['name_en']
    robots = '' if SITE.get('indexable', True) else '<meta name="robots" content="noindex, nofollow">\n'
    alt = ''.join(f'<link rel="alternate" hreflang="{l}" href="{BASE + p}">\n' for l, p in (alternates or []))
    return (f'<!DOCTYPE html>\n<html lang="{lang}">\n<head>\n<meta charset="UTF-8">\n'
            f'<meta name="viewport" content="width=device-width, initial-scale=1.0">\n'
            f'<title>{t}</title>\n<meta name="description" content="{d}">\n{robots}'
            f'<meta name="theme-color" content="#1B2166">\n'
            f'<meta property="og:site_name" content="{site}">\n'
            f'<meta property="og:title" content="{t}">\n<meta property="og:description" content="{d}">\n'
            f'<meta property="og:type" content="website">\n'
            f'<meta property="og:locale" content="{"ko_KR" if lang == "ko" else "en_US"}">\n'
            f'<meta property="og:url" content="{url}">\n'
            f'<meta property="og:image" content="{BASE}/assets/og.png">\n'
            f'<meta property="og:image:width" content="1200">\n<meta property="og:image:height" content="630">\n'
            f'<meta property="og:image:alt" content="{site}">\n'
            f'<meta name="twitter:card" content="summary_large_image">\n'
            f'<link rel="canonical" href="{url}">\n{alt}'
            f'<link rel="icon" href="/assets/favicon.svg">\n{FONTS}'
            f'<link rel="stylesheet" href="/assets/style.css">\n{extra_style}</head>\n<body>\n'
            f'<svg style="display:none">{LOGO}</svg>\n')

def header(active='', lang='ko'):
    items = ''
    for slug, ko, en in SITE['nav']:
        href = f'/{slug}/'
        if lang == 'en' and slug in SITE.get('en_pages', []): href = f'/en/{slug}/'
        cls = ' class="active"' if slug == active else ''
        label = en if lang == 'en' else f'{ko} <em>{en}</em>'
        items += f'    <a href="{href}"{cls} data-ko="{ko}" data-en="{en}">{label}</a>\n'
    ko_on = ' class="on"' if lang == 'ko' else ''
    en_on = ' class="on"' if lang == 'en' else ''
    logo = '<span class="txt en" id="logoTxt">TVG</span>' if lang == 'en' else '<span class="txt" id="logoTxt">테오화랑</span>'
    return (f'<header>\n  <div class="util"><span><button id="ko"{ko_on}>KO</button> / <button id="en"{en_on}>EN</button></span></div>\n'
            f'  <div class="bar">\n    <a href="/" class="logo"><svg><use href="#mark"/></svg>{logo}</a>\n'
            f'    <button class="burger" id="burger" aria-label="메뉴"><i></i><i></i><i></i></button>\n  </div>\n'
            f'  <nav class="panel" id="panel">\n{items}  </nav>\n</header>\n<main>\n')

def footer(lang='ko'):
    ig = SITE['instagram']
    if lang == 'en':
        links = ''.join(f'<a href="{"/en/" + sl + "/" if sl in SITE.get("en_pages", []) else "/" + sl + "/"}">{en}</a>' for sl, ko, en in SITE['nav'])
        name = SITE['name_en']
    else:
        links = ''.join(f'<a href="/{sl}/">{ko}</a>' for sl, ko, en in SITE['nav'])
        name = SITE['footer_name']
    return (f'</main>\n<footer class="site">\n  <div class="fw">\n'
            f'    <a href="/" class="fl"><svg><use href="#mark"/></svg><b>TVG</b></a>\n'
            f'    <div class="fname">{name}</div>\n'
            f'    <nav class="fnav">{links}<a href="{ig["url"]}" target="_blank" rel="noopener" class="ig">{ig["handle"]}</a></nav>\n'
            f'    <div class="fcopy">© {SITE["copyright_year"]} TVG</div>\n  </div>\n</footer>\n'
            f'<script src="/assets/site.js" defer></script>\n</body>\n</html>')

WRITTEN = []
def write(path, html_text):
    """path: '/exhibitions/x/' 형태"""
    rel = path.strip('/')
    fp = os.path.join(OUT, rel, 'index.html') if rel else os.path.join(OUT, 'index.html')
    old = open(fp, encoding='utf-8').read() if os.path.exists(fp) else None
    if old != html_text:
        WRITTEN.append(path)
        if not CHECK:
            os.makedirs(os.path.dirname(fp), exist_ok=True)
            open(fp, 'w', encoding='utf-8').write(html_text)

def page(path, title, desc, body, active='', **kw):
    lang = kw.get('lang', 'ko')
    write(path, head(title, desc, path, lang, kw.get('alternates'), kw.get('extra_style', ''))
          + header(active, lang) + body + footer(lang))
    SITEMAP.append(path)

SITEMAP = []

# ─────────────────────────── 날짜
TYPE = {'solo': 'Solo', 'duo': 'Duo', 'group': 'Group'}
def fdate(s):
    y, m, d = s.split('-'); return f"{y}. {int(m)}. {int(d)}"
def period(e):
    a = fdate(e['start']); b = e.get('end')
    if not b: return a
    ys = e['start'][:4]; ye, me, de = b.split('-')
    return f"{a} — {fdate(b)}" if ys != ye else f"{a} — {int(me)}. {int(de)}"
def phase(e):
    if e['start'] > TODAY: return 'upcoming'
    if e.get('end') and e['end'] < TODAY: return 'past'
    return 'current'
STATUS = {'past': 'Past Exhibition', 'current': 'Current Exhibition', 'upcoming': 'Upcoming Exhibition'}

def tbl(rows, nl=False):
    sep = '\n   ' if nl else ''
    out = '<div class="tbl">' + ''.join(f'{sep}<div class="r"><div class="k">{k}</div><div class="v">{v}</div></div>' for k, v in rows) + '</div>'
    return out

# ─────────────────────────── 부품
def exh_row(e):
    return (f'<a href="/exhibitions/{e["slug"]}/" class="arc-row">'
            f'<div class="top"><span class="yr">{period(e)}</span>'
            f'<span class="ty">{TYPE.get(e["type"], "")}</span></div>'
            f'<div class="ti">{e["title_ko"]}</div>'
            f'<div class="ar">{e.get("subtitle_ko") or ""}</div></a>')

def art_card(a):
    p = a.get('card') or {}
    pic = img(p.get('src'), '3/4', p.get('pos', 'center 28%'), a['name_ko'], ph='인물',
              sizes='(min-width:700px) 25vw, 50vw')
    return (f'<a href="/artists/{a["slug"]}/" class="art-card">{pic}'
            f'<div class="kn">{a["name_ko"]}</div><div class="en">{a["name_en"]}</div>'
            + (f'<div class="yr">b. {a["born"]}</div>' if a.get('born') else '') + '</a>')

def work_item(w):
    if w.get('image'):
        pic = wim(w['image'], w['title'], '(min-width:1000px) 320px, (min-width:700px) 46vw, 92vw')
    else:
        pic = '<div class="ph" data-ph="작품"></div>'
    who = (w['artist'] + ' ') if w.get('artist') else ''
    cap = f'<b>{who}《{w["title"]}》, {w["year"]}</b>'
    if w.get('medium'): cap += w['medium'] + '<br>'
    if w.get('size'): cap += w['size'] + '<br>'
    if w.get('collection'): cap += f'<span class="coll">{w["collection"]}</span><br>'
    return f'<div class="work">{pic}<div class="cap">{cap}</div></div>'

def cv_block(title, rows):
    lis = ''.join(f'<li><span>{y}</span>{t}</li>' for y, t in rows)
    return f'<div class="cv-block"><h4>{title}</h4><ul>{lis}</ul></div>'

def brand_section(B):
    if not B: return ''
    dls = ''.join(f'<a href="{u}" class="more dl" download>{n}</a>' for n, u in B['files'])
    return (f'\n<section class="block tight wide"><span class="eyebrow">{B["title"]}</span>'
            f'<div class="two brandsec"><div class="brand-mark"><img src="/assets/brand/tvg-mark.svg" alt="{B["alt"]}" width="575" height="403"></div>'
            f'<div><p class="lead">{B["story"]}</p><p class="tnote">{B["usage"]}</p><div class="btn2">{dls}</div></div></div></section>')

# ─────────────────────────── 페이지
def page_home():
    st = SITE['home'].get('state', 'auto')
    cur = next((e for e in EXH if phase(e) == 'current'), None)
    nxt = next((e for e in reversed(EXH) if phase(e) == 'upcoming'), None)
    if st == 'auto': st = 'current' if cur else ('upcoming' if nxt else 'none')
    ig = SITE['instagram']['url']
    if st == 'none':
        hero = (f'<div class="notice"><span class="nbadge">준비 중</span>\n'
                f'    <span>다음 전시를 준비하고 있습니다. 일정이 정해지면 이곳과 <a href="{ig}" target="_blank" rel="noopener"><b>인스타그램</b></a>에 안내드립니다.</span></div>\n'
                f'  <div class="prep">\n    <svg class="jar" viewBox="0 0 240 244" role="img" aria-label="달항아리">{JAR}</svg>\n'
                f'    <div class="prep-txt">다음 전시를 준비하고 있습니다</div>\n'
                f'    <div class="prep-sub">NEXT EXHIBITION IN PREPARATION</div>\n'
                f'    <div class="btn2" style="justify-content:center">\n'
                f'      <a href="/exhibitions/" class="more">지난 전시</a><a href="/artists/" class="more">작가</a></div>\n  </div>')
    else:
        e = cur if st == 'current' else nxt
        h = e.get('hero') or {}
        notice = ''
        if st == 'upcoming':
            notice = (f'<div class="notice"><span class="nbadge">예정</span>\n'
                      f'    <span>다음 전시 《{e["title_ko"]}》 · {fdate(e["start"])} 개막</span></div>\n  ')
        hero = (f'{notice}<div class="hero">{img(h.get("src"), None, h.get("pos", "center 62%"), e["title_ko"], lazy=False)}\n'
                f'    <div class="hero-meta wide"><div class="status">{STATUS[phase(e)].replace(" Exhibition", "")} Exhibition</div>\n'
                f'      <h1 class="exh">{e["title_ko"]}</h1>\n'
                f'      <div class="who">{e.get("subtitle_ko", "")}<br>{period(e)}</div>\n'
                f'      <a href="/exhibitions/{e["slug"]}/" class="more mt">전시 보기</a></div></div>')
    arts = ''.join(art_card(a) for a in ART[:4])
    rows = ''.join(exh_row(e) for e in EXH[:5])
    lead = ABOUT['paras'][0].split(ABOUT['home_lead_cut'])[0].strip()
    visit = tbl([('주소', SITE['address_ko']), ('시간', SITE['hours']), ('휴관', SITE['closed']), ('관람료', SITE['admission'])])
    ld = json.dumps(SITE['structured_data'], ensure_ascii=False)
    body = f'''<div class="home{' st-none' if st == 'none' else ''}">
  <div class="h-wrap">{hero}</div>
  <section class="block wide sec-art">
    <div class="head-row"><span class="eyebrow">Artists</span><a href="/artists/" class="more">전체</a></div>
    <div class="art-grid">{arts}</div>
  </section>
  <section class="block wide sec-exh">
    <div class="head-row"><span class="eyebrow">Exhibitions</span><a href="/exhibitions/" class="more">전체</a></div>
    <div class="arc">{rows}</div>
  </section>
  <section class="block tight mid sec-about">
    <span class="eyebrow">About</span>
    <p class="lead">{lead}</p>
    <a href="/about/" class="more mt">화랑 소개</a>
  </section>
  <section class="block wide sec-visit">
    <span class="eyebrow">Visit</span>
    {visit}
    <a href="/visit/" class="more mt">오시는 길</a>
  </section>
</div><script type="application/ld+json">{ld}</script>'''
    page('/', SITE['og_site_name'], f"테오화랑 · {SITE['address_ko']} · {SITE['opened']} 개관", body)

def page_exhibitions():
    rows = ''.join(exh_row(e) for e in EXH)
    body = f'''<section class="block wide">
  <h1 class="pg">전시 &nbsp;EXHIBITIONS</h1>
  <div class="arc">{rows}</div>
</section>'''
    page('/exhibitions/', '전시 — 테오화랑', '테오화랑 전시 아카이브', body, 'exhibitions')

def page_exhibition(e, prev, nxt):
    ph = phase(e)
    h = e.get('hero') or {}
    body = f'''<section class="ex-head wide">
    <div class="status past">{STATUS[ph]}</div>
    <h1 class="exh">{e['title_ko']}</h1>
    <div class="who">{e.get('subtitle_ko') or ''}<br>{period(e)}{' · 종료' if ph == 'past' else ''}</div>
  </section>'''
    if h.get('src'):
        if h.get('mode') == 'poster':
            fig = img(h['src'], '1838/2600', 'center', e['title_ko'], lazy=False,
                      sizes='(min-width:700px) 400px, 76vw', zoom=e['title_ko'])
            body += f'<figure class="exfig poster wide">{fig}</figure>'
        else:
            fig = img(h['src'], '3/2', h.get('pos', 'center 58%'), e['title_ko'], lazy=False,
                      sizes='(min-width:1000px) 1000px, 100vw', zoom=e['title_ko'])
            body += f'<figure class="exfig wide">{fig}</figure>'
    if e.get('stub'):
        links = ''.join(f'<a href="/artists/{s}/" class="more">{BYSLUG[s]["name_ko"]}</a>'
                        for s in (e.get('artists') or []) if s in BYSLUG)
        body += ('<section class="block mid"><div class="prep-box"><p>이 전시의 기록을 정리하고 있습니다.</p>'
                 + (f'<div class="btn2">{links}</div>' if links else '') + '</div></section>')
    if e.get('lead_ko'):
        body += f'<section class="block mid"><p class="lead">{e["lead_ko"]}</p></section>'
    if e.get('works'):
        body += ('<section class="block wide" style="padding-top:0"><span class="eyebrow">Works</span><div class="works">'
                 + ''.join(work_item(w) for w in e['works']) + '</div></section>')
    if e.get('installs'):
        cap = f'{e["title_ko"]} 설치 전경'
        ivs = ''.join(img(s, '3/2', 'center', cap, cls='bcd'[i % 3], sizes='(min-width:700px) 50vw, 100vw', zoom=cap)
                      for i, s in enumerate(e['installs']))
        credit = (e.get('photo_credit') or '')
        note = f'<p class="note">사진 ⓒ {credit}</p>' if credit else ''
        body += f'<section class="block tight wide"><span class="eyebrow">Installation Views</span><div class="installs">{ivs}</div>{note}</section>'
    for s in e.get('artist_sections') or []:
        a = BYSLUG[s]
        pub = a.get('public_works', [])[:4]
        body += (f'<section class="block tight mid"><span class="eyebrow">작가</span><div class="two"><div>'
                 f'<h3 class="a-nm">{a["name_ko"]}</h3><div class="a-en">{a["name_en"]}</div>'
                 f'{cv_block("주요 이력", a.get("highlights", []))}'
                 f'<a href="/artists/{a["slug"]}/" class="more">작가 페이지</a></div><div>'
                 f'{cv_block("미술관 소장", [("—", c) for c in a.get("collections", [])])}'
                 f'{cv_block("공공 설치", [("—", c) for c in pub])}</div></div></section>')
    if e.get('statement_html'):
        body += f'<section class="block narrow stmt"><span class="eyebrow" style="border-top:none;padding-top:0">서문</span>{e["statement_html"]}</section>'
    elif e.get('statement_ko'):
        ps = ''.join(f'<p>{t}</p>' for t in e['statement_ko'])
        by = f'<div class="by">글 · {e["statement_author"]}</div>' if e.get('statement_author') else ''
        if e.get('statement_notes'):
            by += '<div class="stnote">' + ''.join(f'<p class="nt">{n}</p>' for n in e['statement_notes']) + '</div>'
        body += f'<section class="block narrow stmt"><span class="eyebrow" style="border-top:none;padding-top:0">서문</span>{ps}{by}</section>'
    venue = e.get('venue_html') or '테오화랑'
    rows = [('기간', period(e)), ('장소', venue)]
    who = []
    for p in e.get('participants') or []:
        who.append(f'<a href="/artists/{p}/">{BYSLUG[p]["name_ko"]}</a>' if p in BYSLUG else p)
    if who: rows.append(('참여작가', ' · '.join(who)))
    rows += [tuple(r) for r in e.get('info') or []]
    body += f'<section class="block tight mid"><span class="eyebrow">전시 정보</span>{tbl(rows)}</section>'
    def exlink(x, side):
        if not x: return '<span></span>'
        lab = '이전 전시' if side == 'prev' else '다음 전시'
        ar = '←' if side == 'prev' else '→'
        cls = 'exl' + (' r' if side == 'next' else '')
        return (f'<a href="/exhibitions/{x["slug"]}/" class="{cls}"><span class="l">{ar} {lab}</span>'
                f'<span class="t">{x["title_ko"]}</span><span class="d">{x["start"][:4]}</span></a>')
    body += ('<section class="block tight wide"><div class="exnav">'
             + exlink(prev, 'prev') + exlink(nxt, 'next') + '</div></section>')
    desc = (e.get('lead_ko') or e.get('subtitle_ko') or '')[:120]
    page(f'/exhibitions/{e["slug"]}/', f'{e["title_ko"]} — 테오화랑', desc, body, 'exhibitions')

def page_artists():
    body = f'''<section class="block wide">
  <h1 class="pg">작가 &nbsp;ARTISTS</h1>
  <div class="art-grid">{''.join(art_card(a) for a in ART)}</div>
</section>'''
    page('/artists/', '작가 — 테오화랑', '테오화랑과 함께하는 작가들', body, 'artists')

def page_artist(a):
    mine = [e for e in EXH if a['slug'] in (e.get('artists') or [])]
    p = a.get('portrait') or {}
    if p.get('src'):
        pic = img(p['src'], '4/3', p.get('pos', 'center 22%'), a['name_ko'], lazy=False,
                  sizes='(min-width:700px) 360px, 100vw')
    else:
        pic = ''
    lead = ''.join(f'<p class="lead">{t}</p>' for t in a.get('lead_ko') or [])
    if not lead:
        lead = ('<p class="prep-note">이 작가의 프로필을 준비하고 있습니다.'
                + (' 아래 전시에서 작업을 보실 수 있습니다.' if mine else '') + '</p>')
    if a.get('cv_pdf'):
        lead += f'<div class="cvrow"><a href="{a["cv_pdf"]}" class="more dl" download>CV 내려받기 (PDF)</a></div>'
    body = f'''<section class="block wide" style="padding-top:34px"><div class="art-head{'' if pic else ' nopic'}">
  {pic}
  <div><h1 class="exh" style="margin-bottom:6px">{a['name_ko']}</h1>
    <div class="a-en2">{a['name_en']}</div>
    {lead}</div>
</div></section>'''
    if a.get('works'):
        body += ('<section class="block wide" style="padding-top:0"><span class="eyebrow">Works</span><div class="works">'
                 + ''.join(work_item(w) for w in a['works']) + '</div></section>')
    if mine:
        rows = ''.join(f'<a class="r" href="/exhibitions/{e["slug"]}/"><span>{e["start"][:4]}</span>'
                       f'<span>《{e["title_ko"]}》</span><span>{TYPE.get(e["type"], "")}</span></a>' for e in mine)
        body += f'<section class="block tight mid"><span class="eyebrow">테오화랑과 함께한 전시</span>\n  <div class="together">{rows}</div></section>'
    if a.get('collections') or a.get('public_works'):
        body += ('<section class="block tight mid"><span class="eyebrow">소장 · 설치</span><div class="two">\n  '
                 + cv_block('미술관 소장', [('—', c) for c in a.get('collections', [])]) + '\n  '
                 + cv_block('공공 설치', [('—', c) for c in a.get('public_works', [])]) + '</div></section>')
    if a.get('press'):
        rows = ''
        for pr in a['press']:
            ti = pr['title']
            if pr.get('url'): ti = f'<a href="{pr["url"]}" target="_blank" rel="noopener">{ti}</a>'
            rows += (f'<div class="pr-row"><div class="top"><span class="dt">{pr["date"]}</span>'
                     f'<span class="ou">{pr["outlet"]}</span></div><div class="ti">{ti}</div></div>')
        body += f'<section class="block tight mid"><span class="eyebrow">Media &amp; Press</span><div class="press">{rows}</div></section>'
    if a.get('cv'):
        blocks = ''.join(cv_block(t, rows) for t, rows in a['cv'])
        body += (f'<section class="block tight mid cvsec"><details class="cvfold"><summary><span class="lb">CV 전체 보기</span></summary>'
                 f'<div class="two cvbody">{blocks}</div></details></section>')
    if a.get('_trail_nl'): body += '\n'
    desc = ((a.get('lead_ko') or [''])[0] or f"{a['name_ko']} {a['name_en']}")[:120]
    page(f'/artists/{a["slug"]}/', f'{a["name_ko"]} — 테오화랑', desc, body, 'artists')

def page_about():
    ps = '<hr class="sep">'.join(('<p class="first">' if i == 0 else '<p>') + t + '</p>' for i, t in enumerate(ABOUT['paras']))
    s = ABOUT['sign']
    sign = f'<div class="sign"><div class="dt">{s["date"]}</div><div class="who">{s["who_html"]}</div></div>'
    body = f'''<section class="block wide">
  <h1 class="pg">화랑 소개 &nbsp;ABOUT</h1>
  <div class="about-text">{ps}{sign}</div>
</section>''' + brand_section(ABOUT.get('brand'))
    alts = [('ko', '/about/'), ('en', '/en/about/')]
    page('/about/', '화랑 소개 — 테오화랑', ABOUT['paras'][0][:120], body, 'about', alternates=alts)

def page_about_en():
    E = ABOUT_EN
    ps = '<hr class="sep">'.join(('<p class="first">' if i == 0 else '<p>') + t + '</p>' for i, t in enumerate(E['paras']))
    s = E['sign']
    sign = f'<div class="sign"><div class="dt">{s["date"]}</div><div class="who">{s["who"]}</div></div>'
    more = ''.join(f'<hr class="sep"><h3>{sec["title"]}</h3>' + ''.join(f'<p>{p}</p>' for p in sec['paras']) for sec in E['sections'])
    more += f'<p class="note-ko">{E["note"]}</p>'
    body = f'''<section class="block wide">
  <h1 class="pg">ABOUT</h1>
  <div class="about-text">{ps}{sign}{more}</div>
</section>''' + brand_section(E.get('brand'))
    style = '''<style>
html[lang=en] .about-text p{font-family:'Libre Baskerville',Georgia,serif;font-size:14px;line-height:1.95}
html[lang=en] .about-text p.first{font-size:15.5px}
html[lang=en] .about-text h3{font-family:'Libre Baskerville',Georgia,serif;font-weight:400;font-size:13px;
  letter-spacing:.14em;text-transform:uppercase;color:var(--navy);margin:0 0 14px}
.about-text .note-ko{font-size:12px;color:var(--faint);margin-top:6px}
</style>
'''
    alts = [('ko', '/about/'), ('en', '/en/about/')]
    page('/en/about/', E['title'], E['description'], body, 'about', lang='en', alternates=alts, extra_style=style)

def page_visit():
    V = VISIT
    move = tbl(V['route'])
    info = tbl(V['viewing'])
    maps = ''.join(f'<a href="{u}" target="_blank" rel="noopener">{n}</a>' for n, u in V['maps'])
    body = f'''<section class="block wide">
  <h1 class="pg">오시는 길 &nbsp;VISIT</h1>
  <div class="two">
    <div><span class="eyebrow">오는 길</span>{move}
      <p class="tnote">{V['route_note']}</p></div>
    <div><span class="eyebrow">관람</span>{info}
      <p class="tnote">{V['viewing_note']}</p></div>
  </div>
  <div class="maplinks">{maps}</div>
</section>

<section class="block tight wide">
  <a href="/guide/" class="g-cta"><i>&rarr;</i><b>{V['guide_cta']['title']}</b>
    <span>{V['guide_cta']['text']}</span></a>
</section>'''
    page('/visit/', '오시는 길 — 테오화랑', SITE['address_ko'], body, 'visit')

def page_guide():
    G = GUIDE
    def item(it):
        walk = f'<div class="walk">{it["walk"]}</div>' if it.get('walk') else ''
        tx = f'<p class="tx">{it["text"]}</p>' if it.get('text') else ''
        ad = f'<div class="ad"><b>주소</b>{it["addr"]}</div>' if it.get('addr') else ''
        return (f'<div class="g-item"><div class="nm">{it["name"]}</div>{walk}\n'
                f'        <div class="ds">{it.get("desc", "")}</div>\n'
                f'        <div class="g-more">{tx}{ad}'
                f'<a href="{it["naver"]}" target="_blank" rel="noopener" class="mapbtn">네이버 지도</a>'
                f'<a href="{it["kakao"]}" target="_blank" rel="noopener" class="mapbtn">카카오맵</a></div></div>')
    cols = ''
    for side in G['columns']:
        col = ''
        for g in side:
            its = [i for i in g['items'] if not i.get('hidden')]
            if not its: continue
            col += f'<span class="eyebrow">{g["title"]}</span><div class="g-list">' + ''.join(item(i) for i in its) + '</div>'
        cols += f'<div>{col}</div>'
    intro = ''.join(f'<p>{p}</p>' for p in G['intro']) + (f'<p class="inote">{G["aside"]}</p>' if G.get('aside') else '')
    body = f'''<section class="block wide">
  <h1 class="pg">{G['series']} &nbsp;GUIDE</h1>
  <div class="gedit">{G['edition']}</div>
  <div class="g-intro plain">{intro}</div>\n  \n  <div class="two" style="margin-top:34px">{cols}</div>
  <div class="stamp">최종 확인 {G['updated']} &nbsp;·&nbsp; <em style="font-style:normal">EN</em> 표시는 영어 응대가 가능한 곳입니다</div>
</section>'''
    page('/guide/', f'[{G["series"]}] {G["edition"]} — 테오화랑', G['intro'][0][:120], body)

def page_contact():
    R = RENTAL
    steps = ''.join(f'<div class="s"><div class="n">{i + 1:02d}</div><div class="t"><b>{a}</b>{b}</div></div>'
                    for i, (a, b) in enumerate(R['steps']))
    plan = R['plan']
    planimg = wim(plan['src'], plan['caption'], '(min-width:700px) 46vw, 92vw')
    tel = f'<a href="tel:{SITE["tel_intl"].replace("-", "")}">{SITE["tel"]}</a>'
    mail = f'<a href="mailto:{SITE["email"]}">{SITE["email"]}</a>'
    body = f'''<section class="block wide">
  <h1 class="pg">대관 문의 &nbsp;CONTACT</h1>
  <div class="notice" style="margin:0 calc(var(--pad)*-1) 30px"><span>{R['notice']}</span></div>
  <div class="two">
    <div><div class="sub-h">공간 사양</div>{tbl(R['spec'])}<p class="tnote">{R['spec_note']}</p></div>
    <div><div class="sub-h">평면도</div><div class="planwrap">{planimg}<div class="pcred">{plan['credit']}</div></div></div>
  </div>
  <div class="block tight" style="padding-left:0;padding-right:0"><div class="two">
    <div><div class="sub-h">대관 조건</div>{tbl(R['terms'])}</div>
    <div><div class="sub-h">진행 절차</div><div class="steps">{steps}</div></div>
  </div></div>
</section>

<section class="block tight mid">
  <span class="eyebrow">문의</span>
  {tbl([('전화', tel), ('이메일', mail)])}
  <p class="tnote">{R['reply_note']}</p>
</section>'''
    page('/contact/', '대관 문의 — 테오화랑', '테오화랑 대관 안내 및 문의', body, 'contact')

def write_sitemap():
    lm = SITE.get('sitemap_lastmod') or TODAY
    pri = lambda p: '1.0' if p == '/' else ('0.8' if p.count('/') == 2 or p.startswith('/en/') else '0.6')
    body = ''.join(f'  <url><loc>{BASE}{p}</loc><lastmod>{lm}</lastmod><priority>{pri(p)}</priority></url>\n' for p in SITEMAP)
    txt = f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{body}</urlset>\n'
    fp = os.path.join(OUT, 'sitemap.xml')
    old = open(fp, encoding='utf-8').read() if os.path.exists(fp) else None
    if old != txt:
        WRITTEN.append('/sitemap.xml')
        if not CHECK: open(fp, 'w', encoding='utf-8').write(txt)

if __name__ == '__main__':
    page_home(); page_exhibitions(); page_artists(); page_about(); page_about_en()
    page_visit(); page_guide(); page_contact()
    for i, e in enumerate(EXH):
        page_exhibition(e, EXH[i + 1] if i + 1 < len(EXH) else None, EXH[i - 1] if i > 0 else None)
    for a in ART: page_artist(a)
    write_sitemap()
    if _dirty and not CHECK:
        json.dump(MANIFEST, open(MANIFEST_P, 'w', encoding='utf-8'), ensure_ascii=False, indent=1, sort_keys=True)
    print(('확인만 — ' if CHECK else '') + f'페이지 {len(SITEMAP)}개 · 바뀐 파일 {len(WRITTEN)}개')
    for p in WRITTEN: print('  ', p)
