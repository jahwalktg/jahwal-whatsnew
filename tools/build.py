# -*- coding: utf-8 -*-
"""source/raw.json(책자 원문) + tools/curate.py(현장 분류) → data.js

  py -X utf8 tools/build.py          # data.js 만들기
  py -X utf8 tools/build.py --check  # 갈라 읽기가 어긋난 항목 보기

원문 글자는 고치지 않는다(공공누리 제3유형: 출처표시 + 변경금지).
여기서 하는 일은 원문을 「누가 / 무엇이 / 어떻게 / 문의」 자리로 갈라 놓는 것뿐이다.
"""
import json, os, re, sys, html

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
raw = json.load(open(os.path.join(ROOT, 'source', 'raw.json'), encoding='utf-8'))

DEPTS = sorted({x.strip() for i in raw for x in i['dept']} | {'국립중앙과학관', '범정부마이데이터추진단', '우주항공청', '방송미디어통신위원회'}, key=len, reverse=True)
BUL = ('•', '*', '※', '-', '·', '▪', '○', '①', '②', '③', '④', '(', '＊', '→', '+')


def qkind(q):
    if '문의' in q:
        return 'ask'
    if '달라지' in q or '새롭게 도입' in q:
        return 'diff'
    if q.startswith('누가') or q.startswith('누구') or '대상' in q[:12]:
        return 'who'
    if q.startswith('어떻게') or q.startswith('언제') or '신청' in q:
        return 'how'
    if q.startswith('어떤') or q.startswith('실제로') or q.startswith('얼마'):
        return 'what'
    return 'etc'


def norm(x):
    return re.sub(r'\s', '', x)


LABEL = r'(추진\s?배경|주요\s?내용|기대\s?효과|시\s행\s일|시행일)'


def parse(it):
    t = html.unescape(it['pages'][0]['t']).replace('\r', '')
    lines = [l.rstrip() for l in t.split('\n')]
    if lines and (re.search(r'whatsnew\.mofe\.go\.kr\s*•\s*\d+$', lines[-1]) or re.match(r'^\d+\s+2027년부터 이렇게 달라집니다$', lines[-1])):
        lines.pop()
    # 책 옆 귀퉁이 글자가 섞여 들어온 것은 갈라 읽을 때만 뺀다(원문 t 는 그대로)
    lines = [re.sub(r'^(달라지는 주요 제도|신구대비표)(?=기대효과|Q\.)', '', l) for l in lines]
    o = {'warn': [], 'dept': lines[0].strip()}
    title = norm(html.unescape(it['title_view'] or it['title']))
    ti = next((k for k, l in enumerate(lines[:9]) if re.match(r'^- .+ -$', l.strip())), None)
    if ti is None:
        o['warn'].append('머리 꼴 다름')
        ti = 2
    o['head'] = ' '.join(l.strip() for l in lines[1:ti]).strip()
    # 제목이 다시 나오는 줄 찾기 → 그 사이가 꼬리표·담당
    k2 = None
    for k in range(ti + 1, min(ti + 8, len(lines))):
        n = norm(lines[k])
        if not lines[k].lstrip().startswith('#') and len(n) >= 4 and title.startswith(n):
            k2 = k
            acc = n
            while k2 + 1 < len(lines) and len(acc) < len(title) and title.startswith(acc + norm(lines[k2 + 1])):
                k2 += 1
                acc += norm(lines[k2])
            break
    if k2 is None:
        o['warn'].append('제목 줄 못 찾음')
        first = ti + 1
        k2 = next((k for k in range(ti + 1, ti + 6) if lines[k].lstrip().startswith('#')), ti + 1)
        hdr = lines[first:k2 + 1]
    else:
        n = norm(lines[k2])
        first = next(k for k in range(ti + 1, k2 + 1) if title.startswith(norm(lines[k])) and not lines[k].lstrip().startswith('#') and len(norm(lines[k])) >= 4)
        hdr = lines[ti + 1:first]
    tags, desks = [], []
    names = sorted(set(DEPTS) | {o['dept']} | set(re.split(r'[·/,]\s*', o['dept'])), key=len, reverse=True)
    for l in hdr:
        s = l.strip()
        if not s:
            continue
        if s.startswith('#'):
            cut = None
            for d in names:
                p = s.find(d, s.rfind('#') + 1) if d else -1
                if p > 0 and (cut is None or p < cut):
                    cut = p
            if cut is None and re.search(r'\d{2,4}-\d{3,4}-\d{4}', s):
                o['warn'].append('담당 못 가름')
            if cut is not None:
                desks.append(s[cut:].strip())
                s = s[:cut]
            tags += [x.strip(' ,') for x in s.split('#') if x.strip(' ,')]
        else:
            desks.append(s)
    o['tags'], o['desk'] = tags, desks
    body = lines[k2 + 1:]
    qi = next((n for n, l in enumerate(body) if l.startswith('Q.')), len(body))
    sec, cur = {}, None
    for l in body[:qi]:
        m = re.match(r'^([①②]?)' + LABEL + r'\s*(.*)$', l) or re.match(r'^(.*?)' + LABEL + r'()$', l) or re.match(r'^(.*?)(시\s행\s일)\s*(.*)$', l)
        if m:
            cur = norm(m.group(2))
            rest = (m.group(1) + ' ' + m.group(3)).strip()
            sec[cur] = [rest] if rest else []
        elif cur:
            sec[cur].append(l)
    for need in ('추진배경', '주요내용'):
        if need not in sec:
            o['warn'].append(need + ' 없음')
    o['why'] = '\n'.join(sec.get('추진배경', [])).strip()
    o['main'] = '\n'.join(sec.get('주요내용', [])).strip()
    o['effect'] = '\n'.join(sec.get('기대효과', [])).strip()
    o['date'] = ' '.join(sec.get('시행일', [])).strip()
    if not o['date']:
        o['warn'].append('시행일 없음')
    qa, curq = [], None
    for l in body[qi:]:
        if l.startswith('Q.'):
            q, rest = l[2:].strip(), ''
            m = re.match(r'^(.*?\?)\s*(•.*)$', q)
            if m:
                q, rest = m.group(1), m.group(2)
            curq = {'q': q, 'a': [rest] if rest else []}
            qa.append(curq)
        elif curq is not None:
            curq['a'].append(l)
    story = ''
    if qa:
        last = qa[-1]['a']
        seen = False
        for n, l in enumerate(last):
            s = l.strip()
            if s.startswith(BUL):
                seen = True
                continue
            if seen and len(s) >= 38 and not re.search(r'\d{2,4}-\d{3,4}|www\.|\.go\.kr|\.or\.kr|☎|콜센터', s):
                story = '\n'.join(last[n:]).strip()
                qa[-1]['a'] = last[:n]
                break
    o['qa'] = [{'k': qkind(x['q']), 'q': x['q'], 'a': '\n'.join(x['a']).strip()} for x in qa]
    o['story'] = story
    if not any(x['k'] == 'ask' for x in o['qa']):
        o['warn'].append('문의 없음')
    return t, o


def when_key(it, date):
    """달력용 묶음: 0 = 2026년에 이미 시행, 1~12 = 2027년 그 달, 13 상반기 중, 14 하반기 중, 15 연중·시기 따로
    날짜가 적혀 있으면 일(day)까지."""
    w = it['when']
    d = date.replace('’', "'")
    if ('2027' not in d and "'27" not in d) and re.search(r"2026|'26", d):
        return 0, 0
    mon = int(w[:-1]) if re.fullmatch(r'\d+월', w) else None
    day = 0
    m = re.search(r'2027년\s*(\d{1,2})\s*[~∼-]?\s*\d{0,2}월(?:\s*(\d{1,2})일)?', d) or re.search(r'2027\.\s*(\d{1,2})\.\s*(\d{1,2})?', d)
    if m:
        if mon is None:
            mon = int(m.group(1))
        if m.group(2) and mon == int(m.group(1)):
            day = int(m.group(2))
    if mon is None:
        wd = w + d
        mon = 13 if re.search(r'상반기|1분기|2분기|1학기', wd) and not re.search(r'2-3분기|하반기', wd) else 14 if re.search(r'하반기|3분기|4분기|2학기', wd) and '2-3분기' not in wd else 15
    return mon, day


def main():
    from curate import curate
    out, bad = [], []
    for it in sorted(raw, key=lambda i: int(i['pages'][0]['p'])):
        t, o = parse(it)
        title = html.unescape(it['title_view'] or it['title']).strip()
        mon, day = when_key(it, o['date'])
        rec = {
            'id': int(it['pages'][0]['p']),          # 책자 쪽수 = 번호
            'pdf': it['pages'][0]['pdf'],
            'ser': it['ser'],
            'title': title,
            'dept': o['dept'], 'deptTag': [x.strip() for x in it['dept']],
            'field': it['field'][0] if it['field'] else '',
            'when': it['when'], 'mon': mon, 'day': day,
            'head': o['head'], 'tags': o['tags'], 'desk': o['desk'],
            'why': o['why'], 'main': o['main'], 'effect': o['effect'], 'date': o['date'],
            'qa': o['qa'], 'story': o['story'], 't': t,
        }
        rec.update(curate(rec))
        if not rec['aud']:
            from curate import SITE
            rec['aud'] = sorted({SITE[x.strip()] for x in it['target'] if x.strip() in SITE})
        out.append(rec)
        if o['warn']:
            bad.append((rec['id'], title, o['warn']))
    if '--check' in sys.argv:
        for b in bad:
            print(b)
        print('어긋남', len(bad), '/', len(out))
        print('사례 있음', sum(1 for r in out if r['story']), '담당 있음', sum(1 for r in out if r['desk']), '담당 둘', sum(1 for r in out if len(r['desk'])>1))
        import collections
        print(collections.Counter(len(r['why'])==0 for r in out), collections.Counter(x['k'] for r in out for x in r['qa']))
        print([ (r['id'],r['dept'],r['deptTag']) for r in out if r['dept'] not in r['deptTag']][:40])
        print([(r['id'],x['q']) for r in out for x in r['qa'] if x['k']=='etc'][:60])
        return
    meta = {
        'book': '2027년부터 이렇게 달라집니다', 'pub': '재정경제부', 'pubDate': '2026-12-31',
        'site': 'https://whatsnew.mofe.go.kr', 'made': __import__('datetime').date.today().isoformat(), 'n': len(out),
    }
    js = 'window.DALLA=' + json.dumps({'meta': meta, 'items': out}, ensure_ascii=False, separators=(',', ':')) + ';\n'
    open(os.path.join(ROOT, 'data.js'), 'w', encoding='utf-8').write(js)
    print('data.js', len(js) // 1024, 'KB ·', len(out), '건 · 어긋남', len(bad))
    import collections
    print('현장', collections.Counter(r['tier'] for r in out))
    print('대상', collections.Counter(a for r in out for a in r['aud']).most_common())


if __name__ == '__main__':
    main()
