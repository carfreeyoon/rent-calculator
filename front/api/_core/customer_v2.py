"""Bind the original comparison workbench UI to the existing calculator outputs.

customer_ui contains the unchanged reference HTML, CSS, JS and logo. All numeric
values are supplied by app.py; this adapter never saves quotes or sends messages.
"""
from pathlib import Path
import base64
import html
import re
from copy import deepcopy
from bs4 import BeautifulSoup

ROOT = Path(__file__).parent / 'customer_ui'

def _won(value):
    return f'{int(value):,}원'


BRANDS = ['현대', '기아', '제네시스', '쉐보레', '르노코리아', '르노', 'KGM', 'KG모빌리티', '쌍용', 'BMW', '벤츠', '메르세데스-벤츠',
          '아우디', '폭스바겐', '볼보', '테슬라', '토요타', '렉서스', '혼다', '포르쉐', '미니', 'MINI', '랜드로버', '지프', '포드', '링컨', '폴스타', 'BYD']
SPEC = re.compile(r'^(?:\d+(?:\.\d+)?[LT]?|가솔린|디젤|휘발유|하이브리드|HEV|PHEV|LPG|LPi|LPI|전기|EV|터보|T|2WD|4WD|AWD|FWD|RWD|\d+인승|\d+도어|자동|수동|\(자동\)|\(수동\)|밴|롱레인지|스탠다드)$', re.I)


IMPORT_BRANDS = {'BMW', '벤츠', '메르세데스-벤츠', '아우디', '폭스바겐', '볼보', '테슬라', '토요타', '렉서스', '혼다', '포르쉐', '미니', 'MINI',
                 '랜드로버', '지프', '포드', '링컨', '폴스타', 'BYD', '재규어', '캐딜락', '마세라티', '벤틀리', '롤스로이스', '푸조', '닛산', '인피니티'}

def default_insurance(price, car_name):
    """사이트 기준 기본 보험료: 국산 차량가 1.5%, 수입 2.3% (만 원 단위 반올림)."""
    brand = str(car_name or '').split()[0] if str(car_name or '').split() else ''
    pct = 2.3 if brand in IMPORT_BRANDS else 1.5
    return int(round(int(price or 0) * pct / 100, -4)), pct

def split_car_name(name):
    """'기아 카니발 가솔린 1.6 터보 하이브리드 2WD 7인승 노블레스' → 브랜드·차종·사양·트림. 확신이 없으면 원문 그대로."""
    words = str(name or '').split()
    if not words:
        return '', '', '', ''
    brand = words.pop(0) if words[0] in BRANDS else ''
    model = []
    while words and not SPEC.match(words[0]):
        model.append(words.pop(0))
    if not model:
        return brand, ' '.join(words), '', ''
    tail = []
    while words and re.match(r'^\(?(?:자동|수동)\)?$', words[-1]):
        tail.insert(0, words.pop())
    trim = ''
    if words and not SPEC.match(words[-1]) and not re.search(r'\d', words[-1]):
        trim = words.pop()
    return brand, ' '.join(model), ' '.join(words + tail), trim

def spec_groups(spec):
    """'가솔린 1.6 터보 하이브리드 2WD 7인승' → ['가솔린 1.6 터보 하이브리드', '2WD', '7인승']"""
    groups, cur = [], []
    for w in spec.split():
        if re.match(r'^(?:2WD|4WD|AWD|FWD|RWD|\d+인승|\d+도어|\(?자동\)?|\(?수동\)?)$', w, re.I):
            if cur: groups.append(' '.join(cur)); cur = []
            groups.append(w)
        else:
            cur.append(w)
    if cur: groups.append(' '.join(cur))
    return groups

def split_options(text):
    text = str(text or '').strip()
    if not text or text in ('-', '없음'):
        return []
    parts, buf, depth = [], '', 0
    for ch in text:
        depth += ch == '('
        depth -= ch == ')' and depth > 0
        if ch in ',/+' and depth == 0:
            parts.append(buf.strip()); buf = ''
        else:
            buf += ch
    parts.append(buf.strip())
    return [p for p in parts if p]

SHEET_CSS = """
.cf-sheet-back{position:fixed;inset:0;z-index:2147483000;background:rgba(10,18,40,0);display:flex;align-items:flex-end;justify-content:center;transition:background .25s}
.cf-sheet-back[hidden]{display:none}
.cf-sheet-back.on{background:rgba(10,18,40,.45)}
.cf-sheet{width:min(430px,100vw);background:#fff;border-radius:22px 22px 0 0;padding:22px 22px 18px;transform:translateY(100%);transition:transform .28s cubic-bezier(.2,.8,.2,1);font-family:-apple-system,BlinkMacSystemFont,"Apple SD Gothic Neo","Malgun Gothic",sans-serif;letter-spacing:-.02em;color:#0f1d3d;box-shadow:0 -10px 30px rgba(10,20,45,.15)}
.cf-sheet-back.on .cf-sheet{transform:none}
.cf-top{display:flex;align-items:center;justify-content:space-between}
.cf-top b{font-size:19px;font-weight:850}
.cf-x{border:0;background:none;font-size:26px;line-height:1;color:#9aa5bb;cursor:pointer;padding:0 2px}
.cf-sub{margin:6px 0 16px;font-size:13px;color:#6b7896}
html:is(.caprio-dark,:not(.caprio-dark)) body .cf-sheet-back .cf-sheet{position:relative;max-height:92vh;overflow:auto;background:#fff!important;color:#17243c!important;font-family:Pretendard,-apple-system,BlinkMacSystemFont,"Apple SD Gothic Neo","Malgun Gothic",sans-serif;padding:14px 20px 20px!important}
html:is(.caprio-dark,:not(.caprio-dark)) body .cf-sheet-back .cf-grab{width:36px;height:4px;border-radius:4px;background:#dfe3ea;margin:0 auto 16px}
html:is(.caprio-dark,:not(.caprio-dark)) body .cf-sheet-back .cf-x{position:absolute;top:18px;right:12px;width:44px;height:44px;border:0!important;background:none!important;font-size:17px;line-height:1;color:#9aa3b2!important;cursor:pointer;padding:0}
html:is(.caprio-dark,:not(.caprio-dark)) body .cf-sheet-back .cf-title{font-size:20px;font-weight:800;color:#14181f!important;letter-spacing:-.045em;margin:0;padding-right:36px}
html:is(.caprio-dark,:not(.caprio-dark)) body .cf-sheet-back .cf-sub{margin:5px 0 6px;color:#78808e!important;font-size:13.5px;line-height:1.5}
html:is(.caprio-dark,:not(.caprio-dark)) body .cf-sheet-back .cf-fields{display:block}
html:is(.caprio-dark,:not(.caprio-dark)) body .cf-sheet-back .cf-g{position:relative;display:block;padding:16px 0;margin:0;background:none!important;border-bottom:1px solid #eef0f4}
html:is(.caprio-dark,:not(.caprio-dark)) body .cf-sheet-back .cf-g:last-child{border-bottom:0}
html:is(.caprio-dark,:not(.caprio-dark)) body .cf-sheet-back .cf-t{display:flex;align-items:center;min-height:28px}
html:is(.caprio-dark,:not(.caprio-dark)) body .cf-sheet-back .cf-t>b{font-size:15.5px;font-weight:700;letter-spacing:-.03em;color:#14181f!important}
html:is(.caprio-dark,:not(.caprio-dark)) body .cf-sheet-back .cf-i{position:relative;flex:none;width:16px;height:16px;margin:0 0 0 5px;padding:0!important;border:0!important;border-radius:50%!important;background:#e6e9ef!important;color:#78808e!important;font:800 10.5px/16px Pretendard,-apple-system,sans-serif;text-align:center;cursor:pointer;min-height:0}
html:is(.caprio-dark,:not(.caprio-dark)) body .cf-sheet-back .cf-i:after{content:"";position:absolute;inset:-13px}
html:is(.caprio-dark,:not(.caprio-dark)) body .cf-sheet-back .cf-i[aria-expanded=true]{background:#185bf0!important;color:#fff!important}
html:is(.caprio-dark,:not(.caprio-dark)) body .cf-sheet-back .cf-tip{position:absolute;left:0;top:52px;z-index:3;max-width:100%;padding:9px 13px;border-radius:10px;background:#14181f;color:#fff!important;font-size:13px;font-weight:500;line-height:1.45;word-break:keep-all;animation:cfTip .16s ease both}
html:is(.caprio-dark,:not(.caprio-dark)) body .cf-sheet-back .cf-tip[hidden]{display:none}
html:is(.caprio-dark,:not(.caprio-dark)) body .cf-sheet-back .cf-tip:before{content:"";position:absolute;left:var(--a,60px);top:-4px;width:10px;height:10px;border-radius:2px;background:inherit;transform:rotate(45deg)}
html:is(.caprio-dark,:not(.caprio-dark)) body .cf-sheet-back .cf-in{margin-left:auto;display:inline-flex;align-items:baseline;justify-content:flex-end;gap:4px;min-width:110px;padding:6px 0;margin-block:-6px;font-size:13px;font-weight:600;color:#78808e!important;white-space:nowrap;cursor:text}
html:is(.caprio-dark,:not(.caprio-dark)) body .cf-sheet-back .cf-in input{box-sizing:content-box!important;width:var(--w,3ch)!important;height:25px!important;min-height:0!important;margin:0!important;padding:0 2px!important;border:0!important;border-bottom:1.5px solid #cfd5df!important;border-radius:0!important;background:none!important;box-shadow:none!important;outline:0!important;text-align:right!important;font:inherit;font-size:19px!important;font-weight:800!important;font-variant-numeric:tabular-nums;letter-spacing:-.02em;color:#14181f!important;-webkit-text-fill-color:#14181f!important}
html:is(.caprio-dark,:not(.caprio-dark)) body .cf-sheet-back .cf-in input:focus{border-bottom-color:#185bf0!important}
html:is(.caprio-dark,:not(.caprio-dark)) body .cf-sheet-back .cf-chips{position:relative;display:grid;grid-template-columns:repeat(3,1fr);margin-top:10px;padding:3px;border-radius:11px;background:#f3f5f8}
html:is(.caprio-dark,:not(.caprio-dark)) body .cf-sheet-back .cf-chips:before{content:"";position:absolute;top:3px;bottom:3px;left:3px;width:calc((100% - 6px)/3);border-radius:9px;background:#fff;box-shadow:0 1px 5px rgba(15,28,51,.14);opacity:0;transform:translateX(calc(var(--i,1)*100%));transition:transform .28s cubic-bezier(.2,.8,.2,1),opacity .2s}
html:is(.caprio-dark,:not(.caprio-dark)) body .cf-sheet-back .cf-chips.has:before{opacity:1}
html:is(.caprio-dark,:not(.caprio-dark)) body .cf-sheet-back .cf-chips button{position:relative;display:flex;align-items:center;justify-content:center;gap:4px;min-width:0;min-height:38px;padding:0 2px!important;border:0!important;border-radius:9px!important;background:none!important;box-shadow:none!important;color:#5d6573!important;font:inherit;letter-spacing:-.03em;white-space:nowrap;cursor:pointer;transition:color .2s}
html:is(.caprio-dark,:not(.caprio-dark)) body .cf-sheet-back .cf-chips b{font-size:13.5px;font-weight:700;color:inherit!important}
html:is(.caprio-dark,:not(.caprio-dark)) body .cf-sheet-back .cf-chips small{font-size:12.5px;font-weight:500;color:inherit!important;opacity:.8}
html:is(.caprio-dark,:not(.caprio-dark)) body .cf-sheet-back .cf-chips button.on{color:#185bf0!important}
html:is(.caprio-dark,:not(.caprio-dark)) body .cf-sheet-back .cf-i:focus-visible,html:is(.caprio-dark,:not(.caprio-dark)) body .cf-sheet-back .cf-chips button:focus-visible{outline:2px solid #185bf0;outline-offset:1px}
html:is(.caprio-dark,:not(.caprio-dark)) body .cf-sheet-back .cf-apply{display:block;width:100%;height:50px;margin-top:6px;border:0!important;border-radius:14px!important;background:#14181f!important;color:#fff!important;font:inherit;font-size:15.5px;font-weight:700;cursor:pointer}
html:is(.caprio-dark,:not(.caprio-dark)) body .cf-sheet-back .cf-apply:active{transform:scale(.99)}
@keyframes cfTip{from{opacity:0;transform:translateY(-4px)}}
@media(prefers-reduced-motion:reduce){html:is(.caprio-dark,:not(.caprio-dark)) body .cf-sheet-back .cf-chips:before,html:is(.caprio-dark,:not(.caprio-dark)) body .cf-sheet-back .cf-tip{transition:none;animation:none}}
"""

FAB_CSS = """
.fab-contact{position:sticky;bottom:14px;z-index:30;display:flex;align-items:center;gap:10px;margin:0 14px 14px;padding:13px 14px 13px 16px;border-radius:16px;background:#0a245d;color:#fff;text-decoration:none;box-shadow:0 12px 30px rgba(10,36,93,.35);font-family:-apple-system,BlinkMacSystemFont,"Apple SD Gothic Neo","Malgun Gothic",sans-serif;letter-spacing:-.02em;animation:fabUp .6s .8s cubic-bezier(.2,.8,.2,1) both;transition:opacity .3s,transform .3s}
.fab-contact b{font-size:14px;flex:1}
.fab-contact strong{font-size:12px;background:#2563eb;border-radius:9px;padding:8px 11px}
.fab-dot{width:8px;height:8px;border-radius:50%;background:#4ade80;box-shadow:0 0 0 0 rgba(74,222,128,.6);animation:fabPing 2s infinite}
.fab-contact.fixed{position:fixed;left:50%;bottom:16px;transform:translateX(-50%);width:min(400px,calc(100vw - 28px));margin:0}
.fab-contact.fixed{transition:transform .42s cubic-bezier(.2,.8,.2,1),width .42s cubic-bezier(.2,.8,.2,1),opacity .25s,box-shadow .42s}
.fab-contact.docking{box-shadow:0 2px 8px rgba(10,36,93,.15)}
.fab-contact.hide{opacity:0;pointer-events:none}
@keyframes fabUp{from{opacity:0;transform:translateY(20px)}}
.fab-contact.fixed{animation:none}
.fab-dot{animation-iteration-count:3}
.fab-contact.fixed{transition:transform .42s cubic-bezier(.2,.8,.2,1),width .42s cubic-bezier(.2,.8,.2,1),opacity .35s,box-shadow .42s,translate .5s cubic-bezier(.2,.8,.2,1),scale .3s cubic-bezier(.2,.8,.2,1)}
.fab-contact.pre{opacity:0;translate:0 28px;pointer-events:none}
.fab-contact.slim{scale:.92;opacity:.92}
.fab-contact.peak:after{content:"";position:absolute;inset:0;border-radius:inherit;pointer-events:none;animation:fabRing 1.3s ease-out 2}
@keyframes fabRing{0%{box-shadow:0 0 0 0 rgba(96,140,255,.6)}100%{box-shadow:0 0 0 16px rgba(96,140,255,0)}}
@media (prefers-reduced-motion:reduce){.fab-contact.peak:after{animation:none}.fab-contact.pre{translate:none}}
@keyframes fabPing{70%{box-shadow:0 0 0 8px rgba(74,222,128,0)}100%{box-shadow:0 0 0 0 rgba(74,222,128,0)}}
"""

def esc_name(t):
    return str(t).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def _num(text):
    m = re.search(r'\d+(?:\.\d+)?', str(text or '').replace(',', ''))
    return float(m.group()) if m else None


def _mileage_km(text):
    t = str(text or '').replace(',', '').replace(' ', '')
    n = _num(t)
    if n is None:
        return None
    return n * 10000 if '만' in t else n


def _mark_rate_tables(soup, v):
    """계산 기준 표에서 이 견적에 해당하는 줄을 초록으로, 잔존가치는 해당 칸을 더 진하게."""
    for tr in soup.select('#rates tr.selected'):
        tr['class'] = [c for c in tr.get('class', []) if c != 'selected']
    blocks = soup.select('#rates details')
    if len(blocks) < 3:
        return
    def pick(tr):
        tr['class'] = tr.get('class', []) + ['selected']
    # 1) 잔존가치: 주행거리 줄 + 기간 칸
    km = _mileage_km(v.get('mileage'))
    table = blocks[0].select_one('table')
    if table is not None and km:
        rows = table.select('tr')
        head = [_num(th.get_text()) for th in rows[0].select('th')]
        best = min(rows[1:], key=lambda r: abs((_mileage_km(r.select_one('td').get_text()) or 0) - km))
        if abs((_mileage_km(best.select_one('td').get_text()) or 0) - km) <= 2500:
            pick(best)
            months = _num(v.get('months'))
            if months in head:
                cell = best.select('td')[head.index(months)]
                cell['class'] = cell.get('class', []) + ['pick']
    # 2) 신용별 할부이자: 입력한 금리가 들어가는 구간
    rate = _num(v.get('installment_rate'))
    table = blocks[1].select_one('table')
    if table is not None and rate is not None:
        bands = []
        for tr in table.select('tr')[1:]:
            nums = [float(x) for x in re.findall(r'\d+(?:\.\d+)?', tr.select('td')[-1].get_text())]
            if len(nums) >= 2:
                bands.append((nums[0], nums[1], tr))
        if bands:
            hit = next((b for b in bands if b[0] <= rate <= b[1]), None)
            if hit is None:
                hit = min(bands, key=lambda b: min(abs(rate - b[0]), abs(rate - b[1])))
            pick(hit[2])
            note = soup.new_tag('p', attrs={'class': 'note'})
            note.string = f'입력한 할부 금리 {rate:g}% 기준 구간이에요.'
            table.parent.insert_after(note)
    # 3) 자동차세(배기량) · 취등록세(차종)
    tables = blocks[2].select('table')
    fuel = str(v.get('fuel_text') or '')
    cc = _num(v.get('cc_raw_text'))
    # '휘발유/전기'처럼 엔진이 같이 적힌 건 하이브리드. 전기·수소만 적힌 차만 전기차 줄
    ev = (('전기' in fuel) or ('수소' in fuel)) and not any(g in fuel for g in ('휘발유', '가솔린', '경유', '디젤', 'LPG', 'LPi'))
    if tables:
        rows = tables[0].select('tr')[1:]
        target = None
        if ev:
            target = next((r for r in rows if '전기' in r.get_text()), None)
        elif cc:
            for r in rows:
                label = r.select_one('td').get_text()
                limit = _num(label)
                if limit is None:
                    continue
                if '이하' in label and cc <= limit:
                    target = r; break
                if '초과' in label and cc > limit:
                    target = r; break
        if target is not None:
            pick(target)
    if len(tables) > 1:
        rows = tables[1].select('tr')[1:]
        seats = _num(v.get('passenger_count')) or 0
        if ev:
            key = '전기'
        elif '하이브리드' in fuel + str(v.get('car_shape') or '') + str(v.get('car_name') or '') or ('전기' in fuel and not ev):
            key = '하이브리드'
        elif seats >= 9 and '승합' in str(v.get('car_shape') or '') + str(v.get('car_name') or ''):
            key = '승합'
        elif cc and cc <= 1000:
            key = '경차'
        else:
            key = '일반'
        target = next((r for r in rows if key in r.select_one('td').get_text()), None)
        if target is not None:
            pick(target)


CATALOG_VIEW_JS = r'''
// 카탈로그 보기: 새 창 대신 이 화면 위에 덮어서 열고, 왼쪽 위 '< 비교 화면으로'나 폰 뒤로가기로 보던 자리로 돌아온다
(() => {
  const OK = /^https:\/\/carestimate\.kr\/assets\/pdf\/catalog\/[A-Za-z0-9_-]+\.pdf$/;
  const CSS = `#cf-cv{position:fixed;inset:0;z-index:2147483000;background:#3a3d42;display:flex;flex-direction:column;animation:cfcvIn .22s ease-out}
@keyframes cfcvIn{from{transform:translateY(14px);opacity:0}to{transform:none;opacity:1}}
#cf-cv header{height:52px;flex:0 0 auto;background:#fff;display:flex;align-items:center;padding:0 4px;box-shadow:0 1px 0 #e5e7eb}
#cf-cv .bk{border:0;background:none;font-family:inherit;font-weight:700;font-size:15px;color:#141416;display:flex;align-items:center;gap:2px;padding:10px 8px;cursor:pointer}
#cf-cv .bk svg{width:22px;height:22px}
#cf-cv .ct{margin-left:auto;margin-right:14px;font-size:12.5px;color:#8b8f99;font-weight:600}
#cf-cv iframe{flex:1;border:0;width:100%;background:#3a3d42}
#cf-cv .fb{display:none;position:absolute;left:50%;bottom:28px;transform:translateX(-50%);background:#fff;color:#141416;font-weight:700;font-size:14px;padding:12px 18px;border-radius:12px;text-decoration:none;box-shadow:0 6px 20px #0004;white-space:nowrap}
#cf-cv.err .fb{display:block}`;
  let ov = null;
  const close = () => { if (!ov) return; ov.remove(); ov = null; document.documentElement.style.overflow = ''; };
  const open = (url) => {
    if (ov) return;
    if (!document.getElementById('cf-cv-css')) { const st = document.createElement('style'); st.id = 'cf-cv-css'; st.textContent = CSS; document.head.appendChild(st); }
    ov = document.createElement('div'); ov.id = 'cf-cv';
    ov.innerHTML = '<header><button class="bk" type="button" aria-label="비교 화면으로 돌아가기"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M15 5l-7 7 7 7"/></svg>비교 화면으로</button><span class="ct"></span></header>'
      + '<iframe title="카탈로그" src="/catalog-view.html?u=' + encodeURIComponent(url) + '"></iframe>'
      + '<a class="fb" target="_blank" rel="noopener">새 창으로 열기 ↗</a>';
    ov.querySelector('.fb').href = url;
    document.body.appendChild(ov); document.documentElement.style.overflow = 'hidden';
    ov.querySelector('.bk').addEventListener('click', () => { if (history.state && history.state.cfCatalog) history.back(); else close(); });
    try { history.pushState({ cfCatalog: 1 }, ''); } catch (_) {}
  };
  addEventListener('popstate', close);
  addEventListener('message', (e) => {
    const d = e.data; if (!ov || e.origin !== location.origin || !d || !d.cfCatalog) return;
    if (d.type === 'pages') ov.querySelector('.ct').textContent = d.cur + ' / ' + d.total;
    if (d.type === 'error') ov.classList.add('err');
  });
  document.addEventListener('click', (e) => {
    const a = e.target.closest && e.target.closest('a.car-catalog, a.sv-cat');
    if (!a || !OK.test(a.href) || location.protocol === 'about:') return;
    e.preventDefault(); open(a.href);
  }, true);
})();
'''


def build_customer_html(*, preview=False, **v):
    soup = BeautifulSoup((ROOT / 'compare-v2.html').read_text(), 'html.parser')
    def put(selector, value, scope=None):
        node = (scope or soup).select_one(selector)
        if node is not None:
            node.string = str(value)
    def fragment(node, markup):
        node.clear()
        node.append(BeautifulSoup(markup, 'html.parser'))
    logo = 'data:image/png;base64,' + base64.b64encode((ROOT / 'carfreeoh-logo-web.png').read_bytes()).decode()
    for img in soup.select('img'):
        img['src'] = logo
    soup.select_one('link[rel="stylesheet"]').decompose()
    style = soup.new_tag('style')
    style.string = (ROOT / 'compare-v2.css').read_text()
    soup.head.append(style)
    fab_style = soup.new_tag('style', attrs={'id': 'fab-style'})
    fab_style.string = FAB_CSS
    soup.head.append(fab_style)
    soup.select_one('script[src]').decompose()
    script = soup.new_tag('script')
    script.string = (ROOT / 'compare-v2.js').read_text()
    soup.body.append(script)
    name = str(v['customer_name'] or '고객')
    if not name.endswith('님'):
        name += '님'
    fin_word = '리스' if v['finance_mode'] == 'lease' else '렌트'
    try:
        _months = int(v.get('months') or 0)
    except Exception:
        _months = 0
    put('.eyebrow', f'{_months}개월 총비용 비교' if _months else '총비용 비교')
    title = soup.select_one('.intro h1')
    fragment(title, '')
    # 이름만 칩으로 강조(개인화 신호), 문장은 그대로 읽히게. 움직임은 제목 전체가 한 번 떠오르는 것뿐
    # 줄 단위 마스크 리빌: 줄마다 보이지 않는 틀 안에서 아래→위로 올라온다(글자 단위는 읽기 어려워 쓰지 않음)
    line1 = BeautifulSoup(f'<span class="ln"><span><span class="name-chip">{esc_name(name)}</span>을 위해</span></span>', 'html.parser')
    line2 = BeautifulSoup(f'<span class="ln"><span><em>할부와 {fin_word}를 비교했어요.</em></span></span>', 'html.parser')
    title.append(line1); title.append(line2)
    title['class'] = title.get('class', []) + ['title-lines']
    intro_p = soup.select_one('.intro p')
    if intro_p is not None:
        intro_p.decompose()
    brand, model, spec, trim = split_car_name(v['car_name'])
    options = split_options(v['car_option'])
    summary = soup.select_one('.car-summary')
    esc = lambda t: (str(t).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;'))
    photo = str(v.get('car_image') or '')
    parts = []
    if photo.startswith(('https://', 'data:image/')):
        parts.append(f'<div class="car-photo"><img src="{esc(photo)}" alt="{esc(model or v["car_name"])} 대표 사진" onerror="this.closest(\'.car-summary\').classList.remove(\'has-photo\');this.parentNode.remove()"></div>')
    parts.append('<div class="car-id">' + (f'<small>{esc(brand)}</small>' if brand else '') +
                 f'<b>{esc(model or v["car_name"])}</b>' + (f'<em>{esc(trim)}</em>' if trim else '') + '</div>')
    if spec:
        parts.append(f'<span>{esc(" · ".join(spec_groups(spec)))}</span>')
    if options:
        parts.append('<div class="car-opts">' + ''.join(f'<i>{esc(o)}</i>' for o in options) + '</div>')
    parts.append('<strong></strong>')
    catalog = clean_catalog_url(v.get('catalog_url'))
    if catalog:
        parts.append(f'<a class="car-catalog" href="{esc(catalog)}" target="_blank" rel="noopener">카탈로그 보기 <span>↗</span></a>')
    fragment(summary, ''.join(parts))
    if len(parts) and photo.startswith(('https://', 'data:image/')):
        summary['class'] = summary.get('class', []) + ['has-photo']
    price = _won(v['finance_car_price'])
    if v['installment_car_price'] != v['finance_car_price']:
        price = f"할부 {_won(v['installment_car_price'])} · {'리스' if v['finance_mode']=='lease' else '렌트'} {price}"
    put('.car-summary strong', price)
    first_fact = soup.select_one('#common .facts small')
    if first_fact is not None:
        first_fact.string = '트림'
    for node, value in zip(soup.select('#common .facts b'), [trim or '-', f"{v['months']}개월", v['mileage'], f"{v.get('fuel_text','')} · {v.get('cc_raw_text','')}"]):
        node.string = str(value)
    for node, value in zip(soup.select('#installment .facts b'), ['예' if v.get('is_corporate') else '아니요', (_won(v.get('prepaid_input', v['installment_prepaid'])) + ' (취등록세 포함)' if v.get('prepaid_incl_tax') else _won(v['installment_prepaid'])), f"{v['installment_rate']:g}%", _won(v.get('insurance_annual', v['total_ins']*12/v['months'])), f"{v['installment_resale_pct']:g}%", f"{v['rent_resale_pct']:g}%"]):
        node.string = str(value)
    _mark_rate_tables(soup, v)
    lease = v['finance_mode'] == 'lease'
    finance_name = '리스' if lease else '장기렌트'
    months = v['months']
    # These totals match the original calculator, including its integer rounding.
    inst_take = v['installment_prepaid'] + v['inst_monthly_pay']*months + v['installment_interest'] + v['reg_tax'] + v['total_tax'] + v['total_ins']
    fin_ret = v['rent_monthly_pay']*months + v['rent_deposit'] + (v['total_ins'] + (0 if v['lease_tax_included'] else v['total_tax']) if lease else 0)
    inst_ret = inst_take - v['car_sell_value']
    fin_take = fin_ret + v['rent_takeover_price'] + v['rent_takeover_tax']
    for section_id, inst, fin in [('return',inst_ret,fin_ret),('takeover',inst_take,fin_take)]:
        section = soup.select_one('#'+section_id)
        values = {
            '선납금': (_won(v['installment_prepaid']),_won(v['rent_deposit'])),
            '월 납입금선납금 제외': (_won(v['inst_monthly_pay']),_won(v['rent_monthly_pay'])),
            '할부이자': (_won(v['installment_interest']),'—'),
            '만기 차량 매각': ('−'+_won(v['car_sell_value']),'—'),
            '만기 인수금': ('—',_won(v['rent_takeover_price'])),
            '인수 시 취등록세': ('—',_won(v['rent_takeover_tax'])),
            '월 평균 환산': (_won(inst/months),_won(fin/months)),
            '총 투입 비용': (_won(inst),_won(fin)),
        }
        for row in section.select('.compare-rows > .row:not(.headings)'):
            key = row.select_one('span').get_text()
            for node, value in zip(row.select('b'), values[key]):
                node.string = value
        for node, value in zip(section.select('.bundle-values b'), [v['reg_tax'],v['total_tax'],v['total_ins']]):
            node.string = _won(value)
        if lease:
            put('.headings span:last-child','리스',section)
            bundle = section.select_one('.bundle-included')
            bundle['class'] = ['bundle-values']
            bundle.clear()
            for value in ['월 리스료 포함','월 리스료 포함' if v['lease_tax_included'] else _won(v['total_tax']),_won(v['total_ins'])]:
                b = soup.new_tag('b'); b.string = value; bundle.append(b)
            put('.calc-explain', '할부는 월 납입금에 이자·세금·보험료를 더했어요.' + (' 만기 차량 매각 예상액을 뺐어요.' if section_id=='return' else '') + ' 리스는 월 납입금과 별도 보험료·자동차세를 반영했어요.' + (' 만기 인수금과 인수 시 취등록세를 합쳤어요.' if section_id=='takeover' else ''),section)
            if section_id=='takeover':
                put('.head p','리스 인수금과 인수 시 세금까지 반영했어요.',section)
        for node,value in zip(section.select('.amounts b'),[inst,fin]):
            node.string = _won(value)
        put('.amounts div:last-child span',finance_name,section)
        diff = section.select_one('.difference'); diff.clear()
        if inst == fin:
            diff.string = '두 방식의 총 투입 비용이 같아요.'
        else:
            diff.append(('할부' if inst<fin else finance_name)+'가 ')
            strong=soup.new_tag('strong'); strong.string=_won(abs(inst-fin)); diff.append(strong); diff.append(' 적게 들어요.')
    if lease:
        put('#installment .facts div:last-child small','리스 잔존가치')
    # Keep the reference cards verbatim; the existing lease option uses its own
    # checklist in the same reference card markup, never the rent checklist.
    guide=soup.select_one('#guide')
    cards=guide.select('article')
    lease_card=deepcopy(cards[1])
    put('.tag','일반 번호판으로 이용하기',lease_card)
    put('h3','리스가 잘 맞는 경우',lease_card)
    put('p','일반 번호판과 개인 보험요율을 유지하고 싶을 때.',lease_card)
    for node,text in zip(lease_card.select('ul:not(.cautions) li'),['취등록세 초기 목돈 지출이 부담스러움','하·허·호 대신 일반 번호판을 원함','렌트보다 자차와 유사한 만족감을 원함']): node.string=text
    for node,text in zip(lease_card.select('.cautions li'),['개인 보험요율을 유지해요.','보험은 직접 가입하고 사고도 직접 처리해요.','자동차세 포함 여부는 견적 조건을 확인해요.','리스도 대출한도에 영향을 줄 수 있어요.']): node.string=text
    put('.match','일반 번호판을 원하고 개인 보험요율을 유지하고 싶다면 리스가 맞을 수 있어요.',lease_card)
    guide.append(lease_card)
    visible=v['visible_sections']
    for method,card in zip(['installment','rent','lease'],[cards[0],cards[1],lease_card]):
        if not visible.get('guide_'+method,True): card.decompose()
    methods=[m for m in ['installment','rent','lease'] if visible.get('compare_'+m,True)]
    table=soup.select_one('#methods .methods')
    lease_values=['일반','대출한도 영향','리스사 명의','보험 별도','조건 선택','직접 가입·처리','수리비·감가','O','O','O','납입기간 내','인수·반납 선택']
    for index,row in enumerate(table.select('.row')):
        cells=row.find_all(recursive=False)
        extra=soup.new_tag('span' if index==0 else 'b'); extra.string='리스' if index==0 else lease_values[index-1]
        all_cells={'installment':deepcopy(cells[1]),'rent':deepcopy(cells[2]),'lease':extra}
        cells[1].decompose();cells[2].decompose()
        for method in methods: row.append(all_cells[method])
        row['style']=f'grid-template-columns:34% repeat({max(1,len(methods))},minmax(0,1fr))'
    labels={'installment':'할부','rent':'렌트','lease':'리스'}
    put('#methods h2', '와 '.join(labels[m] for m in methods)+', 무엇이 달라요?')
    mapping={'intro':'intro','common':'common','installment':'installment_condition','rates':'rate_table','methods':'compare','guide':'guide'}
    def hide(section_id):
        node = soup.select_one('#'+section_id)
        if node is None:
            return
        if preview and section_id in SECTION_LABELS:
            # 미리보기에서는 끈 섹션을 한 줄짜리 접힌 띠로 남겨 바로 다시 켤 수 있게. 고객 링크·PDF에서는 완전히 빠진다
            band = BeautifulSoup(f'<section class="section pv-off" id="{section_id}"><b>{SECTION_LABELS[section_id]}</b><small>고객에게 안 보여요</small></section>', 'html.parser')
            node.replace_with(band)
        else:
            node.decompose()
    for section_id,key in mapping.items():
        if not visible.get(key,True): hide(section_id)
    for section_id in ['return','takeover']:
        if not visible.get('summary',True) or not visible.get('summary_'+section_id,True): hide(section_id)
    if not visible.get('outro',True): soup.select_one('.outro').decompose()
    settings = presentation_settings(v)
    outro = soup.select_one('.outro')
    if outro:
        outro['id'] = 'outro'
        contact = outro.select_one('.contact-link')
        digits = re.sub(r'[^0-9]', '', settings['contact_phone'])
        if digits:
            contact['href'] = 'tel:' + ('+' if settings['contact_phone'].strip().startswith('+') else '') + digits
            put('b', (settings['contact_name'].strip() or '담당자') + '에게 물어보기', contact)
            put('small', settings['contact_phone'], contact)
            fab = soup.new_tag('a', attrs={'class': 'fab-contact', 'href': contact['href']})
            fab.append(BeautifulSoup('<span class="fab-dot"></span><b></b><strong>전화하기</strong>', 'html.parser'))
            fab.b.string = (settings['contact_name'].strip() or '담당자') + '에게 물어보기'
            soup.select_one('.app').append(fab)
        else:
            contact.decompose()
    main = soup.select_one('main')
    step_number = 0
    for key in settings['section_order']:
        section = main.select_one('#' + key)
        if section:
            main.append(section.extract())
            step = section.select_one('.step')
            if step:
                step_number += 1
                step.string = f'{step_number:02d}'
    if str(v.get('view_mode') or '') == 'quick':
        _apply_quick_view(soup, name, fin_word, _months, main)
    elif str(v.get('view_mode') or '') == 'site':
        _apply_site_view(soup, v, name, fin_word, _months, main)
    if preview:
        frame_style = soup.new_tag('style')
        frame_style.string = '.app{border:8px solid #243541;border-radius:38px;overflow:hidden;box-shadow:0 18px 45px #142c4930;margin:16px auto;max-width:430px}.brand{padding-top:28px;position:relative}.brand:before{content:"";position:absolute;top:8px;left:50%;transform:translateX(-50%);width:66px;height:5px;border-radius:10px;background:#243541}body{background:transparent!important}'
        soup.head.append(frame_style)
    if preview:
        _op = soup.select_one('#comparisonOpening')
        if _op is not None:
            _op.decompose()
        # 미리보기: 조건을 바꿔 다시 그려져도 보던 위치 그대로. 다시 그릴 때마다 움직임은 끈다.
        keep = soup.new_tag('script')
        keep.string = '''window.__svPreview = true; window.__noMotion = true; try { if (!window.parent.__cfMotionSeen) { window.parent.__cfMotionSeen = 1; window.__noMotion = false; } } catch (_) {}
          if (window.__noMotion) document.documentElement.classList.add('no-motion'); (() => { let P; try { P = window.parent; P.__cfPrevScroll = P.__cfPrevScroll || 0; } catch (_) { return; }
          const restore = () => window.scrollTo(0, P.__cfPrevScroll || 0);
          document.addEventListener('DOMContentLoaded', restore); window.addEventListener('load', () => { restore(); setTimeout(restore, 60);
            let t; window.addEventListener('scroll', () => { clearTimeout(t); t = setTimeout(() => { P.__cfPrevScroll = window.scrollY; }, 80); }, { passive: true }); }); })();'''
        soup.head.insert(0, keep)
        # 미리보기에서 섹션을 잡고 끌어 순서 바꾸기 → 왼쪽 '고객 화면 구성' 목록에 그대로 반영
        dnd_css = soup.new_tag('style')
        dnd_css.string = '.pv-grip{position:absolute;top:10px;right:10px;z-index:5;width:28px;height:28px;border-radius:8px;display:grid;place-items:center;background:#eef3fc;color:#5a6c93;font-size:15px;letter-spacing:-3px;cursor:grab;opacity:.55;transition:opacity .15s}.pv-drag .section{position:relative}.pv-drag .section[id]:not(#intro):hover .pv-grip{opacity:1}.pv-drag .section.pv-moving{opacity:.45}.pv-drag .section.pv-over{box-shadow:0 -3px 0 #2563eb}.pv-sw{position:absolute;top:12px;right:46px;z-index:5;width:36px;height:22px;border-radius:99px;border:0;padding:0;background:#2563eb;cursor:pointer;opacity:.55;transition:opacity .15s,background .2s}.pv-sw:after{content:"";position:absolute;top:3px;left:17px;width:16px;height:16px;border-radius:50%;background:#fff;box-shadow:0 1px 3px rgba(0,0,0,.25);transition:left .2s cubic-bezier(.2,.8,.2,1)}.pv-sw.off{background:#c3ccdb}.pv-sw.off:after{left:3px}.pv-drag .section[id]:not(#intro):hover .pv-sw{opacity:1}.section.pv-off{display:flex;align-items:center;gap:8px;min-height:46px;padding:12px 90px 12px 17px;background:transparent;border:1.5px dashed #c9d3e4;box-shadow:none}.section.pv-off b{font-size:14px;color:#8a97b2;text-decoration:line-through}.section.pv-off small{font-size:11px;color:#a3aec4}.section.pv-off .pv-sw,.section.pv-off .pv-grip{opacity:1;top:12px}.pv-replay{position:absolute;top:12px;right:12px;z-index:6;border:1px solid rgba(255,255,255,.3);background:rgba(255,255,255,.12);color:#dbe5fb;font:inherit;font-size:11px;font-weight:800;border-radius:99px;padding:5px 10px;cursor:pointer}.intro{position:relative}'
        soup.head.append(dnd_css)
        dnd = soup.new_tag('script')
        dnd.string = '''window.addEventListener('load', () => { try {
          const main = document.querySelector('.section[id]').parentElement; document.body.classList.add('pv-drag');
          const secs = () => [...main.querySelectorAll(':scope > .section[id]:not(#intro)')];
          let dragEl = null;
          secs().forEach(sec => {
            const g = document.createElement('div'); g.className = 'pv-grip'; g.textContent = '⠿'; g.title = '잡고 끌어서 순서 바꾸기'; sec.appendChild(g);
            // 켜고 끄기: 왼쪽 '고객 화면 구성' 목록의 같은 스위치를 대신 눌러 준다(저장·기억 방식이 같아짐)
            if (sec.id !== 'outro') { const sw = document.createElement('button'); const off = sec.classList.contains('pv-off');
              sw.className = 'pv-sw' + (off ? ' off' : ''); sw.title = off ? '고객에게 보이기' : '고객에게 숨기기';
              sw.addEventListener('click', e => { e.stopPropagation(); const f = sorter(); if (!f) return;
                const btn = f.contentWindow.document.querySelector('li[data-key="' + sec.id + '"] .sw'); if (btn) { sw.classList.toggle('off'); btn.click(); } });
              sec.appendChild(sw); }
            g.addEventListener('mousedown', () => { sec.draggable = true; });
            sec.addEventListener('dragstart', e => { dragEl = sec; sec.classList.add('pv-moving'); e.dataTransfer.effectAllowed = 'move'; e.dataTransfer.setData('text/plain', sec.id); });
            sec.addEventListener('dragend', () => { sec.draggable = false; sec.classList.remove('pv-moving'); secs().forEach(x => x.classList.remove('pv-over')); });
            sec.addEventListener('dragover', e => { if (!dragEl || dragEl === sec) return; e.preventDefault(); secs().forEach(x => x.classList.toggle('pv-over', x === sec)); });
            sec.addEventListener('drop', e => { e.preventDefault(); if (!dragEl || dragEl === sec) return;
              const list = secs(); const from = list.indexOf(dragEl), to = list.indexOf(sec);
              main.insertBefore(dragEl, from < to ? sec.nextSibling : sec); sync(); });
          });
          function sorter() { return [...parent.document.querySelectorAll('iframe')].find(f => { try { return f.contentDocument.getElementById('list'); } catch (_) { return false; } }); }
          const intro = document.getElementById('intro');
          if (intro) { const r = document.createElement('button'); r.className = 'pv-replay'; r.textContent = '▶ 모션 다시 보기';
            r.addEventListener('click', () => { try { parent.__cfMotionSeen = 0; parent.__cfPrevScroll = 0; } catch (_) {} location.reload(); }); intro.appendChild(r); }
          function sync() {
            const order = secs().map(x => x.id);
            const frame = sorter();
            if (!frame) return; const w = frame.contentWindow, ul = w.document.getElementById('list');
            const lis = [...ul.children]; const movable = lis.filter(li => order.includes(li.dataset.key));
            const sorted = order.map(k => movable.find(li => li.dataset.key === k)).filter(Boolean);
            let i = 0; const next = lis.map(li => order.includes(li.dataset.key) ? sorted[i++] : li);
            next.forEach(li => ul.appendChild(li)); if (w.renumber) w.renumber(); if (w.emit) w.emit();
          }
        } catch (_) {} });'''
        soup.body.append(dnd)
    if not preview:
        resize = soup.new_tag('script')
        float_js = soup.new_tag('script')
        float_js.string = '''(() => { try {
          const fab = document.querySelector('.fab-contact'); if (!fab) return;
          const pdoc = window.parent.document; pdoc.querySelectorAll('.caprio-fab-contact').forEach(n => n.remove());
          const style = pdoc.createElement('style'); style.className = 'caprio-fab-contact';
          style.textContent = document.getElementById('fab-style').textContent.replaceAll('.fab-contact', '.caprio-fab');
          const clone = fab.cloneNode(true); clone.className = 'caprio-fab caprio-fab-contact';
          pdoc.head.appendChild(style); pdoc.body.appendChild(clone); fab.remove();
          clone.classList.add('fixed', 'pre');
          const pw = window.parent; let docked = false;
          // ① 지연 등장: 첫 화면(제목)을 지나 비교 내용을 읽기 시작하면 아래에서 올라온다
          const hero = document.getElementById('intro');
          if (hero) new IntersectionObserver(es => { if (!es[0].isIntersecting) clone.classList.remove('pre'); }, { threshold: 0 }).observe(hero);
          else clone.classList.remove('pre');
          // ② 스크롤 반응: 내리는 동안은 살짝 작게(표를 덜 가리게), 올리면 원래대로
          if (pw.__cfFabScroll) pdoc.removeEventListener('scroll', pw.__cfFabScroll, true);
          let last = 0;
          pw.__cfFabScroll = e => { const t = e.target, y = t === pdoc ? pw.scrollY : t.scrollTop;
            if (Math.abs(y - last) < 6) return;
            clone.classList.toggle('slim', y > last && !docked); last = y; };
          pdoc.addEventListener('scroll', pw.__cfFabScroll, { capture: true, passive: true });
          // ③ 결론 구간 1회 강조: '얼마 덜 드는지' 숫자가 다 올라간 순간 빛 테두리가 한 번 퍼진다(피크엔드)
          const peakAt = document.querySelector('.reveal-result');
          if (peakAt) new IntersectionObserver((es, ob) => { if (!es[0].isIntersecting) return; ob.disconnect();
            setTimeout(() => { if (docked) return; clone.classList.remove('pre', 'slim'); clone.classList.add('peak'); setTimeout(() => clone.classList.remove('peak'), 2800); }, 900);
          }, { threshold: .6 }).observe(peakAt);
          const inline = document.querySelector('.outro .contact-link');
          // 끝까지 내리면 떠 있던 버튼이 마지막 칸의 버튼 자리로 내려앉듯 합쳐진다(도킹)
          if (inline) {
            new IntersectionObserver(es => { const on = es[0].isIntersecting;
              if (on === docked) return; docked = on;
              if (on) {
                const f = window.frameElement.getBoundingClientRect(), t = inline.getBoundingClientRect(), c = clone.getBoundingClientRect();
                const dy = (f.top + t.top) - c.top, dx = (f.left + t.left + t.width / 2) - (c.left + c.width / 2);
                clone.style.transform = `translate(calc(-50% + ${dx}px), ${dy}px)`; clone.style.width = t.width + 'px';
                clone.classList.add('docking'); clone.classList.remove('slim', 'pre');
                setTimeout(() => { if (docked) { clone.classList.add('hide'); inline.classList.add('docked'); } }, 380);
              } else {
                clone.classList.remove('hide', 'docking'); clone.style.transform = ''; clone.style.width = ''; inline.classList.remove('docked');
              }
            }, { threshold: 0.9 }).observe(inline); }
        } catch (_) {} })();'''
        soup.body.append(float_js)
        # .app 의 min-height:100vh 가 프레임 높이를 따라 커져서 높이가 끝없이 늘던 문제를 막는다.
        resize.string = '''(() => { const app = document.querySelector('.app'); if (app) app.style.minHeight = '0'; const resize = () => { try {
          const frame = window.frameElement;
          const height = Math.ceil(document.querySelector('.app').getBoundingClientRect().height + 2);
          if (frame && frame.style.height !== height + 'px') frame.style.height = height + 'px';
        } catch (_) {} }; new ResizeObserver(resize).observe(document.querySelector('.app')); resize(); })();'''
        soup.body.append(resize)
    # 항목별 (i)·바꿔보기에 쓰는 원래 값 (공식은 app.py와 같음)
    import json as _json
    price_i = int(v['installment_car_price'] or v['car_price'])
    plain_sell = int(price_i * (v['installment_resale_pct'] / 100))
    ins_default, ins_pct = default_insurance(price_i, v['car_name'])
    calc_data = {
        'price': price_i, 'prepaid': int(v['installment_prepaid']), 'prepaidInput': int(v.get('prepaid_input', v['installment_prepaid'])), 'prepaidInclTax': bool(v.get('prepaid_incl_tax')), 'rate': float(v['installment_rate']),
        'ins': int(v.get('insurance_annual', round(v['total_ins'] * 12 / months))), 'resale': float(v['installment_resale_pct']),
        'months': int(months), 'corp': 0.9 if plain_sell and v['car_sell_value'] < plain_sell else 1.0,
        'regTax': int(v['reg_tax']), 'totalTax': int(v['total_tax']), 'taxAnnual': int(round(v['total_tax'] * 12 / months, -2)),
        'rentMonthly': int(v['rent_monthly_pay']), 'rentDeposit': int(v['rent_deposit']), 'lease': bool(lease),
        'taxIncluded': bool(v['lease_tax_included']), 'takeoverPrice': int(v['rent_takeover_price']), 'takeoverTax': int(v['rent_takeover_tax']),
        'cc': (str(v.get('cc_raw_text') or '').strip() + 'cc') if str(v.get('cc_raw_text') or '').strip().isdigit() else '',
        'finWord': '리스' if lease else '렌트', 'finName': finance_name, 'insDefault': ins_default, 'insPct': ins_pct,
    }
    for key in ('rate', 'resale'):
        if float(calc_data[key]).is_integer():
            calc_data[key] = int(calc_data[key])
    sheet_style = soup.new_tag('style', attrs={'id': 'sheet-style'})
    sheet_style.string = SHEET_CSS
    soup.head.append(sheet_style)
    calc_script = soup.new_tag('script')
    calc_script.string = 'window.CALC=' + _json.dumps(calc_data, ensure_ascii=False) + ';\n' + (ROOT / 'info-calc.js').read_text()
    soup.body.append(calc_script)
    # 설명 문장은 본문에서 빼고 제목 옆 (i)로 모은다
    for index, section in enumerate(soup.select('main section.section')):
        head = section.select_one('.head')
        title = head.select_one('h2') if head else None
        if title is None:
            continue
        texts = []
        for node in ([head.select_one('p')] + section.select('.calc-explain, .note, .footnote')):
            if node is not None:
                text = node.get_text(' ', strip=True)
                if text:
                    texts.append(text)
                node.decompose()
        for label in section.select('.table-title'):
            label.decompose()
        if not texts or section.get('id') in ('return', 'takeover'):
            continue
    outro = soup.select_one('.outro')
    foot = outro.select_one('.footnote') if outro is not None else None
    outro_title = outro.select_one('h2') if outro is not None else None
    if foot is not None:
        foot.decompose()
    if soup.select_one('a.car-catalog, a.sv-cat') is not None and soup.body is not None:
        cv = soup.new_tag('script'); cv.string = CATALOG_VIEW_JS; soup.body.append(cv)
    return str(soup)

QUICK_CSS = """
.quick{background:linear-gradient(160deg,#eef4ff 0%,#fff 62%);border:1px solid #d9e3f7;border-radius:22px;padding:20px 18px 18px;margin:14px 0;box-shadow:0 10px 28px #1543a714}
.quick .q-tabs{display:inline-flex;background:#e3eafa;border-radius:99px;padding:3px;margin-bottom:16px}
.quick .q-tabs button{border:0;background:transparent;border-radius:99px;padding:7px 14px;font:800 12px/1 inherit;color:#4b5f8f;cursor:pointer;font-family:inherit}
.quick .q-tabs button.on{background:#fff;color:#0a245d;box-shadow:0 1px 4px #0a245d22}
.quick .q-head{font-size:23px;line-height:1.35;letter-spacing:-.05em;font-weight:850;color:#0a245d;margin:0 0 4px}
.quick .q-head em{font-style:normal;color:#0043d3}
.quick .q-sub{font-size:12.5px;color:#5a6c93;margin:0 0 18px}
.quick .q-bar{margin:0 0 12px}
.quick .q-bar div{display:flex;justify-content:space-between;align-items:baseline;font-size:13px;font-weight:800;color:#26407a;margin-bottom:6px}
.quick .q-bar div b{font-size:16px;color:#0a245d;letter-spacing:-.03em}
.quick .q-track{height:12px;border-radius:99px;background:#e6ecf7;overflow:hidden}
.quick .q-fill{height:100%;width:0;border-radius:99px;background:#9db6ec;transition:width .9s cubic-bezier(.2,.8,.2,1)}
.quick .q-bar.win .q-fill{background:linear-gradient(90deg,#1543a7,#3d7bff)}
.quick .q-bar.win div b{color:#0043d3}
.quick .q-month{display:flex;gap:8px;flex-wrap:wrap;margin-top:16px;padding-top:14px;border-top:1px dashed #cdd8ee;font-size:12px;color:#4b5f8f;font-weight:700}
.quick .q-month span{background:#fff;border:1px solid #dbe4f5;border-radius:99px;padding:6px 10px}
.quick .q-month span b{color:#0a245d}
.why{margin:14px 0;border-radius:18px;background:#fff;border:1px solid var(--line)}
.why>summary{list-style:none;cursor:pointer;padding:17px 18px;font-size:14px;font-weight:850;color:#0a245d;display:flex;justify-content:space-between;align-items:center}
.why>summary::-webkit-details-marker{display:none}
.why>summary span{font-size:11.5px;font-weight:700;color:#5a6c93;margin-left:auto}
.why>summary:after{content:'⌄';color:#5f79b3;margin-left:8px}
.why[open]>summary:after{transform:rotate(180deg)}
.why>.section{margin:0 10px 10px;box-shadow:none}
.q-flip{margin:14px 0;position:relative}
.q-flip .q-inner{position:relative}
.q-flip .q-face{margin:0;position:relative}
.q-flip .q-back{display:none;background:#fff;border:1px solid #d9e3f7;border-radius:22px;padding:20px 16px 16px;box-shadow:0 10px 28px #1543a714}
.q-flip.flipped .q-front{display:none}
.q-flip.flipped .q-back{display:block}
.q-flip .q-inner.turn-out{transform:perspective(1600px) rotateY(90deg);transition:transform .28s cubic-bezier(.5,0,.9,.5)}
.q-flip .q-inner.turn-in{transform:perspective(1600px) rotateY(-90deg)}
.q-flip .q-inner.turn-in.go{transform:perspective(1600px) rotateY(0deg);transition:transform .34s cubic-bezier(.1,.5,.3,1)}
.q-flip .quick{margin:0}
.q-deck{position:relative}
.q-deck:after{content:"";position:absolute;left:14px;right:14px;bottom:-7px;height:20px;border-radius:0 0 20px 20px;background:#e9effb;border:1px solid #d9e3f7;border-top:0;z-index:-1}
.q-cta{margin-top:18px;width:100%;border:0;border-radius:14px;height:50px;background:#0a245d;color:#fff;font:850 14.5px/1 inherit;font-family:inherit;letter-spacing:-.02em;display:flex;align-items:center;justify-content:center;gap:8px;cursor:pointer;box-shadow:0 8px 18px #0a245d33;transition:transform .15s}
.q-cta:active{transform:scale(.98)}
.q-cta i{font-style:normal;display:inline-block;transition:transform .4s}
.q-cta:hover i{transform:rotate(180deg)}
.q-cta small{font-size:11.5px;font-weight:700;opacity:.7}
.q-corner{position:absolute;right:0;bottom:0;width:34px;height:34px;border-radius:0 0 22px 0;background:linear-gradient(315deg,#dfe8fb 50%,transparent 50%);pointer-events:none}
.q-back-head{display:flex;align-items:baseline;justify-content:space-between;gap:8px;margin:0 2px 12px}
.q-back-head b{font-size:16px;font-weight:850;color:#0a245d;letter-spacing:-.04em}
.q-back-head span{font-size:11.5px;color:#5a6c93;font-weight:700}
.q-back .compare-rows{margin:0}
.q-back .calc-explain{font-size:11.5px;color:#5a6c93;margin:10px 2px 0;line-height:1.55}
.q-back .q-cta{background:#eef3fc;color:#0a245d;box-shadow:none}
.q-flip.peek .q-inner{animation:qPeek 1.1s cubic-bezier(.3,.1,.2,1) .2s 1}
@keyframes qPeek{0%,100%{transform:none}45%{transform:perspective(1600px) rotateY(-16deg)}}
.q-src{display:none}
.q-try{margin:12px auto 0;display:flex;align-items:center;justify-content:center;gap:5px;border:0;background:none;padding:4px 6px;font:800 12.5px/1.2 inherit;font-family:inherit;color:#1543a7;text-decoration:underline;text-underline-offset:3px;cursor:pointer}
.q-back .q-try-btn{margin-top:14px;width:100%;border:1px solid #cfdcf5;border-radius:12px;height:44px;background:#fff;color:#1543a7;font:850 13.5px/1 inherit;font-family:inherit;cursor:pointer}
.q-flip .custom-flag{margin:0 0 12px}
@media (prefers-reduced-motion:reduce){.q-flip .q-inner{transition:none!important;transform:none!important}.q-flip.peek .q-inner{animation:none}}
"""

QUICK_JS = r"""(() => {
  const box = document.getElementById('quick'); if (!box) return;
  const read = (id) => { const sec = document.getElementById(id); if (!sec) return null;
    const amounts = [...sec.querySelectorAll('.amounts b')].map(b => parseInt(b.textContent.replace(/[^0-9]/g, ''), 10) || 0);
    const names = [...sec.querySelectorAll('.amounts span')].map(s => s.textContent.trim());
    let month = [0, 0];
    for (const row of sec.querySelectorAll('.row')) { const t = row.querySelector('span'); if (t && t.textContent.includes('월 평균')) month = [...row.querySelectorAll('b')].map(b => parseInt(b.textContent.replace(/[^0-9]/g, ''), 10) || 0); }
    return amounts.length === 2 ? { a: amounts, n: names, m: month } : null; };
  const man = (n) => Math.round(n / 10000).toLocaleString('ko-KR') + '만 원';
  const manDec = (n) => { const x = Math.round(n / 1000) / 10; return (Number.isInteger(x) ? x : x.toFixed(1)) + '만 원'; };
  const short = (s) => s.replace('일반 ', '').replace('장기', '');
  let mode = box.dataset.mode;
  const draw = () => {
    const d = read(mode); if (!d) return;
    const [inst, fin] = d.a; const win = inst <= fin ? 0 : 1; const diff = Math.abs(inst - fin);
    const names = d.n.map(short);
    box.querySelector('.q-head').innerHTML = diff < 10000 ? '두 방식이 <em>거의 같아요</em>'
      : `<em>${names[win]}</em>가 약 ${man(diff)} 덜 들어요`;
    box.querySelector('.q-sub').textContent = `${box.dataset.months}개월 타고 ${mode === 'return' ? '반납할' : '인수할'} 때 총비용 기준이에요.`;
    const max = Math.max(inst, fin) || 1;
    box.querySelectorAll('.q-bar').forEach((bar, i) => {
      bar.classList.toggle('win', i === win && diff >= 10000);
      bar.querySelector('span').textContent = names[i]; bar.querySelector('b').textContent = man(d.a[i]);
      requestAnimationFrame(() => { bar.querySelector('.q-fill').style.width = Math.max(8, d.a[i] / max * 100) + '%'; });
    });
    const m = box.querySelector('.q-month');
    m.innerHTML = '<span>한 달로 치면</span>' + d.m.map((x, i) => `<span>${names[i]} <b>${manDec(x)}</b></span>`).join('');
    // 뒷면: 기존 비교표 그대로
    const sec = document.getElementById(mode); const back = document.getElementById('quick-back-body');
    if (sec && back) {
      const h = sec.querySelector('.head h2'); document.getElementById('quick-back-title').textContent = h ? h.textContent : '';
      back.innerHTML = '';
      for (const sel of ['.compare-rows', '.calc-explain']) { const el = sec.querySelector(sel); if (el) back.appendChild(el.cloneNode(true)); }
    }
  };
  const flip = document.getElementById('quick-flip');
  if (flip) {
    const inner = flip.querySelector('.q-inner');
    const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
    // 반쯤 돌려 숨기고 → 면을 바꾸고 → 나머지 반을 돌린다. 끝나면 3D 상태가 남지 않는다
    const turn = (toBack) => {
      flip.classList.remove('peek');
      if (reduced) { flip.classList.toggle('flipped', toBack); return; }
      inner.classList.add('turn-out');
      setTimeout(() => {
        inner.classList.remove('turn-out'); flip.classList.toggle('flipped', toBack); inner.classList.add('turn-in');
        void inner.offsetWidth; inner.classList.add('go');
        setTimeout(() => { inner.classList.remove('turn-in', 'go'); }, 360);
        const r = flip.getBoundingClientRect(); if (r.top < 0) flip.scrollIntoView({ behavior: 'smooth', block: 'start' });
      }, 280);
    };
    flip.querySelectorAll('[data-flip]').forEach(b => b.addEventListener('click', () => turn(b.dataset.flip === 'back')));
    inner.addEventListener('animationend', () => flip.classList.remove('peek'));
    // 처음 보일 때 한 번 살짝 들려서 '뒤집을 수 있는 카드'라는 걸 알려 준다
    new IntersectionObserver((es, ob) => { if (!es[0].isIntersecting) return; ob.disconnect();
      setTimeout(() => { if (!flip.classList.contains('flipped')) flip.classList.add('peek'); }, 1200); }, { threshold: .7 }).observe(flip);
  }
  box.querySelectorAll('.q-tabs button').forEach(b => b.addEventListener('click', () => {
    mode = b.dataset.mode; box.querySelectorAll('.q-tabs button').forEach(x => x.classList.toggle('on', x === b)); draw(); }));
  for (const id of ['return', 'takeover']) { const sec = document.getElementById(id);
    if (sec) new MutationObserver(draw).observe(sec, { subtree: true, childList: true, characterData: true }); }
  draw();
})();"""


def _apply_quick_view(soup, name, fin_word, months, main):
    """바쁜 고객용: 결과부터. 결과 카드 → 차량 → (접힌) 계산 과정 → 비용 외 차이·가이드·담당자."""
    title = soup.select_one('.intro h1')
    if title is not None:
        title.clear()
        title.append(BeautifulSoup(f'<span class="ln"><span><span class="name-chip">{esc_name(name)}</span>,</span></span>'
                                   f'<span class="ln"><span><em>결과부터 보여드릴게요</em></span></span>', 'html.parser'))
    intro_p = soup.select_one('.intro p')
    if intro_p is not None:
        intro_p.string = f'할부와 {fin_word}, 같은 조건으로 총비용을 비교했어요.'
    # 미리보기의 '고객에게 안 보여요' 줄(pv-off)은 꺼진 칸이라 뺀다
    has = [sid for sid in ('return', 'takeover')
           if main.select_one('#' + sid) is not None and 'pv-off' not in (main.select_one('#' + sid).get('class') or [])]
    if not has:
        return
    style = soup.new_tag('style', attrs={'id': 'quick-style'})
    style.string = QUICK_CSS
    soup.head.append(style)
    tabs = ''.join(f'<button data-mode="{sid}" class="{"on" if i == 0 else ""}">{"반납할 때" if sid == "return" else "인수할 때"}</button>'
                   for i, sid in enumerate(has)) if len(has) > 1 else ''
    card = BeautifulSoup(
        '<div class="q-flip q-deck" id="quick-flip"><div class="q-inner">'
        f'<section class="quick q-face q-front" id="quick" data-mode="{has[0]}" data-months="{months}">'
        + (f'<div class="q-tabs">{tabs}</div>' if tabs else '')
        + '<div class="custom-flag" hidden><span>직접 입력한 숫자로 계산 중이에요</span><button type="button" class="try-reset">원래대로</button></div>'
        + '<p class="q-head"></p><p class="q-sub"></p>'
        + '<div class="q-bar"><div><span></span><b></b></div><div class="q-track"><i class="q-fill"></i></div></div>' * 2
        + '<div class="q-month"></div>'
        + '<button type="button" class="q-cta" data-flip="back"><i>↻</i>뒤집어서 숫자로 확인하기</button>'
        + '<button type="button" class="q-try try-open">금리·보험료 바꿔 보기</button>'
        + '<span class="q-corner"></span></section>'
        + '<div class="q-face q-back" aria-label="계산표">'
        + '<div class="q-back-head"><b id="quick-back-title"></b><span>계산표</span></div>'
        + '<div class="custom-flag" hidden><span>직접 입력한 숫자로 계산 중이에요</span><button type="button" class="try-reset">원래대로</button></div>'
        + '<div id="quick-back-body"></div>'
        + '<button type="button" class="q-try-btn try-open">금리·보험료 직접 입력하기</button>'
        + '<button type="button" class="q-cta" data-flip="front"><i>↺</i>결과로 돌아가기</button>'
        + '</div></div></div>', 'html.parser')
    # 고객 화면 구성에서 정한 순서를 따른다: 결과 카드는 반납·인수 비교가 있던 자리에
    first = next((c for c in main.find_all(recursive=False) if c.get('id') in has), None)
    if first is not None:
        first.insert_before(card)
    else:
        intro = main.select_one('#intro')
        intro.insert_after(card) if intro is not None else main.insert(0, card)
    # 반납·인수 비교는 카드 뒷면에 나온다. 원본은 계산(조건 바꾸기)이 계속 고칠 수 있게 숨겨 둔다
    src = BeautifulSoup('<div class="q-src" aria-hidden="true"></div>', 'html.parser').div
    main.append(src)
    for sid in has:
        src.append(main.select_one('#' + sid).extract())
    why_ids = [sid for sid in ('installment', 'rates')
               if main.select_one('#' + sid) is not None and 'pv-off' not in (main.select_one('#' + sid).get('class') or [])]
    if why_ids:
        why = BeautifulSoup('<details class="why"><summary>왜 이렇게 나왔나요? <span>계산 과정 보기</span></summary></details>', 'html.parser').details
        # 할부 조건·계산 기준 중 먼저 오는 자리에 접힌 '계산 과정 보기'를 둔다
        first_why = next((c for c in main.find_all(recursive=False) if c.get('id') in why_ids), None)
        first_why.insert_before(why)
        for sid in why_ids:
            why.append(main.select_one('#' + sid).extract())
    script = soup.new_tag('script')
    script.string = QUICK_JS
    soup.body.append(script)


SITE_DUO = [
    ('inst', '내 차로<br>소유하고 싶어요', '할부 장점 보기', '내 차로 소유하고 싶어요', 'site-duo-inst.webp', '할부가 맞아요',
     [('목돈이 부담되지 않을 때', '선수금을 넣으면 이자가 줄어 총비용이 줄어요'), ('차량 개조가 필요할 때', '캠핑·적재용 개조도 자유롭게'),
      ('무사고로 아껴 탈 자신이 있다면', '팔 때 중고값을 지킬 수 있어요'), ('오래 탈 때', '다 갚은 뒤엔 유지비만 들어요')],
     '취득세·이자가 처음부터 붙고, 감가는 내 몫이에요'),
    ('rent', '목돈 없이<br>자유로이 타고 싶어요', '장기렌트 장점 보기', '목돈 없이 자유로이 타고 싶어요', 'site-duo-rent.webp', '렌트가 맞아요',
     [('목돈·대출 한도가 걱정될 때', '초기비용 0원, 대출 한도에 영향 없어요'), ('세금·보험 챙기기가 복잡할 때', '렌트료에 모두 포함돼요'),
      ('사고가 걱정될 때', '내 보험료는 할증이 없어요'), ('감가가 걱정될 때', '감가 걱정 없이 반납할 수 있어요')],
     "'하·허·호' 렌터카 번호판을 달아요"),
]
# 리스 견적: 오른쪽 카드를 리스로 (사진은 사이트 수입차 BMW 5시리즈)
SITE_DUO_LEASE = ('rent lease', '몇 년 타고<br>바꿔 탈래요', '리스 장점 보기', '몇 년 타고 바꿔 탈래요', 'site-duo-lease.webp', '리스가 맞아요',
                  [('목돈이 부담될 때', '취등록세를 처음에 한 번에 내지 않고 리스료에 나눠 내요'),
                   ('몇 년 타고 바꿀 때', '정해 둔 금액으로 반납하면 끝,<br>중고 시세가 떨어져도 내 손해가 아니에요'),
                   ('사업자라면', '리스료 한 줄로 비용처리, 팔 때 내는 부가세도 없어요')],
                  '약정거리를 넘거나 중간에 해지하면 추가금이 있어요')


def _apply_site_view(soup, v, name, fin_word, months, main):
    """사이트 화면: 새 사이트(carfreeoh.gabia.io)의 고민 카드 '할부랑 렌트, 뭐가 다를까요?'와 '장기렌트, 나에게 맞을까요?' 두 장 카드를
    그 코드(작업실 cf-v4.css·cf-v4.js) 그대로 가져와 이 견적 숫자로 채운다. 섹션 id는 그대로 두어 순서·켜고 끄기가 같이 움직인다."""
    lease = fin_word == '리스'
    css = soup.new_tag('style', attrs={'id': 'site-view-css'})
    css.string = (ROOT / 'site-view.css').read_text() + SITE_PAGE_CSS
    soup.head.append(css)
    font = soup.new_tag('link', attrs={'rel': 'stylesheet', 'href': 'https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable.min.css'})
    soup.head.append(font)
    soup.select_one('.app')['class'] = soup.select_one('.app').get('class', []) + ['sv-app']
    main['class'] = main.get('class', []) + ['sv'] + (['lease'] if lease else [])
    brand, model, spec, trim = split_car_name(v.get('car_name'))
    car_line = ' '.join(x for x in [brand, model] if x) or str(v.get('car_name') or '')
    years = f'{months // 12}년' if months and months % 12 == 0 else f'{months}개월'
    def frag(markup):
        return BeautifulSoup(markup, 'html.parser')
    def live(sid):
        node = main.select_one('#' + sid)
        return node if node is not None and 'pv-off' not in (node.get('class') or []) else None
    # 1) 인사
    intro = live('intro')
    if intro is not None:
        intro.clear()
        intro['class'] = ['section', 'intro', 'sv-blk', 'sv-intro']
        # 두 문장이 천천히 번갈아 (마스크 리빌). 움직임 줄이기면 첫 문장만
        ph = lambda a, b, on='': f'<span class="sv-ph{on}"><span class="m"><span>{a}</span></span><span class="m"><span>{b}</span></span></span>'
        intro.append(frag(f'<p class="sv-step">{esc_name(name)} 견적 · {html.escape(car_line)}</p>'
                          f'<h2 class="h1 sv-rot" aria-label="할부로 살까, {fin_word}로 탈까?">{ph("할부로 살까,", f"{fin_word}로 탈까?", " on")}'
                          f'{ph(f"{esc_name(name)}을 위해", "준비했어요")}</h2>'))
    main.insert(0, frag('<i class="sv-prog" aria-hidden="true"><b></b></i>').i)
    # 2) 결과 카드: 반납·인수 비교 자리에. 원래 표는 숨겨 두고(계산·조건 바꾸기가 계속 고칠 수 있게) 숫자만 읽는다
    has = [sid for sid in ('return', 'takeover') if live(sid) is not None]
    if has:
        seg = ''.join(f'<button type="button" data-k="{"ret" if sid == "return" else "own"}" class="{"on" if i == 0 else ""}">{"만기에 반납" if sid == "return" else "만기에 인수"}</button>'
                      for i, sid in enumerate(has))
        card = frag(
            f'<section class="section sv-blk" id="sv-num" data-first="{"ret" if has[0] == "return" else "own"}">'
            '<div class="rv num"><p class="car"></p>'
            f'<div class="segrow">{f"<div class=seg>{seg}</div>" if len(has) > 1 else ""}<label class="biz"><input type="checkbox"> 사업자라면 체크</label></div>'
            '<p class="res"><span class="who"></span> <em><span class="cu">0</span>만 원</em> <span class="tail"></span></p>'
            '<div class="bars"><div class="bar a"><span>할부</span><i><b></b></i><strong><s hidden></s><span class="cn" data-k="a">0</span>만</strong></div>'
            f'<div class="bar b"><span>{fin_word}</span><i><b></b></i><strong><span class="cn" data-k="b">0</span>만</strong></div></div>'
            '<dl class="mini"></dl>'
            '<p class="cf-vat-note vat" hidden><b>할부 총비용이 <span class="vw"></span> 늘었어요.</b> 사업자는 차를 팔 때 <em>부가세 10%</em>를 내야 해요. '
            f'{fin_word}는 반납이라 부가세가 없어요.</p>'
            '<button type="button" class="sv-edit try-open">금리·보험료 직접 입력</button></div></section>').section
        first = next((c for c in main.find_all(recursive=False) if c.get('id') in has), None)
        first.insert_before(card)
        src = frag('<div class="sv-src" aria-hidden="true"></div>').div
        main.append(src)
        for sid in has:
            src.append(main.select_one('#' + sid).extract())
    # 3) 차량
    common = live('common')
    sv_photo = str(v.get('car_image') or ''); sv_opts = split_options(v.get('car_option') or ''); sv_cat = clean_catalog_url(v.get('catalog_url'))
    if common is not None:
        facts = [('차량가', _won(v.get('car_price')) if v.get('car_price') else '-'), ('기간', f'{months}개월'),
                 ('약정거리', f"연 {str(v.get('mileage') or '').replace('Km', 'km')}"), ('유종', str(v.get('fuel_text') or '-'))]
        common.clear()
        common['class'] = ['section', 'sv-blk']
        common.append(frag('<div class="rv it sv-car"><div class="sv-tagrow"><span class="tag">비교한 차</span>'
                           + (f'<a class="sv-cat" href="{html.escape(sv_cat)}" target="_blank" rel="noopener">카탈로그 <span>›</span></a>' if sv_cat else '') + '</div>'
                           f'<b class="t">{html.escape(car_line)}</b>'
                           + (f'<p class="sv-spec">{html.escape(spec)}</p>' if spec else '')
                           + '<dl class="sv-facts">' + ''.join(f'<div><dt>{k}</dt><dd>{html.escape(str(x))}</dd></div>' for k, x in facts) + '</dl>'
                           + (('<div class="sv-opts">' + ''.join(f'<i>{html.escape(o)}</i>' for o in sv_opts) + '</div>') if sv_opts else '')
                           + '</div>'))
        if sv_photo.startswith(('https://', 'data:image/')):
            car = common.select_one('.sv-car')
            car.insert(0, frag(f'<div class="sv-photo"><img src="{html.escape(sv_photo)}" alt="" onerror="this.parentNode.remove()"></div>'))
    # 4) 장기렌트, 나에게 맞을까요? 두 장 카드 (이용 방식 가이드 자리)
    guide = live('guide')
    if guide is not None:
        cards = ''
        for i, (k, q, link, bar, img, t, rows, but) in enumerate([SITE_DUO[0], SITE_DUO_LEASE] if lease else SITE_DUO):
            src_img = 'data:image/webp;base64,' + base64.b64encode((ROOT / img).read_bytes()).decode()
            cards += (f'<div class="dc {k}" style="--i:{i}"><div class="lift"><div class="card" role="button" tabindex="0" aria-expanded="false">'
                      f'<div class="f"><b>{q}</b><span class="lk">{link} ›</span><img src="{src_img}" alt="" draggable="false"></div>'
                      f'<div class="b"><button type="button" class="x" aria-label="닫기">✕</button><em>{t}</em>'
                      '<dl>' + ''.join(f'<div><dt>{a}</dt><dd>{b}</dd></div>' for a, b in rows) + f'</dl><p class="but"><b>대신</b>{but}</p></div>'
                      f'<div class="bar"><span>{bar}</span><i>›</i></div></div></div><span class="sh" aria-hidden="true"></span></div>')
        guide.clear()
        guide['class'] = ['section', 'sv-blk']
        guide.append(frag(f'<p class="sv-eye rv">차를 타는 또 하나의 방법</p><h3 class="sv-h rv">{"리스" if lease else "장기렌트"}, 나에게 맞을까요?</h3>'
                          f'<div class="cf4-duo2 swap">{cards}</div>'))
    # 5) 할부랑 렌트, 뭐가 다를까요? (이용 방식 비교 자리) — 고민 카드 본문 그대로
    methods = live('methods')
    two = lambda tag, t, a, b, tip, note='': (f'<details class="rv it sv-fold"><summary><span class="tag">{tag}</span><b class="t">{t}</b><i class="sv-chev" aria-hidden="true"></i></summary>'
                                              f'<div class="two"><div><i>할부</i>{a}</div><div class="r"><i>{fin_word}</i>{b}</div></div>{f"<p class=tip>{tip}</p>" if tip else ""}'
                                              f'{f"<p class=note><i>i</i>{note}</p>" if note else ""}</details>')
    fold_bar = '<div class="sv-fold-bar"><span>항목별로 하나씩</span><button type="button" class="sv-fold-all">모두 펼치기</button></div>'
    if methods is not None and lease:
        methods.clear()
        methods['class'] = ['section', 'sv-blk']
        methods.append(frag(
            '<p class="sv-eye rv">고민 카드</p><h3 class="sv-h rv">할부랑 리스,<br>뭐가 다를까요?</h3>'
            '<p class="sl rv">번호판, 보험, 대출 한도는 같아요.<br>다른 건 세 가지예요.</p>' + fold_bar
            + two('비용', '처음 드는 돈', '취등록세(차값의 약 7%)를<br>처음에 한 번에', '리스료에 나눠서',
                  '차값이 클수록 <span class="hl">처음 내는 취등록세 목돈</span>이 커져요.')
            + two('만기', '다 타고 나면', '계속 내 차<br>중고 시세가 떨어진 만큼 내 몫', '정해 둔 금액으로 반납하거나 인수<br>인수하면 그때 취등록세',
                  '오래 탈 생각이면 할부,<br><span class="hl">몇 년 타고 바꿀 생각이면 리스</span>가 편해요.')
            + two('사업자·법인', '비용처리를 생각한다면', '감가상각비·이자·유지비 나눠서 올려요<br>팔 때 부가세 10%를 내요', '리스료 한 줄이면 끝나요',
                  '비용으로 인정되는 한도는 둘 다 같아요.<br><span class="hl">장부 정리와 팔 때 부가세가 차이예요.</span>')
            + '<details class="rv it sv-fold"><summary><span class="tag">같은 점</span><b class="t">둘이 같은 것</b><i class="sv-chev" aria-hidden="true"></i></summary>'
              '<ul class="sv-same"><li><b>번호판</b>일반 번호판</li><li><b>보험</b>내 명의 보험, 무사고 경력 그대로</li><li><b>대출 한도</b>둘 다 영향을 줄 수 있어요</li></ul></details>'))
    if methods is not None and not lease:
        methods.clear()
        methods['class'] = ['section', 'sv-blk']
        methods.append(frag(
            '<p class="sv-eye rv">고민 카드</p><h3 class="sv-h rv">할부랑 렌트,<br>뭐가 다를까요?</h3>'
            '<p class="sl rv">하·허·호 번호판 때문에 망설여지나요?<br>사실 그것보다 훨씬 많은 게 달라요.</p>' + fold_bar
            + two('재무·신용', '대출 계획이 있다면', '부채로 잡혀요<br>차량가에 따라 건보료가 오를 수 있어요<br>(4천만 원 이상)', '부채·자산으로 잡히지 않아요',
                  '대출 계획이 없다면 <span class="hl">이 차이는 크지 않아요.</span><br>곧 대출을 받을 예정이라면 한 번 더 따져 보세요.')
            + two('비용', '처음 드는 돈과 매년 챙길 것', '취등록세 목돈<br>세금·보험은 매년 따로', '0원부터 시작<br>세금·보험은 월 납입금에',
                  '할부는 취등록세를 처음에 내고, <span class="hl">보험·자동차세는 따로 내요.</span><br>렌트는 이 돈이 월 납입금에 들어 있어요.')
            + two('보험·사고', '사고가 나면', '다음 해 보험료 할증<br>사고 이력이 남아요', '내 차 수리는 면책금만<br>할증·이력 없어요',
                  '무사고 경력이 길어 보험료가 낮다면 <span class="hl">할부도 불리하지 않아요.</span>', '렌트 이용 기간도 보험 경력으로 인정돼요 (2024.6~)')
            + two('사업자·법인', '비용처리를 생각한다면', '감가상각비·이자·유지비 나눠서 올려요<br>팔 때 부가세 10%를 내요', '월 렌트료 한 줄이면 끝나요<br>반납하면 팔 일이 없어요',
                  '비용으로 인정되는 한도는 둘 다 같아요.<br><span class="hl">장부 정리와 팔 때 부가세가 차이예요.</span>')))
    # 6) 계산 기준: 접어 둔다
    rates = live('rates')
    if rates is not None:
        tables = [d for d in rates.select('details')]
        rates.clear()
        rates['class'] = ['section', 'sv-blk']
        rates.append(frag('<h3 class="sv-h sv-h-s rv">계산에 사용한 기준</h3>'))
        box = frag('<div class="sv-rates"></div>').div
        for d in tables:
            d['class'] = (d.get('class') or []) + ['rv', 'it', 'sv-fold', 'sv-rate']
            sm = d.find('summary')
            sub = sm.find('span')
            sub_txt = sub.get_text(strip=True) if sub else ''
            if sub: sub.decompose()
            title = sm.get_text(strip=True)
            sm.clear()
            sm.append(frag(f'<b class="t">{html.escape(title)}</b><small>{html.escape(sub_txt)}</small><i class="sv-chev" aria-hidden="true"></i>'))
            box.append(d)
        rates.append(box)
    # 할부 조건: 사이트 카드 모양. 기본값에서 바꾼 값은 파란색
    inst = live('installment')
    if inst is not None:
        price = v.get('installment_car_price') or v.get('car_price') or 0
        rows = [('사업자 여부', '예' if v.get('is_corporate') else '아니요', bool(v.get('is_corporate'))),
                ('선납금', _won(v.get('installment_prepaid') or 0), bool(v.get('installment_prepaid'))),
                ('할부 금리', f"{float(v.get('installment_rate') or 0):g}%", abs(float(v.get('installment_rate') or 0) - 5.8) > 1e-9),
                ('연 보험료', _won(v.get('insurance_annual') or 0), int(v.get('insurance_annual') or 0) != default_insurance(price, v.get('car_name'))[0]),
                ('할부 잔존가치', f"{float(v.get('installment_resale_pct') or 0):g}%", False),
                (f'{fin_word} 잔존가치', f"{float(v.get('rent_resale_pct') or 0):g}%", False)]
        inst.clear()
        inst['class'] = ['section', 'sv-blk']
        inst.append(frag('<div class="rv it sv-inst"><span class="tag">할부 조건</span><b class="t">이 조건으로 계산했어요</b>'
                         '<dl class="sv-facts">' + ''.join(f'<div{" class=chg" if c else ""}><dt>{k}</dt><dd>{html.escape(x)}</dd></div>' for k, x, c in rows) + '</dl></div>'))
    # 담당자: 연락 카드만
    outro = live('outro')
    if outro is not None:
        for t in outro.find_all(['h2', 'p'], recursive=False):
            t.decompose()
        outro['class'] = outro.get('class', []) + ['sv-keep', 'sv-outro']
        link = outro.select_one('.contact-link')
        if link is not None:
            link['class'] = link.get('class', []) + ['rv']
    # 오프닝: 예전 남색 오프닝 대신, 두 장 카드('할부로 살까,' '렌트로 탈까?')가 벌어지며 인사 → 양쪽으로 날아가며 열림
    old_op = soup.select_one('#comparisonOpening')
    if old_op is not None:
        old_op.decompose()
    img = lambda f: 'data:image/webp;base64,' + base64.b64encode((ROOT / f).read_bytes()).decode()
    op_html = (f'<div id="op" aria-hidden="true"><div class="bg"></div><div class="mid"><p><span class="m"><span><em>{esc_name(name)}</em>을 위해</span></span>'
               '<span class="m"><span>준비했어요</span></span></p></div>'
               f'<div class="k a"><b>할부로<br>살까,</b><img alt="" src="{img("site-duo-inst.webp")}"></div>'
               f'<div class="k b{" lease" if lease else ""}"><b>{fin_word}로<br>탈까?</b><img alt="" src="{img("site-duo-lease.webp" if lease else "site-duo-rent.webp")}"></div></div>')
    op_tpl = soup.new_tag('template', attrs={'id': 'sv-op'})
    op_tpl.append(frag(op_html))
    soup.body.append(op_tpl)
    script = soup.new_tag('script')
    script.string = (ROOT / 'site-view.js').read_text()
    soup.body.append(script)


SITE_PAGE_CSS = """
body{background:#e9e9ec}
.sv-app{background:#f2f3f5!important;font-family:"Pretendard Variable",Pretendard,-apple-system,BlinkMacSystemFont,"Apple SD Gothic Neo","Malgun Gothic",sans-serif;letter-spacing:-.01em}
.sv-app main.sv{padding:6px 22px 40px;background:none!important;color:var(--rd-ink)}
.sv-app main.sv>.section.sv-blk{background:none;border:0;box-shadow:none;padding:0;margin:0 0 30px;border-radius:0}
.sv-app main.sv>.section.sv-keep{border:0;border-radius:20px;box-shadow:none;margin:0 0 30px}
.sv-app main.sv>.section.sv-keep .step{background:#ecf2ff;color:#185bf0}
.sv-app .sv-intro{padding:18px 0 0!important;margin-bottom:6px!important}
.sv-app .sv-intro .sv-step{margin:0;font-size:13px;font-weight:600;color:#185bf0}
.sv-app .sv-intro .h1{margin:8px 0 0;font-size:27px;line-height:1.36;font-weight:800;letter-spacing:-.02em;color:#141416}
.sv-app .num{margin-top:0}
.sv-app .sv-edit{display:block;margin:16px auto 0;border:1px solid #d6e2ff;background:#fff;color:#185bf0;font:inherit;font-size:13.5px;font-weight:700;border-radius:999px;padding:8px 14px;cursor:pointer}
.sv-app .sv-src{display:none}
.sv-app .sv-edit:before{margin-right:4px}
.sv-app .sv-eye{margin:0;font-size:13px;font-weight:700;color:#3a72b8}
.sv-app .sv-h{margin:8px 0 0;font-size:24px;line-height:1.36;font-weight:800;letter-spacing:-.02em;color:#141416}
.sv-app .sv-car{margin-top:0}
.sv-app .sv-car .t small{font-size:14px;font-weight:700;color:#185bf0;margin-left:4px}
.sv-app .sv-spec{margin:6px 0 0;font-size:13px;color:#75757e}
.sv-app .sv-photo{margin:-4px -4px 14px;border-radius:14px;overflow:hidden;background:#fff;aspect-ratio:16/9;display:grid;place-items:center}
.sv-app .sv-photo img{width:100%;height:100%;object-fit:contain;display:block}
.sv-app .sv-opts{display:flex;flex-wrap:wrap;gap:6px;margin-top:14px}
.sv-app .sv-opts i{font-style:normal;font-size:12.5px;font-weight:600;color:#4b4f57;background:#f3f4f6;border-radius:8px;padding:5px 9px}
.sv-app .sv-tagrow{display:flex;align-items:center;justify-content:space-between;gap:8px}
.sv-app .sv-cat{display:inline-flex;align-items:center;gap:3px;padding:5px 10px;border:1px solid #e3e5e8;border-radius:99px;background:#fff;color:#4b4f57;font-size:12.5px;font-weight:700;text-decoration:none;line-height:1.2}
.sv-app .sv-cat span{font-size:14px;color:#8b8f99;margin-top:-1px}
.sv-app .sv-facts{display:grid;grid-template-columns:1fr 1fr;gap:12px 14px;margin:14px 0 0;padding-top:14px;border-top:1px solid #eceef1}
.sv-app .sv-facts dt{font-size:12px;color:#8b8f99;font-weight:600}
.sv-app .sv-facts dd{margin:3px 0 0;font-size:14.5px;font-weight:700;color:#141416}
.sv-app .sv-h-s{font-size:20px;margin:0 0 4px}
.sv-app details.sv-rate>summary{grid-template-columns:1fr auto auto}
.sv-app details.sv-rate>summary small{font-size:12px;font-weight:600;color:#8b8f99}
.sv-app details.sv-rate>.table-scroll,.sv-app details.sv-rate>.note{margin:0 20px}
.sv-app details.sv-rate table{width:100%;border-collapse:collapse;font-size:13px;font-variant-numeric:tabular-nums}
.sv-app details.sv-rate th{background:#f7f8fa;color:#15181f;font-weight:700;padding:9px 8px;text-align:center}
.sv-app details.sv-rate td{padding:9px 8px;border-top:1px solid #eef1f5;text-align:center;color:#374151}
.sv-app details.sv-rate tr.selected td{background:#ecf2ff;color:#185bf0;font-weight:700}
.sv-app main.sv.lease details.sv-rate tr.selected td{background:#f3eeff;color:#6a3fd6}
.sv-app details.sv-rate td.pick{background:#185bf0!important;color:#fff!important}
.sv-app main.sv.lease details.sv-rate td.pick{background:#6a3fd6!important}
.sv-app details.sv-rate table+table{margin-top:10px}
.sv-app details.sv-rate>.note{font-size:12px;color:#8b8f99;margin-top:10px}
.sv-app .sv-inst .t{display:block;margin-top:8px}
.sv-app .sv-inst .sv-facts .chg dd{color:#185bf0}
.sv-app main.sv.lease .sv-inst .sv-facts .chg dd{color:#6a3fd6}
.sv-app main.sv>.section.sv-outro{background:none!important;padding:0!important}
.sv-app .cf4-duo2{margin-top:18px}
.sv-app .sv-fold-bar{display:flex;align-items:center;justify-content:space-between;margin:22px 2px 0}
.sv-app .sv-fold-bar span{font-size:14px;font-weight:700;color:#75757e}
.sv-app .sv-fold-all{border:0;background:none;font:inherit;font-size:13px;font-weight:700;color:var(--rd-b);cursor:pointer;padding:4px 2px}
.sv-app details.sv-fold{padding:0;margin-top:10px}
.sv-app details.sv-fold>summary{list-style:none;cursor:pointer;display:grid;grid-template-columns:auto 1fr auto;align-items:center;gap:10px;padding:18px 20px}
.sv-app details.sv-fold>summary::-webkit-details-marker{display:none}
.sv-app .section details.sv-fold>summary:after{content:none;display:none}
.sv-app details.sv-fold>summary,.sv-app details.sv-fold>summary .t{color:#141416}
.sv-app details.sv-fold>summary .t{margin:0!important;font-size:16px}
.sv-app details.sv-fold .sv-chev{width:9px;height:9px;border-right:2px solid #8b8f99;border-bottom:2px solid #8b8f99;transform:rotate(45deg);margin:-4px 4px 0;transition:transform .25s}
.sv-app details.sv-fold[open] .sv-chev{transform:rotate(-135deg);margin-top:4px}
.sv-app details.sv-fold>.two,.sv-app details.sv-fold>.tip,.sv-app details.sv-fold>.note{margin-left:20px;margin-right:20px}
.sv-app details.sv-fold>.two{margin-top:0}
.sv-app details.sv-fold[open]{padding-bottom:20px}
.sv-app details.sv-fold[open] .two div{opacity:1;transform:none}
.sv-app .comparison-opening{display:none}
.sv-app main.sv>.section.intro.sv-intro{background:none!important;color:#141416;padding:18px 0 0!important;margin:0 0 22px!important;border-radius:0!important;box-shadow:none!important}
.sv-app .pv-replay{display:none!important}
#op{position:fixed;inset:0;z-index:2147483000;overflow:hidden;font-family:"Pretendard Variable",Pretendard,-apple-system,"Apple SD Gothic Neo",sans-serif;letter-spacing:-.02em}
#op.pv{position:absolute;bottom:auto;height:min(100vh,844px)}
#op .bg{position:absolute;inset:0;background:#f2f3f5;transition:opacity .45s ease .1s}
#op.go .bg{opacity:0}
#op.go{pointer-events:none}
#op .k{position:absolute;left:50%;top:50%;width:min(80%,330px);aspect-ratio:3/2;margin:0;border-radius:24px;overflow:hidden;color:#fff;padding:22px 24px;box-shadow:0 30px 50px -24px #0f1c3380;opacity:0;will-change:transform}
#op .k b{position:relative;z-index:1;display:block;font-size:30px;line-height:1.22;font-weight:800;letter-spacing:-.035em}
#op .k img{position:absolute;right:-6%;bottom:-6%;width:66%}
#op .k:after{content:"";position:absolute;inset:-40% auto -40% -60%;width:40%;background:linear-gradient(100deg,transparent,#ffffff59,transparent);transform:rotate(12deg) translateX(-120%);pointer-events:none}
#op .a{background:linear-gradient(150deg,#ff9a6a,#f2682f);transform:translate(-54%,-58%) rotate(-3deg) scale(.9)}
#op .b{background:linear-gradient(150deg,#4f78f5,#185bf0);transform:translate(-46%,-42%) rotate(3deg) scale(.9)}
#op .b.lease{background:linear-gradient(150deg,#7d55ea,#5528c4)}
#op.in .a{opacity:1;transform:translate(-54%,-58%) rotate(-3deg);transition:opacity .35s,transform .5s cubic-bezier(.2,.9,.25,1)}
#op.in .b{opacity:1;transform:translate(-46%,-42%) rotate(3deg);transition:opacity .35s .1s,transform .5s cubic-bezier(.2,.9,.25,1) .1s}
#op.split .a{transform:translate(-66%,-136%) rotate(-7deg);transition:transform .6s cubic-bezier(.34,1.4,.5,1)}
#op.split .b{transform:translate(-34%,42%) rotate(7deg);transition:transform .6s cubic-bezier(.34,1.4,.5,1)}
#op.split .k:after{transform:rotate(12deg) translateX(520%);transition:transform .9s ease .1s}
#op .mid{position:absolute;left:0;right:0;top:50%;transform:translateY(-50%);text-align:center}
#op .mid p{margin:0;font-size:28px;line-height:1.3;font-weight:800;color:#141416}
#op .mid p em{font-style:normal;color:#185bf0}
#op .mid .m{display:block;overflow:hidden;padding-bottom:.08em}
#op .mid .m>span{display:block;transform:translateY(110%);transition:transform .55s cubic-bezier(.2,.8,.2,1)}
#op.split .mid .m>span{transform:none;transition-delay:.18s}
#op.split .mid .m+.m>span{transition-delay:.26s}
#op.go .a{transform:translate(-150%,-260%) rotate(-18deg);transition:transform .6s cubic-bezier(.55,0,.75,.2)}
#op.go .b{transform:translate(50%,160%) rotate(18deg);transition:transform .6s cubic-bezier(.55,0,.75,.2)}
#op.go .mid{opacity:0;transform:translateY(-50%) scale(1.08);transition:opacity .4s ease .05s,transform .5s ease}
.sv-op-btn{position:absolute;top:14px;right:14px;z-index:6;border:1px solid #d6e2ff;background:#fff;color:#185bf0;font:inherit;font-size:12px;font-weight:800;border-radius:99px;padding:6px 11px;cursor:pointer}
@media (prefers-reduced-motion:reduce){#op *{transition:none!important}}
.sv-app #sv-num>.pv-sw{display:none!important}
.sv-app .sv-rot{display:grid}
.sv-app .sv-ph{grid-area:1/1;display:block}
.sv-app .sv-ph .m{display:block;overflow:hidden;padding-bottom:.06em}
.sv-app .sv-ph .m>span{display:block;transform:translateY(110%);transition:transform .9s cubic-bezier(.2,.8,.2,1)}
.sv-app .sv-ph .m+.m>span{transition-delay:.12s}
.sv-app .sv-ph.on .m>span{transform:none}
.sv-app .sv-ph.out .m>span{transform:translateY(-110%);transition-duration:.7s;transition-timing-function:cubic-bezier(.6,0,.8,.4)}
.sv-app .sv-ph.out .m+.m>span{transition-delay:.06s}
.no-motion .sv-app .sv-ph .m>span,.sv-app .sv-ph.rs .m>span{transition:none!important}
.sv-app .sv-prog{position:fixed;left:0;right:0;top:0;z-index:30;height:3px;pointer-events:none;max-width:430px;margin:0 auto}
.sv-app .sv-prog b{display:block;height:100%;width:0;background:var(--rd-b,#185bf0);border-radius:0 3px 3px 0;transition:width .12s linear}
@media (prefers-reduced-motion:reduce){.sv-app .sv-ph .m>span{transition:none}}
"""


def render_customer_v2(*, preview=False, **values):
    import streamlit as st
    import streamlit.components.v1 as components
    if not preview:
        st.markdown('<style>#caprio-brand-header{display:none!important}.block-container{max-width:470px!important;padding:0!important}iframe{border:0}''html body [data-testid=stMainBlockContainer]{padding-top:0!important;padding-bottom:0!important}''html body [data-testid=stMainBlockContainer] [data-testid=stVerticalBlock]{gap:0!important}''html body [data-testid=stHeader]{display:none!important}''html body,html body [data-testid=stApp],html body [data-testid=stAppViewContainer],html body [data-testid=stMain]{background:#f4f6fa!important}</style>', unsafe_allow_html=True)
    components.html(build_customer_html(preview=preview, **values), height=850 if preview else 1100, scrolling=True)


SECTION_LABELS = {
    'common': '차량 공통 조건',
    'installment': '할부 조건', 'return': '만기 반납 비교',
    'takeover': '만기 인수 비교', 'rates': '계산 기준',
    'methods': '이용 방식 비교', 'guide': '이용 방식 가이드', 'outro': '담당자 안내',
}

def normalize_order(order):
    result = []
    for key in order if isinstance(order, list) else []:
        if key in SECTION_LABELS and key not in result:
            result.append(key)
    return result + [key for key in SECTION_LABELS if key not in result]

def format_phone(value):
    """CRM 번호(01012345678)를 010-1234-5678처럼 읽기 쉽게. 모르는 형식은 그대로 둔다."""
    raw = str(value or '').strip()
    d = re.sub(r'[^0-9]', '', raw)
    if not d or raw.startswith('+'):
        return raw
    if d.startswith('02') and len(d) in (9, 10):
        return f'02-{d[2:-4]}-{d[-4:]}'
    if len(d) == 11:
        return f'{d[:3]}-{d[3:7]}-{d[7:]}'
    if len(d) == 10:
        return f'{d[:3]}-{d[3:6]}-{d[6:]}'
    if len(d) == 8 and d[:2] in ('15', '16', '18'):
        return f'{d[:4]}-{d[4:]}'
    return raw


def presentation_settings(data):
    return {
        'section_order': normalize_order(data.get('section_order')),
        'contact_name': str(data.get('contact_name', '윤정근 팀장') or ''),
        'contact_phone': format_phone(data.get('contact_phone', '010-6625-5828')),
        'catalog_url': clean_catalog_url(data.get('catalog_url', '')),
        'view_mode': data.get('view_mode') if data.get('view_mode') in ('quick', 'site') else 'detail',
    }


def clean_catalog_url(value):
    value = str(value or '').strip()
    return value if re.match(r'^https://[^\s"<>]{4,500}$', value) else ''

def render_contact_settings():
    import streamlit as st
    name_col, phone_col = st.columns(2, gap="small")
    name_col.text_input('담당자 이름·직급', key='contact_name')
    phone_col.text_input('담당자 연락처', key='contact_phone', placeholder='010-1234-5678')
    if st.session_state.get('contact_phone') == '010-6625-5828' and st.session_state.get('contact_name') == '윤정근 팀장':
        st.caption('지금은 기본값(윤정근 팀장)이에요. 본인 이름과 번호로 바꾸면 고객 전화가 바로 와요.')
    else:
        st.caption('이 번호로 고객 화면의 전화 버튼이 연결돼요. 비우면 버튼을 숨겨요.')


def render_presentation_settings():
    import streamlit as st
    with st.expander('화면 순서 · 담당자 설정'):
        st.text_input('담당자 이름·직급', key='contact_name')
        st.text_input('담당자 연락처', key='contact_phone', placeholder='010-1234-5678')
        st.caption('입력한 연락처로 전화 버튼이 연결돼요. 번호를 비우면 전화 버튼을 숨겨요.')
        st.caption('위·아래 버튼으로 순서를 바꿔요. 숨긴 항목도 순서는 유지돼요.')
        def move(key, delta):
            order = normalize_order(st.session_state.section_order)
            index = order.index(key)
            target = index + delta
            if 0 <= target < len(order):
                order[index], order[target] = order[target], order[index]
                st.session_state.section_order = order
        order = normalize_order(st.session_state.section_order)
        for index, key in enumerate(order):
            label, up, down = st.columns([5, 1, 1])
            label.write(f'{index+1}. {SECTION_LABELS[key]}')
            up.button('↑', key='move_up_'+key, disabled=index==0,
                      on_click=move, args=(key,-1), help='위로 이동')
            down.button('↓', key='move_down_'+key, disabled=index==len(order)-1,
                        on_click=move, args=(key,1), help='아래로 이동')
