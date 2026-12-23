#!/usr/bin/env python3
"""위키를 엮는다.

wiki/ 의 글(HTML)이 원본이다. 이 스크립트는 글을 읽어서
  - 글끼리의 링크로 그래프를 만들고 (글 본문 안의 <a href="다른-글.html">)
  - 글마다 머리·꼬리(wiki.html 의 것을 그대로), 차례, "이어진 글"을 채우고
  - wiki.html 의 그래프와 글 목록, index.html 의 위키 버튼과 위키 구획을 채운다.
글이 하나도 없으면 위키 탭에는 "아직 올린 글이 없습니다"만 두고, 홈의 버튼과 구획은 비운다.
채우는 자리는 <!-- 이름 --> … <!-- /이름 --> 로 표시돼 있고, 그 밖의 글자는 건드리지 않는다.

글을 더하거나 고친 뒤:  python3 tools/build-wiki.py
"""
import html, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WIKI = os.path.join(ROOT, 'wiki')
SITE = 'https://rapidseo.me/'


def read(path):
    with open(path, encoding='utf-8') as f:
        return f.read()


def write(path, text):
    with open(path, 'w', encoding='utf-8') as f:
        f.write(text)


def region(text, name, new, where=''):
    """<!-- name --> 과 <!-- /name --> 사이를 new 로 바꾼다."""
    pat = re.compile(r'(<!-- %s -->)(.*?)(<!-- /%s -->)' % (re.escape(name), re.escape(name)), re.S)
    if not pat.search(text):
        sys.exit(f'{where}: "<!-- {name} -->" 자리가 없습니다.')
    return pat.sub(lambda m: m.group(1) + '\n' + new.strip('\n') + '\n' + m.group(3), text, count=1)


def get_region(text, name, where=''):
    m = re.search(r'<!-- %s -->(.*?)<!-- /%s -->' % (re.escape(name), re.escape(name)), text, re.S)
    if not m:
        sys.exit(f'{where}: "<!-- {name} -->" 자리가 없습니다.')
    return m.group(1).strip('\n')


def lift(chrome):
    """루트 기준으로 적힌 주소를 wiki/ 안의 글 기준으로 바꾼다."""
    def fix(m):
        attr, v = m.group(1), m.group(2)
        if v.startswith(('http:', 'https:', '#', 'data:', 'mailto:', '/')):
            return m.group(0)
        return f'{attr}="{"../" if v == "./" else "../" + v}"'
    return re.sub(r'\b(href|src)="([^"]*)"', fix, chrome)


def plain(s):
    return html.unescape(re.sub(r'<[^>]+>', '', s)).strip()


def meta(text, name, where):
    m = re.search(r'<meta name="%s" content="([^"]*)"' % re.escape(name), text)
    if not m:
        sys.exit(f'{where}: <meta name="{name}"> 가 없습니다.')
    return html.unescape(m.group(1))


def esc(s):
    return html.escape(s, quote=True)


def data_script(obj):
    return '<script type="application/json">' + json.dumps(obj, ensure_ascii=False).replace('</', '<\\/') + '</script>'


# ---------------------------------------------------------------- 글 읽기
os.makedirs(WIKI, exist_ok=True)
files = sorted(f for f in os.listdir(WIKI) if f.endswith('.html') and not f.startswith('_'))
pages = {}
for f in files:
    slug, path = f[:-5], os.path.join(WIKI, f)
    text = read(path)
    h1 = re.search(r'<h1[^>]*>(.*?)</h1>', text, re.S)
    if not h1:
        sys.exit(f'{f}: <h1> 이 없습니다.')
    pages[slug] = dict(slug=slug, path=path, text=text, title=plain(h1.group(1)),
                       group=meta(text, 'wiki:group', f), updated=meta(text, 'wiki:updated', f),
                       summary=meta(text, 'description', f))

# 본문의 링크와 작은 제목
for p in pages.values():
    body = p['text'].split('<main id="main">', 1)[-1].split('<!-- wiki:related -->', 1)[0]
    body = re.sub(r'<!-- wiki:toc -->.*?<!-- /wiki:toc -->', '', body, flags=re.S)
    out = []
    for m in re.finditer(r'href="([a-z0-9-]+)\.html(?:#[^"]*)?"', body):
        t = m.group(1)
        if t == p['slug'] or t in out:
            continue
        if t not in pages:
            sys.exit(f'{p["slug"]}.html: 없는 글 "{t}.html" 을 가리킵니다.')
        out.append(t)
    p['out'] = out
    # 본문의 h2 에 id 를 붙인다 (없을 때만)
    n = [0]

    def add_id(m):
        n[0] += 1
        return m.group(0) if 'id=' in m.group(1) else f'<h2{m.group(1)} id="s{n[0]}">'
    head, sep, rest = p['text'].partition('<div class="doc prose">')
    if not sep:
        sys.exit(f'{p["slug"]}.html: <div class="doc prose"> 가 없습니다.')
    doc, sep2, tail = rest.partition('<aside class="toc"')
    doc = re.sub(r'<h2([^>]*)>', add_id, doc)
    p['text'] = head + sep + doc + sep2 + tail
    p['h2'] = [(i, plain(t)) for i, t in re.findall(r'<h2[^>]*id="([^"]+)"[^>]*>(.*?)</h2>', doc, re.S)]
for p in pages.values():
    p['in'] = [q['slug'] for q in pages.values() if p['slug'] in q['out']]

order = sorted(pages.values(), key=lambda p: (p['updated'], p['title']), reverse=True)
groups = []
for p in sorted(pages.values(), key=lambda p: p['title']):
    if p['group'] not in groups:
        groups.append(p['group'])
links = [[p['slug'], t] for p in pages.values() for t in p['out']]


def node(p, base=''):
    return dict(id=p['slug'], title=p['title'], group=p['group'], url=base + p['slug'] + '.html')


def card(p, base='', note='', i=0):
    note = f'<span class="cnt">{note}</span>' if note else ''
    return (f'<a class="part" href="{base}{p["slug"]}.html" data-rv style="--d: {i * 0.04:.2f}s"><b>{esc(p["title"])}</b>'
            f'<span>{esc(p["summary"])}</span>{note}<i class="arr" aria-hidden="true">→</i></a>')


# ---------------------------------------------------------------- 머리·꼬리의 원본: wiki.html
tab_path = os.path.join(ROOT, 'wiki.html')
tab = read(tab_path)
head = lift(get_region(tab, 'site:head', 'wiki.html'))
header = lift(get_region(tab, 'site:header', 'wiki.html'))
footer = lift(get_region(tab, 'site:footer', 'wiki.html'))

# ---------------------------------------------------------------- 글마다 채우기
for p in pages.values():
    s, text = p['slug'], p['text']
    url = f'{SITE}wiki/{s}.html'
    text = region(text, 'site:head', f'''<link rel="canonical" href="{url}">
<meta property="og:type" content="article">
<meta property="og:site_name" content="김인서 · Software Engineer">
<meta property="og:title" content="{esc(p["title"])} · 공부 위키">
<meta property="og:description" content="{esc(p["summary"])}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{SITE}images/inseo_image.png">
{head}
<script src="../assets/wiki.js" defer></script>''', s)
    text = region(text, 'site:header', header, s)
    text = region(text, 'site:footer', footer, s)
    toc = '<p>이 글에서</p>\n<ol>\n' + '\n'.join(f'  <li><a href="#{i}">{esc(t)}</a></li>' for i, t in p['h2']) + '\n</ol>'
    text = region(text, 'wiki:toc', toc, s)
    near = [q for q in p['out']] + [q for q in p['in'] if q not in p['out']]
    cards = []
    for i, q in enumerate(near):
        how = '서로 이어짐' if q in p['out'] and q in p['in'] else ('이 글에서 이어짐' if q in p['out'] else '이 글로 이어짐')
        cards.append('        ' + card(pages[q], note=how, i=i))
    local = set([s] + near)
    graph = dict(focus=s, nodes=[node(pages[q]) for q in sorted(local)], links=[l for l in links if l[0] in local and l[1] in local])
    related = f'''<section class="band band--tint">
  <div class="in">
    <header class="sh" data-rv>
      <p class="eb">Linked</p>
      <h2>이어진 글</h2>
    </header>
    <div class="rel-g">
      <div class="graph-box" data-graph>{data_script(graph)}</div>
      <div class="parts parts--1">
{chr(10).join(cards) if cards else '        <p class="note">아직 이어진 글이 없습니다.</p>'}
      </div>
    </div>
  </div>
</section>'''
    text = region(text, 'wiki:related', related, s)
    write(p['path'], text)

# ---------------------------------------------------------------- 위키 탭
if pages:
    graph = dict(nodes=[node(p, 'wiki/') for p in sorted(pages.values(), key=lambda p: p['slug'])], links=links)
    stat = f'    <p class="stat">글 <b>{len(pages)}</b>개 · 주제 <b>{len(groups)}</b>개 · 이어진 선 <b>{len(links)}</b>개</p>'
    blocks = []
    for g in groups:
        ps = [p for p in order if p['group'] == g]
        blocks.append(f'    <h3 class="grp" data-rv>{esc(g)}<small>{len(ps)}</small></h3>\n    <div class="parts parts--3">\n'
                      + '\n'.join('      ' + card(p, 'wiki/', i=i) for i, p in enumerate(ps)) + '\n    </div>')
    body = f'''<section class="band">
  <div class="in">
    <header class="sh sh--row" data-rv>
      <div>
        <p class="eb">Graph</p>
        <h2>그래프</h2>
      </div>
      <p class="note">점을 누르면 그 글로 갑니다. 글은 서로 이어져 있습니다.</p>
    </header>
    <div class="graph-box graph-box--big" data-graph>{data_script(graph)}</div>
  </div>
</section>

<section class="band band--tint">
  <div class="in">
    <header class="sh" data-rv>
      <p class="eb">Notes</p>
      <h2>글 목록</h2>
    </header>
{chr(10).join(blocks)}
  </div>
</section>'''
else:
    stat = ''
    body = '''<section class="band">
  <div class="in">
    <div class="empty" data-rv>
      <b>아직 올린 글이 없습니다.</b>
      <p>글이 올라오면 서로 이어진 그래프와 목록이 여기에 생깁니다.</p>
    </div>
  </div>
</section>'''
tab = region(tab, 'wiki:stat', stat, 'wiki.html')
tab = region(tab, 'wiki:body', body, 'wiki.html')
write(tab_path, tab)

# ---------------------------------------------------------------- 홈의 위키 버튼과 위키 구획
home_path = os.path.join(ROOT, 'index.html')
home = read(home_path)
cta, band = '', ''
if pages:
    cta = '          <a class="btn btn--line" href="wiki.html">공부 위키</a>'
    latest = '\n'.join('      ' + card(p, 'wiki/', note=esc(p['group']), i=i).replace(f'<span>{esc(p["summary"])}</span>', '') for i, p in enumerate(order[:6]))
    band = f'''<section class="band" id="wiki">
  <div class="in split">
    <header class="sh" data-rv>
      <p class="eb">Wiki</p>
      <h2>공부 위키</h2>
      <p class="lead">만들면서 공부한 것들을 공개합니다.</p>
      <div class="links"><a class="btn btn--line" href="wiki.html">위키 보기 <i>→</i></a></div>
    </header>
    <div class="parts parts--2">
{latest}
    </div>
  </div>
</section>'''
home = region(home, 'wiki:cta', cta, 'index.html')
home = region(home, 'wiki:home', band, 'index.html')
write(home_path, home)

print(f'글 {len(pages)}개, 주제 {len(groups)}개, 선 {len(links)}개를 엮었습니다.')
