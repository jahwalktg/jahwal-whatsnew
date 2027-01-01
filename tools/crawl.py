# -*- coding: utf-8 -*-
"""「2027년부터 이렇게 달라집니다」 전용 누리집(whatsnew.mofe.go.kr → econedu.go.kr)에서
정책 항목 전부를 읽어 source/raw.json 으로 모은다.

  py -X utf8 tools/crawl.py            # 받아 둔 것은 다시 안 받음(source/cache)
  py -X utf8 tools/crawl.py --fresh    # 전부 새로 받음

책자 저작권: 공공누리 제3유형(출처표시 + 변경금지) — 원문 글자는 고치지 않고 그대로 둔다.
"""
import html, json, os, re, sys, time, urllib.request

BASE = 'https://www.econedu.go.kr'
YEAR, HALF = '2027', 'HALF001'
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(ROOT, 'source', 'cache')
OUT = os.path.join(ROOT, 'source', 'raw.json')
FRESH = '--fresh' in sys.argv
os.makedirs(CACHE, exist_ok=True)


def get(url, name):
    path = os.path.join(CACHE, name)
    if not FRESH and os.path.exists(path) and os.path.getsize(path) > 2000:
        return open(path, encoding='utf-8').read()
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            data = urllib.request.urlopen(req, timeout=40).read().decode('utf-8', 'replace')
            open(path, 'w', encoding='utf-8').write(data)
            time.sleep(0.12)
            return data
        except Exception as e:  # 잠깐 쉬고 다시
            print('  다시 시도', attempt + 1, name, e)
            time.sleep(2 + attempt * 3)
    raise SystemExit('받지 못함: ' + url)


def vo_items(page):
    """목록 화면 머리 부분에 실려 오는 항목 묶음에서 값 꺼내기"""
    head = page[:page.find('<body')]
    out = []
    for chunk in head.split('model.DifVO@')[1:]:
        def f(key, nxt):
            m = re.search(r',' + key + r'=(.*?),' + nxt + r'=', chunk, re.S)
            return m.group(1).strip() if m else ''
        ser = f('difSer', 'difSiteNm')
        if not re.fullmatch(r'[0-9a-f-]{36}', ser):
            continue
        out.append({
            'ser': ser,
            'title': f('difTitle', 'difYear'),
            'field': [x for x in (f('difField1Nm', 'difField2'), f('difField2Nm', 'difField3'), f('difField3Nm', 'difGovDepart1')) if x],
            'dept': [x for x in (f('difGovDepart1Nm', 'difGovDepart2'), f('difGovDepart2Nm', 'difGovDepart3'), f('difGovDepart3Nm', 'difHalf')) if x],
            'when': f('difPer1Nm', 'difPropExcl'),
            'target': [x for x in (f('difTarget1Nm', 'difTarget2'), f('difTarget2Nm', 'difTarget3'), f('difTarget3Nm', 'difTel1')) if x],
            'site': f('difSiteUrl', 'difSubTitle'),
            'siteNm': f('difSiteNm', 'difSiteUrl'),
        })
    return out


main = get(BASE + '/mec/ots/dif/main.do', 'main.html')
lists = []
for code in sorted(set(re.findall(r'difGovDepart1=(\w+)', main))):
    lists.append(('DIFGODEPRT', 'difGovDepart1', code))
for code in sorted(set(re.findall(r'difField1=(DIFFIELD\d+)', main))):
    lists.append(('DIFTYPCD', 'difField1', code))
for code in sorted(set(re.findall(r'difPer1=(DIFPER\d+)', main))):
    lists.append(('DIFPERCD', 'difPer1', code))

items = {}
for base, key, code in lists:
    url = f'{BASE}/mec/ots/dif/subList.do?comBaseCd={base}&{key}={code}&temp={YEAR}&temp2={HALF}'
    page = get(url, f'list_{code}.html')
    got = vo_items(page)
    for it in got:
        items.setdefault(it['ser'], it)
    print(f'{code:12s} {len(got):3d}건  (모은 것 {len(items)})')

print('항목', len(items))
n = 0
for ser, it in items.items():
    url = f'{BASE}/mec/ots/dif/view.do?comBaseCd=DIFTYPCD&difSer={ser}&temp={YEAR}&temp2={HALF}'
    page = get(url, f'view_{ser}.html')
    body = page[page.find('<body'):]
    m = re.search(r'class="con01_tit_p1">(.*?)</p>', body, re.S)
    it['title_view'] = html.unescape(re.sub(r'\s+', ' ', m.group(1))).strip() if m else ''
    m = re.search(r'class="dif-pdf-src">(.*?)</span>', body, re.S)
    it['src'] = html.unescape(m.group(1)).strip() if m else ''
    pages = []
    for fig in re.findall(r'<figure class="dif-pdf-page">(.*?)</figure>', body, re.S):
        pno = re.search(r'pageNo=(\d+)', fig)
        cap = re.search(r'class="dif-pdf-caption"[^>]*>(.*?)</span>', fig, re.S)
        txt = re.search(r'class="dif-pdf-text">(.*?)</span>\s*</figcaption>', fig, re.S)
        pages.append({
            'pdf': int(pno.group(1)) if pno else None,
            'p': re.sub(r'\D', '', cap.group(1)) if cap else '',
            't': html.unescape(txt.group(1)).strip() if txt else '',
        })
    it['pages'] = pages
    # 참고 사이트·첨부파일 칸
    tail = body[body.find('difPdfLightbox'):]
    tail = re.sub(r'<script.*?</script>', '', tail, flags=re.S)
    links = []
    for href, label in re.findall(r'<a[^>]+href="(https?://[^"]+)"[^>]*>(.*?)</a>', tail[:tail.find('class="footer"')], re.S):
        label = re.sub(r'<[^>]+>', '', label).strip()
        if 'econedu.go.kr' in href or 'whatsnew' in href:
            continue
        links.append({'url': html.unescape(href), 'label': html.unescape(label)})
    it['links'] = links
    it['url'] = url
    n += 1
    if n % 50 == 0:
        print('  상세', n)

json.dump(list(items.values()), open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
nop = [i['title'] for i in items.values() if not i['pages'] or not i['pages'][0]['t']]
print('저장', OUT, len(items), '건 · 본문 없는 항목', len(nop), nop[:10])
