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
ALLX   = sorted(loadall('exhibitions'), key=lambda e: e['start'], reverse=True)
EXH    = [e for e in ALLX if not e.get('external')]
PROJ   = [e for e in ALLX if e.get('external')]
ART    = sorted(loadall('artists'), key=lambda a: a['order'])
BYSLUG = {a['slug']: a for a in ART}
BASE   = SITE['url'].rstrip('/')
LOGO   = open(os.path.join(ROOT, 'templates', 'logo_symbol.svg'), encoding='utf-8').read().strip()
JAR    = open(os.path.join(ROOT, 'templates', 'jar_path.svg'), encoding='utf-8').read().strip()

# ─────────────────────────── 이미지
MANIFEST_P = os.path.join(ROOT, 'images.json')
MANIFEST = json.load(open(MANIFEST_P, encoding='utf-8'))
WIDTHS = [400, 800, 1400, 2200]   # 2200: 큰 화면·레티나용 (2026.11.30 추가)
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
        if w > W and outs:
            if W - outs[-1] < 300: break   # 원본이 바로 아래 단계와 비슷하면 생략
            w = W
        w = min(w, W)
        op = os.path.join(OUT, 'images', f'{base}-{w}.jpg')
        os.makedirs(os.path.dirname(op), exist_ok=True)
        if not CHECK and not os.path.exists(op):
            im2 = im.copy(); im2.thumbnail((w, w * 4), Image.LANCZOS)
            im2.convert('RGB').save(op, 'JPEG', quality=(84 if w > 1400 else 80), optimize=True, progressive=True)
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

def wim(src, cap, sizes, alt=None, sub=''):
    outs, W, H = variants(src)
    a = html.escape(cap, quote=True)
    sb = f' data-sub="{html.escape(sub, quote=True)}"' if sub else ''
    alt = a if alt is None else html.escape(alt, quote=True)
    return (f'<div class="wim zoomable" data-full="{outs[-1][1]}" data-cap="{a}"{sb}>'
            f'<img src="{_fallback(outs)}" srcset="{_srcset(outs)}" sizes="{sizes}" width="{W}" height="{H}" '
            f'alt="{alt}" loading="lazy" decoding="async"></div>')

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
            f'<meta property="og:image" content="{BASE}/assets/og-tvg4.png">\n'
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
    home = '/en/' if lang == 'en' else '/'
    return (f'<header>\n  <div class="util"><span><button id="ko"{ko_on}>KO</button> / <button id="en"{en_on}>EN</button></span></div>\n'
            f'  <div class="bar">\n    <a href="{home}" class="logo"><svg><use href="#mark"/></svg>{logo}</a>\n'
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
            f'    <a href="{"/en/" if lang == "en" else "/"}" class="fl"><svg><use href="#mark"/></svg><b>TVG</b></a>\n'
            f'    <div class="fname">{name}</div>\n'
            f'    <nav class="fnav">{links}<a href="{ig["url"]}" target="_blank" rel="noopener" class="ig">{ig["handle"]}</a></nav>\n'
            f'    <div class="fcopy">© {SITE["copyright_year"]} TVG<a href="{"/en/logo/" if lang == "en" else "/logo/"}" class="flogo">{"Logo" if lang == "en" else "로고"}</a></div>\n  </div>\n</footer>\n'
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
    alts = kw.get('alternates')
    if alts is None and kw.get('pair'):
        ko = path if lang == 'ko' else (path[3:] or '/')
        alts = [('ko', ko), ('en', '/en' + ko)]
    write(path, head(title, desc, path, lang, alts, kw.get('extra_style', ''))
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

# ─────────────────────────── 언어
U = {
 'ko': dict(all='전체', about='화랑 소개', visit='오시는 길', past='지난 전시', artists='작가', see='전시 보기',
            prep_badge='준비 중', soon='예정', stub='이 전시의 기록을 정리하고 있습니다.', ended=' · 종료',
            works='Works', inst='Installation Views', inst_cap='설치 전경', artist='작가', hi='주요 이력', coll='미술관 소장',
            pub='공공 설치', artist_page='작가 페이지', stmt='서문', by='글 · ', info='전시 정보', dates='기간', venue='장소',
            people='참여작가', prev='이전 전시', next='다음 전시', together='테오화랑과 함께한 전시', collpub='소장 · 설치',
            cvall='CV 전체 보기', cvpdf='CV 내려받기 (PDF)', nopro='이 작가의 프로필을 준비하고 있습니다.',
            nopro2=' 아래 전시에서 작업을 보실 수 있습니다.', views='전시 전경', exh_pg='전시 &nbsp;EXHIBITIONS',
            art_pg='작가 &nbsp;ARTISTS', ph_work='작품', ph_person='인물'),
 'en': dict(all='All', about='About', visit='Visit', past='Past exhibitions', artists='Artists', see='View exhibition',
            prep_badge='Soon', soon='Upcoming', stub='The record of this exhibition is being prepared.', ended='',
            works='Works', inst='Installation Views', inst_cap='installation view', artist='Artist', hi='Highlights',
            coll='Museum Collections', pub='Public Works', artist_page='Artist page', stmt='Statement', by='Text · ',
            info='Exhibition Information', dates='Dates', venue='Venue', people='Artists', prev='Previous', next='Next',
            together='Exhibitions at TVG Gallery', collpub='Collections · Public Works', cvall='Full CV',
            cvpdf='Download CV (PDF, Korean)', nopro='This artist’s profile is being prepared.',
            nopro2=' Their work can be seen in the exhibitions below.', views='Installation Views',
            exh_pg='EXHIBITIONS', art_pg='ARTISTS', ph_work='Work', ph_person='Portrait'),
}
CV_HEAD_EN = {'주요 전시': 'Selected Exhibitions', '개인전': 'Solo Exhibitions', '단체전': 'Group Exhibitions', '단체전 · 아트페어': 'Group Exhibitions · Art Fairs',
              '수상': 'Awards', '학력': 'Education', '강의': 'Teaching', '강연': 'Lectures', '학력 · 경력': 'Education · Career'}

def L(lang, path): return path if lang == 'ko' else '/en' + path
def tx(o, key, lang):
    if lang == 'en' and o.get(key + '_en'): return o[key + '_en']
    return o.get(key + '_ko') if (key + '_ko') in o else o.get(key)
def nm(s, lang):
    if lang != 'en': return s
    for a in ART:
        if a['name_ko'] == s: return ' '.join(w.capitalize() for w in a['name_en'].split())
    return SITE.get('names_en', {}).get(s, s)
def aname(a, lang):
    return ' '.join(w.capitalize() for w in a['name_en'].split()) if lang == 'en' else a['name_ko']
def etitle(e, lang): return tx(e, 'title', lang)
def esub(e, lang): return tx(e, 'subtitle', lang) or ''
def evenue(e, lang):
    return (e.get('venue_en') or 'TVG Gallery') if lang == 'en' else (e.get('venue_ko') or e.get('venue_html') or '테오화랑')
def ewho(e, lang):
    names = [aname(BYSLUG[p], lang) if p in BYSLUG else nm(p, lang) for p in (e.get('participants') or [])]
    s = '<br>'.join(' · '.join(names[i:i + 4]) for i in range(0, len(names), 4))
    cur = next((v for k, v in (e.get('info') or []) if k == '기획'), None)
    if cur:
        s += (f' (기획: {cur})' if lang != 'en' else f' (Curated by {nm(cur, lang)})')
    return s or esub(e, lang)

# ─────────────────────────── 부품
def exh_row(e, lang='ko'):
    return (f'<a href="{L(lang, "/exhibitions/" + e["slug"] + "/")}" class="arc-row">'
            f'<div class="top"><span class="yr">{period(e)}</span>'
            f'<span class="ty">{"Project" if e.get("external") else TYPE.get(e["type"], "")}</span></div>'
            f'<div class="ti">{etitle(e, lang)}</div>'
            f'<div class="ar">{ewho(e, lang)}{("<br>" + evenue(e, lang)) if e.get("external") else ""}</div></a>')

def art_card(a, lang='ko'):
    p = a.get('card') or {}
    pic = img(p.get('src'), '3/4', p.get('pos', 'center 28%'), aname(a, lang), ph=U[lang]['ph_person'],
              sizes='(min-width:700px) 25vw, 50vw')
    sub = a['name_ko'] if lang == 'en' else a['name_en']
    return (f'<a href="{L(lang, "/artists/" + a["slug"] + "/")}" class="art-card">{pic}'
            f'<div class="kn">{aname(a, lang)}</div><div class="en">{sub}</div>'
            + (f'<div class="yr">b. {a["born"]}</div>' if a.get('born') else '') + '</a>')

def work_item(w, lang='ko'):
    import re as _re
    title = tx(w, 'title', lang) or ''
    who = (nm(w['artist'], lang) + (', ' if title else '')) if w.get('artist') else ''
    t = (f'〈{title}〉' if lang == 'ko' else f'<i>{title}</i>') if title else ''
    yr = f', {tx(w, "year", lang)}' if w.get('year') else ''
    head_txt = _re.sub(r'<[^>]+>', '', f'{who}{t}{yr}').strip()
    sub = ' · '.join(x for x in (tx(w, 'medium', lang) if w.get('medium') else '', tx(w, 'size', lang) if w.get('size') else '') if x)
    if w.get('image'):
        pic = wim(w['image'], head_txt, '(min-width:1000px) 320px, (min-width:700px) 46vw, 92vw', alt=title or head_txt, sub=sub)
    else:
        pic = f'<div class="ph" data-ph="{U[lang]["ph_work"]}"></div>'
    cap = f'<b>{who}{t}{yr}</b>' if (who or t) else ''
    if w.get('medium'): cap += tx(w, 'medium', lang) + '<br>'
    if w.get('size'): cap += tx(w, 'size', lang) + '<br>'
    if w.get('collection'): cap += f'<span class="coll">{tx(w, "collection", lang)}</span><br>'
    note = f'<div class="wnote" hidden>{w["_note"]}</div>' if w.get('_note') else ''
    sc = f' data-scale="{w["scale"]}"' if w.get('scale') else ''
    return f'<div class="work"{sc}>{pic}<div class="cap">{cap}</div>{note}</div>'

def cv_block(title, rows):
    lis = ''.join(f'<li><span>{y}</span>{t}</li>' for y, t in rows)
    return f'<div class="cv-block"><h4>{title}</h4><ul>{lis}</ul></div>'

def brand_section(B):
    if not B: return ''
    dls = ''.join(f'<a href="{u}" class="more dl" download>{n}</a>' for n, u in B['files'])
    return (f'\n<section class="block tight wide"><span class="eyebrow">{B["title"]}</span>'
            f'<div class="two brandsec"><div class="brand-mark"><img src="/assets/brand/tvg-mark.svg" alt="{B["alt"]}" width="575" height="403"></div>'
            f'<div><p class="lead">{B["story"]}</p><p class="tnote">{B["usage"]}</p><div class="btn2">{dls}</div></div></div></section>')

def views_of(e):
    """전시의 설치 전경 사진 목록 (없으면 가로 대표 사진)"""
    if e.get('installs'): return list(e['installs'])
    h = e.get('hero') or {}
    return [h['src']] if h.get('src') and h.get('mode') != 'poster' else []

# ─────────────────────────── 페이지
def page_home(lang='ko'):
    u = U[lang]
    st = SITE['home'].get('state', 'auto')
    cur = next((e for e in EXH if phase(e) == 'current'), None)
    nxt = next((e for e in reversed(EXH) if phase(e) == 'upcoming'), None)
    if st == 'auto': st = 'current' if cur else ('upcoming' if nxt else 'none')
    ig = SITE['instagram']['url']
    if st == 'none':
        if lang == 'ko':
            msg = f'다음 전시를 준비하고 있습니다. 일정이 정해지면 이곳과 <a href="{ig}" target="_blank" rel="noopener"><b>인스타그램</b></a>에 안내드립니다.'
            big = '다음 전시를 준비하고 있습니다'
        else:
            msg = f'The next exhibition is in preparation. Dates will be announced here and on <a href="{ig}" target="_blank" rel="noopener"><b>Instagram</b></a>.'
            big = 'The next exhibition is in preparation'
        hero = (f'<div class="notice"><span class="nbadge">{u["prep_badge"]}</span>\n'
                f'    <span>{msg}</span></div>\n'
                f'  <div class="prep">\n    <svg class="jar" viewBox="0 0 240 244" role="img" aria-label="{"달항아리" if lang == "ko" else "Moon jar"}">{JAR}</svg>\n'
                f'    <div class="prep-txt">{big}</div>\n'
                f'    <div class="prep-sub">NEXT EXHIBITION IN PREPARATION</div>\n'
                f'    <div class="btn2" style="justify-content:center">\n'
                f'      <a href="{L(lang, "/exhibitions/")}" class="more">{u["past"]}</a><a href="{L(lang, "/artists/")}" class="more">{u["artists"]}</a></div>\n  </div>')
    else:
        e = cur if st == 'current' else nxt
        h = e.get('hero') or {}
        notice = ''
        if st == 'upcoming':
            txt = (f'다음 전시 《{etitle(e, lang)}》 · {fdate(e["start"])} 개막' if lang == 'ko'
                   else f'Next: <i>{etitle(e, lang)}</i> · opens {fdate(e["start"])}')
            notice = f'<div class="notice"><span class="nbadge">{u["soon"]}</span>\n    <span>{txt}</span></div>\n  '
        meta = (f'    <div class="hero-meta wide"><div class="status">{STATUS[phase(e)]}</div>\n'
                f'      <h1 class="exh">{etitle(e, lang)}</h1>\n'
                f'      <div class="who">{ewho(e, lang)}<br>{period(e)}</div>\n'
                f'      <a href="{L(lang, "/exhibitions/" + e["slug"] + "/")}" class="more mt">{u["see"]}</a></div>')
        if h.get('mode') == 'poster':
            pimg = img(h.get("src"), h.get("ratio", "1838/2600"), "center", etitle(e, lang), lazy=False, sizes="(min-width:700px) 400px, 76vw")
            hero = f'{notice}<div class="hero poster">{pimg}</div><div class="hero">\n{meta}</div>'
        else:
            hero = f'{notice}<div class="hero">{img(h.get("src"), None, h.get("pos", "center 62%"), etitle(e, lang), lazy=False)}\n{meta}</div>'
    arts = ''.join(art_card(a, lang) for a in ART[:4])
    rows = ''.join(exh_row(e, lang) for e in EXH[:5])
    if lang == 'ko':
        lead = ABOUT['paras'][0].split(ABOUT['home_lead_cut'])[0].strip()
        visit = tbl([('주소', SITE['address_ko']), ('시간', SITE['hours']), ('휴관', SITE['closed']), ('관람료', SITE['admission'])])
        ld = f'<script type="application/ld+json">{json.dumps(SITE["structured_data"], ensure_ascii=False)}</script>'
    else:
        lead = ABOUT_EN['home_lead']
        V = VISIT['en']
        visit = tbl([V['route'][0], V['viewing'][0], V['viewing'][1], V['viewing'][2]])
        ld = ''
    body = f'''<div class="home{' st-none' if st == 'none' else ''}">
  <div class="h-wrap">{hero}</div>
  <section class="block wide sec-art">
    <div class="head-row"><span class="eyebrow">Artists</span><a href="{L(lang, '/artists/')}" class="more">{u['all']}</a></div>
    <div class="art-grid">{arts}</div>
  </section>
  <section class="block wide sec-exh">
    <div class="head-row"><span class="eyebrow">Exhibitions</span><a href="{L(lang, '/exhibitions/')}" class="more">{u['all']}</a></div>
    <div class="arc">{rows}</div>
  </section>
  <section class="block tight mid sec-about">
    <span class="eyebrow">About</span>
    <p class="lead">{lead}</p>
    <a href="{L(lang, '/about/')}" class="more mt">{'화랑 소개 더 보기' if lang == 'ko' else 'Read more'}</a>
  </section>
  <section class="block wide sec-visit">
    <span class="eyebrow">Visit</span>
    {visit}
    <a href="{L(lang, '/visit/')}" class="more mt">{u['visit']}</a>
  </section>
</div>{ld}'''
    if lang == 'ko':
        page('/', SITE['og_site_name'], f"테오화랑 · {SITE['address_ko']} · {SITE['opened']} 개관", body, pair=True)
    else:
        page('/en/', SITE['name_en'], 'TVG Gallery · Seongsu-dong, Seoul · since 2021', body, lang='en', pair=True)

def page_exhibitions(lang='ko'):
    rows = ''.join(exh_row(e, lang) for e in EXH)
    body = f'''<section class="block wide">
  <h1 class="pg">{U[lang]['exh_pg']}</h1>
  <div class="arc">{rows}</div>
</section>'''
    if PROJ:
        pr = ''.join(exh_row(e, lang) for e in PROJ)
        lab = '외부 기획 &nbsp;PROJECTS' if lang == 'ko' else 'PROJECTS'
        note = ('테오화랑이 기획하거나 글을 쓴 외부 전시입니다.' if lang == 'ko' else 'Exhibitions outside the gallery curated or written by TVG Gallery.')
        body += f'''<section class="block wide" style="padding-top:0"><span class="eyebrow">{lab}</span><p class="note" style="margin:6px 0 14px">{note}</p>
  <div class="arc">{pr}</div>
</section>'''
    if lang == 'ko': page('/exhibitions/', '전시 — 테오화랑', '테오화랑 전시 아카이브', body, 'exhibitions', pair=True)
    else: page('/en/exhibitions/', 'Exhibitions — TVG Gallery', 'Exhibition archive of TVG Gallery, Seoul', body, 'exhibitions', lang='en', pair=True)

def book_section(e, lang):
    B = e.get('book')
    if not B: return ''
    import json as _j
    pages = [f"{B['dir']}{i:02d}.jpg" for i in range(B['n'])]
    data = _j.dumps({'pages': pages, 'w': B['w'], 'h': B['h'], 'hard': B.get('hard', []), 'blank': B.get('blank', []), **({'off': B['off']} if 'off' in B else {}), **({'total': B['total']} if 'total' in B else {})})
    t = (B.get('title_en') if lang == 'en' else B.get('title')) or ''
    eb = 'Booklet' if lang == 'en' else '전시 책자'
    hint = 'Drag a corner or use the arrows to turn the pages.' if lang == 'en' else '모서리를 끌거나 화살표를 눌러 넘겨 보세요.'
    first = pages[0]
    return (f'<section class="block tight wide"><span class="eyebrow">{eb}</span>'
            f'<div class="book" data-book=\'{data}\' data-l="{'Cover|Back' if lang == 'en' else '표지|뒷표지'}"><div class="book-stage"><img class="book-fallback" src="{first}" alt="{t}"></div>'
            f'<div class="book-ctl"><button type="button" class="bk-prev" aria-label="prev">←</button>'
            f'<span class="bk-num"></span><button type="button" class="bk-next" aria-label="next">→</button>'
            f'<button type="button" class="bk-big">{"Enlarge" if lang == "en" else "크게 보기"}</button></div>'
            f'<p class="note book-cap">{t}<span class="book-hint"> · {hint}</span></p></div></section>')

def page_exhibition(e, prev, nxt, lang='ko'):
    u = U[lang]; ph = phase(e); h = e.get('hero') or {}
    title = etitle(e, lang)
    body = f'''<section class="ex-head wide">
    <div class="status past">{('Project · ' + evenue(e, lang)) if e.get('external') else STATUS[ph]}</div>
    <h1 class="exh">{title}</h1>
    <div class="who">{esub(e, lang)}<br>{period(e)}{u['ended'] if ph == 'past' else ''}</div>
  </section>'''
    installs = list(e.get('installs') or [])
    bleed = None
    if h.get('src') and h.get('mode') != 'poster':
        bleed = h
        if h['src'] in installs: installs.remove(h['src'])
    elif installs and not e.get('no_bleed'):
        b = e.get('bleed') or installs[0]
        if b in installs: installs.remove(b)
        bleed = {'src': b, 'pos': e.get('bleed_pos', 'center')}
    if bleed:
        icap = f'{title} {u["inst_cap"]}'
        fig = img(bleed['src'], None, bleed.get('pos', 'center 58%'), icap, lazy=False, sizes='100vw', zoom=icap)
        body += f'<figure class="exfig bleed">{fig}</figure>'
    if h.get('src') and h.get('mode') == 'poster':
        fig = img(h['src'], h.get('ratio', '1838/2600'), 'center', title, lazy=False, sizes='(min-width:700px) 400px, 76vw', zoom=title)
        body += f'<figure class="exfig poster wide{" after-bleed" if bleed else ""}">{fig}</figure>'
    if e.get('stub'):
        links = ''.join(f'<a href="{L(lang, "/artists/" + s + "/")}" class="more">{aname(BYSLUG[s], lang)}</a>'
                        for s in (e.get('artists') or []) if s in BYSLUG)
        body += (f'<section class="block mid"><div class="prep-box"><p>{u["stub"]}</p>'
                 + (f'<div class="btn2">{links}</div>' if links else '') + '</div></section>')
    lead = tx(e, 'lead', lang)
    if lead:
        body += f'<section class="block mid"><p class="lead">{lead}</p></section>'
    works = [w for w in (e.get('works') or []) if not w.get('hide')]
    NOTE = {n['artist']: (n.get('html_en') if lang == 'en' and n.get('html_en') else n['html']) for n in (e.get('notes') or [])}
    for w in works: w['_note'] = (w.get('note_en') if lang == 'en' and w.get('note_en') else w.get('note')) or NOTE.get(w.get('artist'), '')
    if works:
        vw = ' data-viewer' if len(works) >= 3 else ''
        body += (f'<section class="block wide" style="padding-top:0"><span class="eyebrow">{('주요 작품' if lang == 'ko' else 'Selected Works') if e.get('external') else 'Works'}</span><div class="works"{vw}>'
                 + ''.join(work_item(w, lang) for w in works) + '</div></section>')
    if installs:
        cap = f'{title} {("현장" if lang == "ko" else "on site") if e.get("external") else u["inst_cap"]}'
        ivs = ''.join(img(s, '3/2', 'center', cap, cls='bcd'[i % 3], sizes='(min-width:700px) 50vw, 100vw', zoom=cap)
                      for i, s in enumerate(installs))
        credit = nm(e.get('photo_credit') or '', lang)
        note = (f'<p class="note">사진 ⓒ {credit}</p>' if lang == 'ko' else f'<p class="note">Photos ⓒ {credit}</p>') if credit else ''
        ilab = ('현장 기록' if lang == 'ko' else 'On Site') if e.get('external') else 'Installation Views'
        body += f'<section class="block tight wide"><span class="eyebrow">{ilab}</span><div class="installs">{ivs}</div>{note}</section>'
    body += book_section(e, lang)
    for s in e.get('artist_sections') or []:
        a = BYSLUG[s]
        hi = a.get('highlights_en') if lang == 'en' and a.get('highlights_en') else a.get('highlights', [])
        col = a.get('collections_en') if lang == 'en' and a.get('collections_en') else a.get('collections', [])
        pub = (a.get('public_works_en') if lang == 'en' and a.get('public_works_en') else a.get('public_works', []))[:4]
        body += (f'<section class="block tight mid"><span class="eyebrow">{u["artist"]}</span><div class="two"><div>'
                 f'<h3 class="a-nm">{aname(a, lang)}</h3><div class="a-en">{a["name_en"] if lang == "ko" else a["name_ko"]}</div>'
                 f'{cv_block(u["hi"], hi)}'
                 f'<a href="{L(lang, "/artists/" + a["slug"] + "/")}" class="more">{u["artist_page"]}</a></div><div>'
                 f'{cv_block(u["coll"], [("—", c) for c in col])}'
                 f'{cv_block(u["pub"], [("—", c) for c in pub])}</div></div></section>')
    stmt = e.get('statement_html')
    if not stmt and e.get('statement_ko'):
        stmt = ''.join(f'<p>{t}</p>' for t in e['statement_ko'])
        if e.get('statement_author'): stmt += f'<div class="by">글 · {e["statement_author"]}</div>'
    if stmt:
        if lang == 'ko':
            body += f'<section class="block narrow stmt"><span class="eyebrow" style="border-top:none;padding-top:0">서문</span>{stmt}</section>'
        else:
            if e.get('statement_html_en'):
                body += (f'<section class="block narrow stmt"><span class="eyebrow" style="border-top:none;padding-top:0">Statement</span>'
                         f'{e["statement_html_en"]}<p class="note" style="margin-top:22px">Translated from the Korean.</p></section>')
            else:
                body += (f'<section class="block narrow stmt"><span class="eyebrow" style="border-top:none;padding-top:0">Statement</span>'
                         f'<p class="note" style="margin-bottom:18px">The exhibition text is in Korean.</p><div lang="ko">{stmt}</div></section>')
    for c in e.get('critiques') or []:
        if lang == 'ko':
            body += f'<section class="block narrow stmt"><span class="eyebrow" style="border-top:none;padding-top:0">관련 비평</span>{c["html"]}</section>'
        else:
            body += (f'<section class="block narrow stmt"><span class="eyebrow" style="border-top:none;padding-top:0">Critical Text</span>'
                     f'<p class="note" style="margin-bottom:18px">In Korean.</p><div lang="ko">{c["html"]}</div></section>')
    venue = (e.get('venue_en') or 'TVG Gallery') if lang == 'en' else (e.get('venue_html') or e.get('venue_ko') or '테오화랑')
    rows = [(u['dates'], period(e)), (u['venue'], venue)]
    who = []
    for p in e.get('participants') or []:
        who.append(f'<a href="{L(lang, "/artists/" + p + "/")}">{aname(BYSLUG[p], lang)}</a>' if p in BYSLUG else nm(p, lang))
    if who: rows.append((u['people'], ' · '.join(who)))
    for k, v in e.get('info') or []:
        if lang == 'en': k = SITE.get('info_keys_en', {}).get(k, k); v = nm(v, lang)
        rows.append((k, v))
    body += f'<section class="block tight mid"><span class="eyebrow">{u["info"]}</span>{tbl(rows)}</section>'
    def exlink(x, side):
        if not x: return '<span></span>'
        lab = u['prev'] if side == 'prev' else u['next']
        ar = '←' if side == 'prev' else '→'
        cls = 'exl' + (' r' if side == 'next' else '')
        return (f'<a href="{L(lang, "/exhibitions/" + x["slug"] + "/")}" class="{cls}"><span class="l">{ar} {lab}</span>'
                f'<span class="t">{etitle(x, lang)}</span><span class="d">{x["start"][:4]}</span></a>')
    body += ('<section class="block tight wide"><div class="exnav">'
             + exlink(prev, 'prev') + exlink(nxt, 'next') + '</div></section>')
    import re as _re
    desc = _re.sub(r'<[^>]+>', '', (lead or esub(e, lang) or ''))[:120]
    suffix = '테오화랑' if lang == 'ko' else 'TVG Gallery'
    page(L(lang, f'/exhibitions/{e["slug"]}/'), f'{_re.sub(r"<[^>]+>", "", title)} — {suffix}', desc, body, 'exhibitions', lang=lang, pair=True)

def page_artists(lang='ko'):
    body = f'''<section class="block wide">
  <h1 class="pg">{U[lang]['art_pg']}</h1>
  <div class="art-grid">{''.join(art_card(a, lang) for a in ART)}</div>
</section>'''
    if lang == 'ko': page('/artists/', '작가 — 테오화랑', '테오화랑과 함께하는 작가들', body, 'artists', pair=True)
    else: page('/en/artists/', 'Artists — TVG Gallery', 'Artists who have worked with TVG Gallery', body, 'artists', lang='en', pair=True)

def page_artist(a, lang='ko'):
    u = U[lang]
    mine = [e for e in ALLX if a['slug'] in (e.get('artists') or []) or a['slug'] in (e.get('participants') or [])]
    name = aname(a, lang)
    p = a.get('portrait') or {}
    pic = img(p['src'], '4/3', p.get('pos', 'center 22%'), name, lazy=False, sizes='(min-width:700px) 360px, 100vw') if p.get('src') else ''
    leads = a.get('lead_en') if lang == 'en' and a.get('lead_en') else a.get('lead_ko')
    lead = ''.join(f'<p class="lead">{t}</p>' for t in leads or [])
    if not lead:
        lead = f'<p class="prep-note">{u["nopro"]}' + (u['nopro2'] if mine else '') + '</p>'
    if a.get('cv_pdf'):
        lead += f'<div class="cvrow"><a href="{a["cv_pdf"]}" class="more dl" download>{u["cvpdf"]}</a></div>'
    sub = a['name_en'] if lang == 'ko' else a['name_ko']
    body = f'''<section class="block wide" style="padding-top:34px"><div class="art-head{'' if pic else ' nopic'}">
  {pic}
  <div><h1 class="exh" style="margin-bottom:6px">{name}</h1>
    <div class="a-en2">{sub}{(' · b. ' + str(a['born'])) if a.get('born') else ''}</div>
    {lead}</div>
</div></section>'''
    # 전시 전경: 이 작가가 참여한 전시의 설치 사진 (최근 전시부터, 최대 6장)
    views = []
    for e in mine:
        for s in views_of(e):
            views.append((s, e))
    views = views[:8]
    if len(views) >= 4: views = views[:len(views) - len(views) % 4]  # 한 줄 4장 기준으로 줄을 채움
    if views:
        def vcap(e):
            t = etitle(e, lang)
            return f'《{t}》 {e["start"][:4]} 설치 전경' if lang == 'ko' else f'{t}, {e["start"][:4]}, installation view'
        ivs = ''.join(img(s, '3/2', 'center', vcap(e), cls='bcd'[i % 3], sizes='(min-width:700px) 50vw, 100vw', zoom=vcap(e))
                      for i, (s, e) in enumerate(views))
        body += f'<section class="block tight wide"><span class="eyebrow">{u["views"]}</span><div class="installs">{ivs}</div></section>'
    aw = [dict(w) for w in (a.get('works') or [])]
    have = {w.get('image') for w in aw}
    extra = []
    for e in ALLX:
        solo = e.get('type') == 'solo' and (e.get('artists') or []) == [a['slug']]
        for w in e.get('works') or []:
            if w.get('hide') or w.get('image') in have: continue
            if w.get('artist') == a['name_ko'] or (solo and not w.get('artist')):
                extra.append({k: v for k, v in w.items() if k not in ('artist', 'note', 'note_en', '_note')}); have.add(w.get('image'))
    def _yr(w):
        import re as _r
        m = _r.search(r'(\d{4})(?!.*\d{4})', str(w.get('year') or ''))
        return int(m.group(1)) if m else 0
    if a.get('works_order') == 'asc':
        aw = sorted(aw + extra, key=_yr)
    else:
        aw = sorted(aw + extra, key=_yr, reverse=True)
    if aw:
        body += ('<section class="block wide" style="padding-top:0"><span class="eyebrow">Works</span><div class="works"' + (' data-viewer' if len(aw) >= 3 else '') + '>'
                 + ''.join(work_item(w, lang) for w in aw) + '</div></section>')
    for _e in [x for x in EXH if a['slug'] in (x.get('artists') or []) and x.get('book')]:
        body += book_section(_e, lang)
    if mine:
        def ttl(e):
            t = etitle(e, lang)
            return f'《{t}》' if lang == 'ko' else f'<i>{t}</i>'
        rows = ''.join(f'<a class="r" href="{L(lang, "/exhibitions/" + e["slug"] + "/")}"><span>{e["start"][:4]}</span>'
                       f'<span>{ttl(e)}</span><span>{"Project" if e.get("external") else TYPE.get(e["type"], "")}</span></a>' for e in mine)
        body += f'<section class="block tight mid"><span class="eyebrow">{u["together"]}</span>\n  <div class="together">{rows}</div></section>'
    col = a.get('collections_en') if lang == 'en' and a.get('collections_en') else a.get('collections', [])
    pub = a.get('public_works_en') if lang == 'en' and a.get('public_works_en') else a.get('public_works', [])
    if col or pub:
        body += (f'<section class="block tight mid"><span class="eyebrow">{u["collpub"]}</span><div class="two">\n  '
                 + (cv_block(u['coll'], [('—', c) for c in col]) if col else '') + '\n  '
                 + (cv_block(u['pub'], [('—', c) for c in pub]) if pub else '') + '</div></section>')
    if a.get('press'):
        rows = ''
        outl = a.get('press_outlets_en', {}) if lang == 'en' else {}
        for pr in a['press']:
            ti = pr['title']
            if pr.get('url'): ti = f'<a href="{pr["url"]}" target="_blank" rel="noopener">{ti}</a>'
            rows += (f'<div class="pr-row"><div class="top"><span class="dt">{pr["date"]}</span>'
                     f'<span class="ou">{outl.get(pr["outlet"], pr["outlet"])}</span></div><div class="ti"{" lang=\"ko\"" if lang == "en" else ""}>{ti}</div></div>')
        note = '<p class="note" style="margin-top:14px">Articles in Korean.</p>' if lang == 'en' else ''
        body += f'<section class="block tight mid"><span class="eyebrow">Media &amp; Press</span><div class="press">{rows}</div>{note}</section>'
    cv = a.get('cv_en') if lang == 'en' and a.get('cv_en') else a.get('cv')
    if cv:
        blocks = ''.join(cv_block(CV_HEAD_EN.get(t, t) if lang == 'en' else t, rows) for t, rows in cv)
        body += (f'<section class="block tight mid cvsec"><details class="cvfold"><summary><span class="lb">{u["cvall"]}</span></summary>'
                 f'<div class="two cvbody">{blocks}</div></details></section>')
    if a.get('_trail_nl') and lang == 'ko': body += '\n'
    import re as _re
    desc = _re.sub(r'<[^>]+>', '', ((leads or [''])[0] or f"{a['name_ko']} {a['name_en']}"))[:120]
    suffix = '테오화랑' if lang == 'ko' else 'TVG Gallery'
    page(L(lang, f'/artists/{a["slug"]}/'), f'{name} — {suffix}', desc, body, 'artists', lang=lang, pair=True)

def page_about():
    ps = '<hr class="sep">'.join(('<p class="first">' if i == 0 else '<p>') + t + '</p>' for i, t in enumerate(ABOUT['paras']))
    s = ABOUT['sign']
    sign = f'<div class="sign"><div class="dt">{s["date"]}</div><div class="who">{s["who_html"]}</div></div>'
    body = f'''<section class="block wide">
  <h1 class="pg">화랑 소개 &nbsp;ABOUT</h1>
  <div class="about-text">{ps}{sign}</div>
</section>'''
    page('/about/', '화랑 소개 — 테오화랑', ABOUT['paras'][0][:120], body, 'about', pair=True)

def page_about_en():
    E = ABOUT_EN
    ps = '<hr class="sep">'.join(('<p class="first">' if i == 0 else '<p>') + t + '</p>' for i, t in enumerate(E['paras']))
    s = E.get('sign')
    sign = f'<div class="sign"><div class="dt">{s["date"]}</div><div class="who">{s["who"]}</div></div>' if s else ''
    more = ''.join(f'<hr class="sep"><h3>{sec["title"]}</h3>' + ''.join(f'<p>{p}</p>' for p in sec['paras']) for sec in E['sections'])
    if E.get('note'): more += f'<p class="note-ko">{E["note"]}</p>'
    body = f'''<section class="block wide">
  <h1 class="pg">ABOUT</h1>
  <div class="about-text">{ps}{sign}{more}</div>
</section>'''
    style = '''<style>
html[lang=en] .about-text p{font-family:'Libre Baskerville',Georgia,serif;font-size:14px;line-height:1.95}
html[lang=en] .about-text p.first{font-size:15.5px}
html[lang=en] .about-text h3{font-family:'Libre Baskerville',Georgia,serif;font-weight:400;font-size:13px;
  letter-spacing:.14em;text-transform:uppercase;color:var(--navy);margin:0 0 14px}
.about-text .note-ko{font-size:12px;color:var(--faint);margin-top:6px}
</style>
'''
    page('/en/about/', E['title'], E['description'], body, 'about', lang='en', pair=True, extra_style=style)

def page_logo(lang='ko'):
    B = ABOUT.get('brand') if lang == 'ko' else ABOUT_EN.get('brand')
    if not B: return
    body = f'''<section class="block wide">
  <h1 class="pg">{B['title']}</h1>
</section>''' + brand_section(dict(B, title='Logo' if lang == 'en' else '로고'))
    if lang == 'ko': page('/logo/', '로고 — 테오화랑', '테오화랑 로고 내려받기', body, pair=True)
    else: page('/en/logo/', 'Logo — TVG Gallery', 'Download the TVG Gallery logo', body, lang='en', pair=True)

def page_visit(lang='ko'):
    V = VISIT if lang == 'ko' else VISIT['en']
    maps = ''.join(f'<a href="{u}" target="_blank" rel="noopener">{n}</a>' for n, u in V['maps'])
    h = ('오시는 길 &nbsp;VISIT', '오는 길', '관람') if lang == 'ko' else ('VISIT', 'Getting here', 'Visiting')
    body = f'''<section class="block wide">
  <h1 class="pg">{h[0]}</h1>
  <div class="two">
    <div><span class="eyebrow">{h[1]}</span>{tbl(V['route'])}
      <p class="tnote">{V['route_note']}</p></div>
    <div><span class="eyebrow">{h[2]}</span>{tbl(V['viewing'])}
      <p class="tnote">{V['viewing_note']}</p></div>
  </div>
  <div class="maplinks">{maps}</div>
</section>

<section class="block tight wide">
  <a href="/guide/" class="g-cta"><i>&rarr;</i><b>{V['guide_cta']['title']}</b>
    <span>{V['guide_cta']['text']}</span></a>
</section>'''
    if lang == 'ko': page('/visit/', '오시는 길 — 테오화랑', SITE['address_ko'], body, 'visit', pair=True)
    else: page('/en/visit/', 'Visit — TVG Gallery', 'B1, 11 Seongsui-ro 6-gil, Seongdong-gu, Seoul', body, 'visit', lang='en', pair=True)

def page_guide():
    G = GUIDE
    def item(it):
        walk = f'<div class="walk">{it["walk"]}</div>' if it.get('walk') else ''
        tx_ = f'<p class="tx">{it["text"]}</p>' if it.get('text') else ''
        ad = f'<div class="ad"><b>주소</b>{it["addr"]}</div>' if it.get('addr') else ''
        return (f'<div class="g-item"><div class="nm">{it["name"]}</div>{walk}\n'
                f'        <div class="ds">{it.get("desc", "")}</div>\n'
                f'        <div class="g-more">{tx_}{ad}'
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

def page_contact(lang='ko'):
    R = RENTAL if lang == 'ko' else dict(RENTAL, **RENTAL['en'])
    steps = ''.join(f'<div class="s"><div class="n">{i + 1:02d}</div><div class="t"><b>{a}</b>{b}</div></div>'
                    for i, (a, b) in enumerate(R['steps']))
    plan = RENTAL['plan']
    cap = plan['caption'] if lang == 'ko' else R['plan_caption']
    credit = plan['credit'] if lang == 'ko' else R['plan_credit']
    planimg = wim(plan['src'], cap, '(min-width:700px) 46vw, 92vw')
    tel = f'<a href="tel:{SITE["tel_intl"].replace("-", "")}">{SITE["tel"] if lang == "ko" else "+82 10 2012 8445"}</a>'
    mail = f'<a href="mailto:{SITE["email"]}">{SITE["email"]}</a>'
    h = (('대관 문의 &nbsp;CONTACT', '공간 사양', '평면도', '대관 조건', '진행 절차', '문의', '전화', '이메일') if lang == 'ko'
         else ('CONTACT', 'The Space', 'Floor Plan', 'Rental Terms', 'Process', 'Contact', 'Phone', 'Email'))
    body = f'''<section class="block wide">
  <h1 class="pg">{h[0]}</h1>
  <div class="notice" style="margin:0 calc(var(--pad)*-1) 30px"><span>{R['notice']}</span></div>
  <div class="two">
    <div><div class="sub-h">{h[1]}</div>{tbl(R['spec'])}<p class="tnote">{R['spec_note']}</p></div>
    <div><div class="sub-h">{h[2]}</div><div class="planwrap">{planimg}<div class="pcred">{credit}</div></div></div>
  </div>
  <div class="block tight" style="padding-left:0;padding-right:0"><div class="two">
    <div><div class="sub-h">{h[3]}</div>{tbl(R['terms'])}</div>
    <div><div class="sub-h">{h[4]}</div><div class="steps">{steps}</div></div>
  </div></div>
</section>

<section class="block tight mid">
  <span class="eyebrow">{h[5]}</span>
  {tbl([(h[6], tel), (h[7], mail)])}
  <p class="tnote">{R['reply_note']}</p>
</section>'''
    if lang == 'ko': page('/contact/', '대관 문의 — 테오화랑', '테오화랑 대관 안내 및 문의', body, 'contact', pair=True)
    else: page('/en/contact/', 'Contact — TVG Gallery', 'Space rental and inquiries, TVG Gallery', body, 'contact', lang='en', pair=True)

def write_sitemap():
    lm = SITE.get('sitemap_lastmod') or TODAY
    def pri(p):
        q = p[3:] if p.startswith('/en/') else p
        q = q or '/'
        return '1.0' if q == '/' else ('0.8' if q.count('/') == 2 else '0.6')
    body = ''.join(f'  <url><loc>{BASE}{p}</loc><lastmod>{lm}</lastmod><priority>{pri(p)}</priority></url>\n' for p in SITEMAP)
    txt = f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{body}</urlset>\n'
    fp = os.path.join(OUT, 'sitemap.xml')
    old = open(fp, encoding='utf-8').read() if os.path.exists(fp) else None
    if old != txt:
        WRITTEN.append('/sitemap.xml')
        if not CHECK: open(fp, 'w', encoding='utf-8').write(txt)

if __name__ == '__main__':
    for lang in ('ko', 'en'):
        page_home(lang); page_exhibitions(lang); page_artists(lang)
        page_about() if lang == 'ko' else page_about_en()
        page_visit(lang); page_contact(lang); page_logo(lang)
        if lang == 'ko': page_guide()
        for i, e in enumerate(EXH):
            page_exhibition(e, EXH[i + 1] if i + 1 < len(EXH) else None, EXH[i - 1] if i > 0 else None, lang)
        for i, e in enumerate(PROJ):
            page_exhibition(e, PROJ[i + 1] if i + 1 < len(PROJ) else None, PROJ[i - 1] if i > 0 else None, lang)
        for a in ART: page_artist(a, lang)
    write_sitemap()
    if _dirty and not CHECK:
        json.dump(MANIFEST, open(MANIFEST_P, 'w', encoding='utf-8'), ensure_ascii=False, indent=1, sort_keys=True)
    print(('확인만 — ' if CHECK else '') + f'페이지 {len(SITEMAP)}개 · 바뀐 파일 {len(WRITTEN)}개')
    for p in WRITTEN: print('  ', p)
