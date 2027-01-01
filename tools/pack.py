# -*- coding: utf-8 -*-
"""기관에 파일로 나눠 줄 묶음 만들기 →  배포/2027뭐가달라지지_그림포함.zip · _가벼운판.zip
   py -X utf8 tools/pack.py
   들어가는 것: html(= index.html, 바깥 스크립트 줄만 뺌) · data.js · 읽어주세요.txt (+ 그림포함판은 pages/ 350장)
   압축을 풀고 html 파일을 두 번 누르면 인터넷 없이도 열린다(가벼운판은 책자 쪽 그림만 인터넷 필요)."""
import io, os, re, zipfile, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
html = re.sub(r'<script src="https://jahwalktg\.github\.io/contact\.js" defer></script>\n?', '', html)
data = open(os.path.join(ROOT, 'data.js'), encoding='utf-8').read()
today = datetime.date.today().isoformat()
readme = f"""2027, 뭐가 달라지지? — 복지 현장 알림장  ({today} 묶음)

■ 여는 법
  1. 이 압축 파일을 풀어 주세요(안에 든 파일·폴더가 같은 자리에 있어야 합니다).
  2. 「2027뭐가달라지지.html」을 두 번 누르면 인터넷 브라우저(크롬·엣지)에서 열립니다.
  ※ 인터넷이 없어도 찾기·안내 문구 복사·인쇄·교육 화면이 됩니다.
     「그림포함」 묶음은 책자 쪽 그림(전·후 비교 표)도 인터넷 없이 보입니다.
     「가벼운판」은 쪽 그림만 인터넷이 있어야 보입니다.

■ 무엇을 할 수 있나요
  · 대상자별(수급·차상위, 청년, 어르신, 한부모 …)로 달라지는 제도 찾기
  · 참여자·이용자에게 보낼 안내 문구 복사(문자·카톡)
  · 담아서 안내지 인쇄, 한눈에 표로 인쇄(교육 자료)
  · 달마다 보기, 교육 화면으로 크게 넘겨 보기

■ 자료
  재정경제부 「2027년부터 이렇게 달라집니다」(2026. 12. 31. 발간, whatsnew.mofe.go.kr)
  공공누리 제3유형(출처표시·변경금지) — 원문 글자를 고치지 않고 실었습니다.
  「누구에게」 분류와 「현장 메모」는 도구가 붙인 참고 글입니다.
  대상·금액·일정은 신청 전에 항목마다 적힌 문의처에 꼭 확인하세요.

만든 사람: 자활전문강사 김태균
"""
out = os.path.join(ROOT, '배포')
os.makedirs(out, exist_ok=True)
for old in os.listdir(out):                     # 옛 묶음 지우기
    if old.endswith('.zip'):
        os.remove(os.path.join(out, old))
NAME = '2027뭐가달라지지'
pages = os.path.join(ROOT, 'pages')
for full in (False, True):
    zp = os.path.join(out, NAME + ('_그림포함' if full else '_가벼운판') + '.zip')
    with zipfile.ZipFile(zp, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr(NAME + '/' + NAME + '.html', html)
        z.writestr(NAME + '/data.js', data)
        z.writestr(NAME + '/읽어주세요.txt', readme.replace('\n', '\r\n').encode('utf-8-sig'))
        if full and os.path.isdir(pages):
            for f in sorted(os.listdir(pages)):   # 그림은 이미 압축돼 있어 그대로 넣음
                z.write(os.path.join(pages, f), NAME + '/pages/' + f, zipfile.ZIP_STORED)
    print(zp, round(os.path.getsize(zp) / 1048576, 1), 'MB')
