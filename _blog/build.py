#!/usr/bin/env python3
"""두빗살롱 범계점 홈페이지 블로그 빌더.

사용법 (홈페이지 폴더 루트에서):  python3 _blog/build.py
- _blog/posts/*.json 을 읽어 /blog/ 목록과 /blog/{slug}/ 글 페이지를 다시 만든다.
- 한국어 페이지 메뉴(상단·모바일·푸터)에 「블로그」 링크가 없으면 넣는다.
- sitemap.xml · rss.xml · llms.txt 의 블로그 항목을 다시 만든다.
- 글 형식은 _blog/작성규칙.md 참고. 문제가 있으면 ❌ 를 출력하고 아무 파일도 바꾸지 않는다.
"""
import json, os, re, sys, glob, html
from datetime import datetime, timezone, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOMAIN = 'https://dobit-beomgye.kr'
SHOP = '두빗살롱 범계점'
BOOK = 'https://m.place.naver.com/hairshop/1834214462/booking'
KST = timezone(timedelta(hours=9))
CATS = {'recommend': '미용실 추천', 'intro': '시술 소개', 'style': '스타일 모음', 'tip': '관리 팁', 'news': '매장 소식'}
DESIGNERS = [('dahae', '다해 수석실장'), ('joowon', '주원 수석팀장'), ('chaewon', '채원 수석팀장'), ('sori', '소리 원장')]
DNAME = dict(DESIGNERS)
BANNED = ['치료', '재생', '100%', '최고', '1위', '보장', '무조건', '완치', '탈모 개선', '부작용 없']
KO_PAGES = ['index.html'] + [p + '/index.html' for p in 'cut perm color clinic designers gallery faq location recruit'.split()]

PENDING = {}
def R(p): return PENDING[p] if p in PENDING else open(os.path.join(ROOT, p), encoding='utf-8', newline='').read()
def W(p, t):
    full = os.path.join(ROOT, p); os.makedirs(os.path.dirname(full) or '.', exist_ok=True)
    open(full, 'w', encoding='utf-8', newline='').write(t)
def E(s): return html.escape(s, quote=True)
def J(o): return json.dumps(o, ensure_ascii=False, indent=2)
def ld(o): return '<script type="application/ld+json">\n' + J(o) + '\n</script>'

# ── 사진 목록: 갤러리 페이지에 실린 디자이너 시술 사진 ──
def photo_catalog():
    g = R('gallery/index.html'); cat = {}
    for m in re.finditer(r'<figure><a href="#lb-[^"]+"[^>]*><img[^>]*src="\.\./images/([^"]+)" alt="([^"]*)" width="(\d+)" height="(\d+)"[^>]*></a><figcaption><b>([^<]*)</b>([^<]*)<a class="by" href="\.\./designers/#(\w+)">([^<]*)</a></figcaption></figure>', g):
        src, alt, w, h, name, desc, who, wname = m.groups()
        cat.setdefault(src, dict(src=src, alt=html.unescape(alt), w=int(w), h=int(h), name=html.unescape(name), desc=html.unescape(desc), who=who))
    return cat

# ── 공통 머리·꼬리: 갤러리 페이지에서 가져와 경로만 바꾼다 ──
def shell(depth):
    g = R('gallery/index.html')
    pre = '../' * depth
    def fix(s): return s.replace('href="../', 'href="' + pre).replace('src="../', 'src="' + pre)
    header = re.search(r'<header class="header">.*?</header>', g, re.S).group(0)
    header = header.replace(' class="active" aria-current="page"', '')
    header = re.sub(r'<div class="lang-switch"[^\n]*</div>', '<div class="lang-switch" aria-label="Language"><a href="../blog/" class="on" lang="ko">KO</a><a href="../en/" lang="en">EN</a><a href="../ja/" lang="ja">JA</a><a href="../zh/" lang="zh-CN">中文</a></div>', header)
    header = re.sub(r'<div class="lang-row">[^\n]*</div>', '<div class="lang-row"><a href="../blog/" class="on" lang="ko">KO</a><a href="../en/" lang="en">EN</a><a href="../ja/" lang="ja">JA</a><a href="../zh/" lang="zh-CN">中文</a></div>', header)
    header = header.replace('<a href="../blog/">블로그</a>', '<a href="../blog/" class="active" aria-current="page">블로그</a>')
    footer = re.search(r'<footer>.*?</footer>', g, re.S).group(0)
    bar = re.search(r'<nav class="fixed-bar".*?</nav>', g, re.S).group(0)
    ver = re.search(r'style\.css\?v=(\w+)', g).group(1)
    return fix(header), fix(footer), fix(bar), ver, pre

def head(title, desc, path, image, ver, pre, lds, ogtype='website'):
    url = DOMAIN + path
    return f'''<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{E(title)}</title>
<meta name="description" content="{E(desc)}">
<meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1">
<link rel="canonical" href="{url}">
<link rel="alternate" hreflang="ko" href="{url}">
<link rel="alternate" hreflang="x-default" href="{url}">
<meta property="og:type" content="{ogtype}">
<meta property="og:title" content="{E(title)}">
<meta property="og:description" content="{E(desc)}">
<meta property="og:image" content="{DOMAIN}/images/{image}">
<meta property="og:url" content="{url}">
<meta property="og:locale" content="ko_KR">
<meta property="og:site_name" content="{SHOP}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{E(title)}">
<meta name="twitter:description" content="{E(desc)}">
<meta name="twitter:image" content="{DOMAIN}/images/{image}">
<link rel="alternate" type="application/rss+xml" title="{SHOP} 블로그" href="{pre}rss.xml">

{chr(10).join(lds)}

<link rel="icon" href="{pre}favicon.ico?v={ver}" sizes="any">
<link rel="icon" type="image/png" sizes="32x32" href="{pre}images/favicon-32.png?v={ver}">
<link rel="apple-touch-icon" href="{pre}images/apple-touch-icon.png?v={ver}">
<link rel="stylesheet" href="{pre}css/style.css?v={ver}">
</head>
<body>

'''

def tail(footer, bar, ver, pre):
    return f'\n{footer}\n\n{bar}\n\n<script src="{pre}js/common.js?v={ver}"></script>\n</body>\n</html>\n'

def webpage(path, name, img=('store-main.jpg', 1600, 1600)):
    return {"@context": "https://schema.org", "@type": "WebPage", "@id": DOMAIN + path + "#webpage", "url": DOMAIN + path, "name": name, "inLanguage": "ko",
            "primaryImageOfPage": {"@type": "ImageObject", "url": f"{DOMAIN}/images/{img[0]}", "contentUrl": f"{DOMAIN}/images/{img[0]}", "width": img[1], "height": img[2]}}

def crumbs(items):
    return {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": n, "item": DOMAIN + u} for i, (n, u) in enumerate(items)]}

ORG = {"@type": "Organization", "name": SHOP, "url": DOMAIN + "/", "logo": {"@type": "ImageObject", "url": DOMAIN + "/images/dobit_logo.png"}}

# ── 글 읽기·검사 ──
def load_posts(cat):
    posts, errs = [], []
    for f in sorted(glob.glob(os.path.join(ROOT, '_blog', 'posts', '*.json'))):
        name = os.path.basename(f)
        try: p = json.load(open(f, encoding='utf-8'))
        except Exception as e: errs.append(f'{name}: JSON 형식 오류 {e}'); continue
        for k in ['slug', 'date', 'category', 'title', 'description', 'photos', 'body']:
            if not p.get(k): errs.append(f'{name}: {k} 없음')
        if errs and errs[-1].startswith(name): continue
        if not re.fullmatch(r'[a-z0-9]+(-[a-z0-9]+)*', p['slug']): errs.append(f'{name}: slug 는 영문 소문자·숫자·하이픈만')
        if p['category'] not in CATS: errs.append(f'{name}: category 는 {list(CATS)} 중 하나')
        try: datetime.strptime(p['date'], '%Y-%m-%d')
        except ValueError: errs.append(f'{name}: date 형식 YYYY-MM-DD')
        if not 70 <= len(p['description']) <= 130: errs.append(f'{name}: description {len(p["description"])}자 (80~120자로)')
        for s in p['photos']:
            if s not in cat: errs.append(f'{name}: 갤러리에 없는 사진 {s}')
        text = json.dumps(p, ensure_ascii=False)
        for b in BANNED:
            if b in text: errs.append(f'{name}: 금지 표현 「{b}」')
        if re.search(r'<\s*(script|iframe|style)', text, re.I): errs.append(f'{name}: 허용되지 않은 태그')
        for blk in p['body']:
            if 'photo' in blk and blk['photo'] not in cat: errs.append(f'{name}: 본문 사진 {blk["photo"]} 이 갤러리에 없음')
        posts.append(p)
    slugs = [p['slug'] for p in posts]
    for s in set(slugs):
        if slugs.count(s) > 1: errs.append(f'slug 중복: {s}')
    posts.sort(key=lambda p: (p['date'], p['slug']), reverse=True)
    return posts, errs

def who_of(p, cat):
    seen = []
    for s in p['photos'] + [b['photo'] for b in p['body'] if 'photo' in b]:
        w = cat[s]['who']
        if w not in seen: seen.append(w)
    return seen

def date_ko(d): y, m, dd = d.split('-'); return f'{int(y)}. {int(m)}. {int(dd)}'

# ── 글 페이지 ──
def fig(ph, pre, eager=False):
    load = 'loading="eager" fetchpriority="high"' if eager else 'loading="lazy" decoding="async"'
    return (f'<figure class="post-photo"><img src="{pre}images/{ph["src"]}" alt="{E(ph["alt"])}" width="{ph["w"]}" height="{ph["h"]}" {load}>'
            f'<figcaption>{E(ph["name"])} · <a href="{pre}designers/#{ph["who"]}">{E(DNAME[ph["who"]])}</a></figcaption></figure>')

def inline(s, pre): return s.replace('{root}', pre)

def render_post(p, posts, cat, sh):
    header, footer, bar, ver, _ = sh; pre = '../../'
    path = f'/blog/{p["slug"]}/'
    cover = cat[p['photos'][0]]; whos = who_of(p, cat)
    title = p.get('seo_title') or f'{p["title"]} | {SHOP}'
    body = []
    for b in p['body']:
        if 'h2' in b: body.append(f'<h2>{E(b["h2"])}</h2>')
        elif 'p' in b: body.append(f'<p>{inline(b["p"], pre)}</p>')
        elif 'ul' in b: body.append('<ul>' + ''.join(f'<li>{inline(x, pre)}</li>' for x in b['ul']) + '</ul>')
        elif 'tip' in b: body.append(f'<div class="post-tip">{inline(b["tip"], pre)}</div>')
        elif 'photo' in b and b['photo'] != p['photos'][0]: body.append(fig(cat[b['photo']], pre))
    faq = p.get('faq') or []
    faq_html = ''
    if faq:
        faq_html = '<h2>자주 묻는 질문</h2>\n<div class="faq-list post-faq">\n' + '\n'.join(
            f'  <details>\n    <summary>{E(q["q"])}</summary>\n    <div class="faq-a">{E(q["a"])}</div>\n  </details>' for q in faq) + '\n</div>'
    rel = [x for x in posts if x['slug'] != p['slug']][:3]
    rel_html = ''
    if rel:
        rel_html = '<section class="post-related"><div class="wrap"><div class="sec-head"><div class="eyebrow">More</div><h2>다른 글 보기</h2></div><div class="blog-grid">' + \
            ''.join(card(x, cat, pre, False) for x in rel) + '</div></div></section>'
    imgs = [f"{DOMAIN}/images/{s}" for s in p['photos']]
    posting = {"@context": "https://schema.org", "@type": "BlogPosting", "headline": p['title'], "description": p['description'],
               "image": imgs, "datePublished": p['date'] + "T09:00:00+09:00", "dateModified": (p.get('updated') or p['date']) + "T09:00:00+09:00",
               "author": ORG, "publisher": ORG, "mainEntityOfPage": {"@id": DOMAIN + path + "#webpage"}, "inLanguage": "ko",
               "articleSection": CATS[p['category']], "keywords": p.get('keywords', []), "url": DOMAIN + path,
               "about": {"@type": "HairSalon", "name": SHOP, "url": DOMAIN + "/"}}
    lds = [ld(posting), ld(webpage(path, title)), ld(crumbs([('홈', '/'), ('블로그', '/blog/'), (p['title'], path)]))]
    if faq: lds.append(ld({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q['q'], "acceptedAnswer": {"@type": "Answer", "text": q['a']}} for q in faq]}))
    byline = ' · '.join(E(DNAME[w]) for w in whos)
    out = head(title, p['description'], path, cover['src'], ver, pre, lds, 'article') + header + f'''

<main>
<div class="page-head post-head">
  <div class="eyebrow">{E(CATS[p["category"]])}</div>
  <h1>{E(p["title"])}</h1>
  <p class="post-meta"><time datetime="{p["date"]}">{date_ko(p["date"])}</time> · 사진 {byline}</p>
  <nav class="breadcrumb" aria-label="현재 위치"><a href="{pre}">홈</a><span class="sep">/</span><a href="{pre}blog/">블로그</a><span class="sep">/</span><span>{E(CATS[p["category"]])}</span></nav>
</div>

<article class="post">
  <div class="wrap post-wrap">
    {fig(cover, pre, True)}
    <div class="post-body">
{chr(10).join("      " + x for x in body)}
    </div>
    {faq_html}
    <p class="post-note">이 글의 사진은 {SHOP} 디자이너의 실제 시술 사진입니다. 시술 가격·소요 시간은 모발 상태와 기장에 따라 달라질 수 있어 상담 후 안내드립니다.</p>
  </div>
</article>

<div class="service-cta">
  <p>궁금한 스타일이 있다면 사진을 캡처해 상담 때 보여 주세요.</p>
  <a class="btn btn-wood" href="{BOOK}" target="_blank" rel="noopener">네이버 예약하기</a>
</div>
{rel_html}
</main>
''' + tail(footer, bar, ver, pre)
    return out

def card(p, cat, pre, filt=True):
    c = cat[p['photos'][0]]; whos = None
    attrs = ''
    if filt:
        attrs = f' data-cat="{p["category"]}" data-who="{" ".join(who_of(p, cat))}"'
    whos = ' · '.join(E(DNAME[w]) for w in who_of(p, cat))
    return (f'<article class="post-card"{attrs}><a href="{pre}blog/{p["slug"]}/">'
            f'<img src="{pre}images/{c["src"]}" alt="{E(c["alt"])}" width="{c["w"]}" height="{c["h"]}" loading="lazy" decoding="async">'
            f'<div class="post-card-body"><p class="post-card-meta">{E(CATS[p["category"]])} · <time datetime="{p["date"]}">{date_ko(p["date"])}</time> · {whos}</p>'
            f'<h3>{E(p["title"])}</h3><p>{E(p["description"])}</p></div></a></article>')

def render_list(posts, cat, sh):
    header, footer, bar, ver, _ = sh; pre = '../'
    path = '/blog/'; title = f'범계역 미용실 블로그 · 스타일·관리 팁 | {SHOP}'
    desc = '범계역 인근 두빗살롱 범계점 블로그. 디자이너 실제 시술 사진으로 보는 펌·커트·염색 스타일, 얼굴형별 추천과 관리 팁, 매장 소식. 예약은 네이버 예약·전화로.'
    used_cats = [k for k in CATS if any(p['category'] == k for p in posts)]
    used_who = [d for d, _ in DESIGNERS if any(d in who_of(p, cat) for p in posts)]
    chips = ['<input type="radio" name="bcat" id="bc-all" checked><label for="bc-all">전체</label>'] + \
            [f'<input type="radio" name="bcat" id="bc-{k}"><label for="bc-{k}">{CATS[k]}</label>' for k in used_cats]
    who = ['<input type="radio" name="bwho" id="bw-all" checked><label for="bw-all" class="who-all">모든 디자이너</label>'] + \
          [f'<input type="radio" name="bwho" id="bw-{d}"><label for="bw-{d}"><img src="{pre}images/designer-{d}.jpg" alt="{SHOP} {DNAME[d]}" width="36" height="36" loading="lazy">{DNAME[d]}</label>' for d in used_who]
    lds = [ld({"@context": "https://schema.org", "@type": "Blog", "name": f"{SHOP} 블로그", "url": DOMAIN + path, "inLanguage": "ko", "publisher": ORG,
               "blogPost": [{"@type": "BlogPosting", "headline": p['title'], "url": f"{DOMAIN}/blog/{p['slug']}/", "datePublished": p['date'] + "T09:00:00+09:00",
                             "image": f"{DOMAIN}/images/{p['photos'][0]}"} for p in posts]}),
           ld(webpage(path, title)), ld(crumbs([('홈', '/'), ('블로그', path)]))]
    grid = '\n'.join('      ' + card(p, cat, pre) for p in posts) if posts else '      <p class="blog-empty">곧 첫 글이 올라옵니다.</p>'
    return head(title, desc, path, 'hero-poster.jpg', ver, pre, lds) + header + f'''

<main>
<div class="page-head">
  <div class="eyebrow">Blog</div>
  <h1>블로그</h1>
  <p>두빗살롱 범계점 디자이너들의 실제 시술 사진으로 스타일 고르는 법과 관리 팁을 전합니다.</p>
  <nav class="breadcrumb" aria-label="현재 위치"><a href="{pre}">홈</a><span class="sep">/</span><span>블로그</span></nav>
</div>

<section class="blog">
  <div class="wrap">
    <div class="blog-filter" role="group" aria-label="분류">
      {"".join(chips)}
    </div>
    <div class="blog-filter blog-who" role="group" aria-label="디자이너">
      {"".join(who)}
    </div>
    <div class="blog-grid">
{grid}
    </div>
  </div>
</section>

<div class="service-cta">
  <p>마음에 드는 스타일을 캡처해 상담 때 보여 주세요.</p>
  <a class="btn btn-wood" href="{BOOK}" target="_blank" rel="noopener">네이버 예약하기</a>
</div>
</main>
''' + tail(footer, bar, ver, pre)

# ── 한국어 메뉴에 블로그 링크 ──
def add_menu(t):
    if '>블로그</a>' in t: return t
    def after_gallery(m): return m.group(0) + m.group(0).replace('gallery/', 'blog/').replace('갤러리', '블로그').replace(' class="active" aria-current="page"', '')
    t = re.sub(r'(?m)^      <a href="[^"]*gallery/"[^>]*>갤러리</a>\n', after_gallery, t, count=1)      # 상단
    t = re.sub(r'(?m)^    <a href="[^"]*gallery/"[^>]*>갤러리</a>\n', after_gallery, t, count=1)        # 모바일
    t = re.sub(r'(<a href="([^"]*)gallery/">갤러리</a>)(<a href="[^"]*faq/">FAQ</a>)', lambda m: m.group(1) + f'<a href="{m.group(2)}blog/">블로그</a>' + m.group(3), t, count=1)  # 푸터
    return t

def main():
    cat = photo_catalog()
    if not cat: print('❌ 갤러리에서 사진을 찾지 못함'); sys.exit(1)
    posts, errs = load_posts(cat)
    if errs: print('\n'.join('❌ ' + e for e in errs)); sys.exit(1)
    writes = PENDING
    for p in KO_PAGES:
        t = R(p); n = add_menu(t)
        if n != t: writes[p] = n
    sh1, sh2 = shell(1), shell(2)
    writes['blog/index.html'] = render_list(posts, cat, sh1)
    for p in posts: writes[f'blog/{p["slug"]}/index.html'] = render_post(p, posts, cat, sh2)
    # sitemap
    sm = R('sitemap.xml')
    sm = re.sub(r'  <url>\n    <loc>https://dobit-beomgye\.kr/blog/.*?</url>\n', '', sm, flags=re.S)
    last = posts[0]['date'] if posts else datetime.now(KST).strftime('%Y-%m-%d')
    def u(loc, lm, pr): return (f'  <url>\n    <loc>{loc}</loc>\n    <lastmod>{lm}</lastmod>\n    <priority>{pr}</priority>\n'
        f'    <xhtml:link rel="alternate" hreflang="ko"        href="{loc}"/>\n    <xhtml:link rel="alternate" hreflang="x-default" href="{loc}"/>\n  </url>\n')
    block = u(f'{DOMAIN}/blog/', last, '0.6') + ''.join(u(f'{DOMAIN}/blog/{p["slug"]}/', p.get('updated') or p['date'], '0.5') for p in posts)
    writes['sitemap.xml'] = sm.replace('</urlset>', block + '</urlset>')
    # rss (최근 20개)
    rss = R('rss.xml')
    rss = re.sub(r'    <item>\n      <title>[^\n]*\n      <link>https://dobit-beomgye\.kr/blog/.*?</item>\n', '', rss, flags=re.S)
    def rfc(d): return datetime.strptime(d, '%Y-%m-%d').replace(hour=9, tzinfo=KST).strftime('%a, %d %b %Y %H:%M:%S +0900')
    items = ''.join(f'    <item>\n      <title>{E(p["title"])}</title>\n      <link>{DOMAIN}/blog/{p["slug"]}/</link>\n      <guid>{DOMAIN}/blog/{p["slug"]}/</guid>\n'
                    f'      <description>{E(p["description"])}</description>\n      <pubDate>{rfc(p["date"])}</pubDate>\n    </item>\n' for p in posts[:20])
    rss = re.sub(r'(    <atom:link[^\n]*\n)', lambda m: m.group(1) + items, rss, count=1)
    if posts: rss = re.sub(r'<lastBuildDate>[^<]*</lastBuildDate>', f'<lastBuildDate>{rfc(posts[0]["date"])}</lastBuildDate>', rss)
    writes['rss.xml'] = rss
    # llms.txt
    lt = R('llms.txt')
    topics = '·'.join(dict.fromkeys(p['title'].split('|')[0].strip() for p in posts[:5]))
    line = f'- [블로그](https://dobit-beomgye.kr/blog/): 디자이너 실제 시술 사진으로 보는 스타일 추천·시술 소개·관리 팁 글 {len(posts)}개' + (f' (최근: {topics})' if topics else '')
    if re.search(r'(?m)^- \[블로그\]', lt): lt = re.sub(r'(?m)^- \[블로그\].*$', lambda m: line, lt)
    else: lt = re.sub(r'(?m)(^- \[갤러리\].*$)', lambda m: m.group(1) + '\n' + line, lt, count=1)
    writes['llms.txt'] = lt
    # 사라진 글 폴더 정리 대상 안내 (지우지는 않음)
    for d in glob.glob(os.path.join(ROOT, 'blog', '*', 'index.html')):
        s = os.path.basename(os.path.dirname(d))
        if s not in {p['slug'] for p in posts}: print(f'⚠ posts 에 없는 글 폴더: blog/{s}/ (직접 확인)')
    for p, t in writes.items(): W(p, t)
    print(f'✔ 블로그 글 {len(posts)}개 · 갱신 파일 {len(writes)}개')
    for p in sorted(writes): print('  -', p)

if __name__ == '__main__':
    main()
