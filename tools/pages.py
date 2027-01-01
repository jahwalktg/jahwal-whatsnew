# -*- coding: utf-8 -*-
"""책자 쪽 그림 350장을 정부 누리집에서 받아 pages/<쪽그림번호>.jpg 로 둔다(인터넷 없이도 표가 보이게).
   py -X utf8 tools/pages.py        이미 받은 것은 건너뜀
   그림은 고치지 않고 받은 그대로 둔다(공공누리 제3유형 — 변경금지)."""
import json, os, sys, time, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = 'https://www.econedu.go.kr/mec/ots/dif/pdfPage.do?pdfSer=6&pageNo=%d'
OUT = os.path.join(ROOT, 'pages')
os.makedirs(OUT, exist_ok=True)

raw = json.load(open(os.path.join(ROOT, 'source', 'raw.json'), encoding='utf-8'))
nums = sorted({int(p['pdf']) for r in raw for p in r.get('pages', [])})
got = skip = 0
bad = []
for i, n in enumerate(nums, 1):
    fp = os.path.join(OUT, '%d.jpg' % n)
    if os.path.exists(fp) and os.path.getsize(fp) > 20000:
        skip += 1
        continue
    ok = False
    for attempt in range(4):
        try:
            req = urllib.request.Request(URL % n, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req, timeout=40) as r:
                b = r.read()
            if b[:2] == b'\xff\xd8' and len(b) > 20000:      # JPEG 맞는지
                open(fp, 'wb').write(b)
                ok = True
                break
        except Exception as e:
            err = e
        time.sleep(2 + attempt * 3)
    if ok:
        got += 1
    else:
        bad.append(n)
    if i % 50 == 0:
        print(i, '/', len(nums), flush=True)
    time.sleep(0.25)
size = sum(os.path.getsize(os.path.join(OUT, f)) for f in os.listdir(OUT))
print('받음', got, '· 건너뜀', skip, '· 실패', bad, '· 모두', len(os.listdir(OUT)), '장', round(size / 1048576, 1), 'MB')
