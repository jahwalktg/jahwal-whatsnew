# -*- coding: utf-8 -*-
"""카카오톡·문자에 주소를 보낼 때 뜨는 미리보기 그림 og.png (1200x630) 만들기.
index.html 의 스타일과 손그림(#art 등)을 그대로 가져와 한 장으로 찍는다.
쓰는 법:  py -X utf8 tools/make_og.py      (크롬이 있어야 함)"""
import re, subprocess, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parent.parent
src = (ROOT / 'index.html').read_text(encoding='utf-8')
style = re.search(r'<style>(.*?)</style>', src, re.S).group(1)
sprite = re.search(r'<svg class="sprite".*?</svg>\s*(?=<div class="page">)', src, re.S).group(0)
html = '''<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><style>''' + style + '''
html,body{width:1200px;height:630px;overflow:hidden}
body{position:relative;background:var(--paper)}
.og{position:absolute;left:50px;top:40px;width:1092px;height:478px;display:block;padding:36px 36px 30px 96px;
  background:repeating-linear-gradient(var(--surface) 0 51px,var(--rule) 51px 53px);box-shadow:10px 10px 0 var(--line);border-width:3.5px}
.og::before{left:66px;width:3px}
.og .holes{left:22px;padding:40px 0}.og .holes i{width:21px;height:21px;border-width:3.5px}
.og .tape{top:-18px;right:170px;width:160px;height:38px}
.og .crumb{font-size:27px}
.og h1{font-size:86px;margin-top:8px;line-height:1.16;white-space:nowrap}
.og .row{display:grid;grid-template-columns:minmax(0,1fr) 310px;gap:10px;align-items:end;margin-top:6px}
.og .heroart{margin-bottom:-6px}
.og .sub{font-size:28px;line-height:53px;margin-top:14px;max-width:none;white-space:nowrap}
.og .stats{gap:14px;margin-top:22px;flex-wrap:nowrap}
.og .stats button{font-size:22px;min-height:58px;padding:0 15px 0 10px;white-space:nowrap;border-width:3.5px;box-shadow:4px 4px 0 var(--ink)}
.foot{position:absolute;left:54px;right:54px;top:548px;display:flex;justify-content:space-between;align-items:center;font-size:25px;font-weight:700;color:var(--muted)}
.foot b{color:var(--ink);font-weight:900}
</style></head><body>''' + sprite + '''
<div class="hero og">
  <span class="holes"><i></i><i></i><i></i><i></i></span><span class="tape"></span>
  <p class="crumb"><svg class="ic c2"><use href="#i-mega"/></svg>복지 현장 알림장 · 2027 상반기</p>
  <h1>2027, <span class="hl">뭐가 달라지지?</span></h1>
  <div class="row"><div>
    <p class="sub">올해 바뀌거나 새로 생기는 제도 <b>350가지</b>,<br>우리에게 해당하는 것부터 찾아 바로 안내해요.</p>
    <div class="stats"><button><svg class="ic"><use href="#i-find"/></svg>대상별로 찾기</button><button><svg class="ic c3"><use href="#i-pen"/></svg>안내 문구 복사</button><button><svg class="ic c4"><use href="#i-book"/></svg>안내지 인쇄</button></div>
  </div><svg class="heroart" viewBox="0 0 340 252"><use href="#art"/></svg></div>
</div>
<p class="foot"><span>출처: 재정경제부 「2027년부터 이렇게 달라집니다」</span><b>jahwalktg.github.io/jahwal-whatsnew</b></p>
</body></html>'''
tmp = ROOT / 'tools' / '_og.html'
tmp.write_text(html, encoding='utf-8')
chrome = next(p for p in [r'C:\Program Files\Google\Chrome\Application\chrome.exe', r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe'] if pathlib.Path(p).exists())
out = ROOT / 'og.png'
subprocess.run([chrome, '--headless=new', '--disable-gpu', '--hide-scrollbars', '--force-device-scale-factor=1', '--window-size=1200,630',
                '--screenshot=' + str(out), tmp.as_uri()], check=True, timeout=120)
tmp.unlink()
print('og.png', out.stat().st_size)
