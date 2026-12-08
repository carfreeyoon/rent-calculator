"""총비용 비교서(A4 두 장: 1장 결론, 2장 이해를 돕는 내용) — 고객 화면 섹션 켜고 끄기와 상관없이 항상 같은 구성으로 만든다."""
import base64
import html
from datetime import datetime, timedelta, timezone
from pathlib import Path

from customer_v2 import split_car_name, spec_groups

ROOT = Path(__file__).parent / "customer_ui"
KST = timezone(timedelta(hours=9))

CSS = """
@page{size:A4;margin:0}
*{box-sizing:border-box;margin:0;padding:0}
body{word-break:keep-all;font-family:"Pretendard","Noto Sans CJK KR","Noto Sans KR","Apple SD Gothic Neo",sans-serif;color:#111;letter-spacing:-.02em}
.page{position:relative;width:210mm;height:297mm;overflow:hidden;padding:14mm 16mm 11mm;display:flex;flex-direction:column}
.top{display:flex;justify-content:space-between;align-items:flex-end;padding-bottom:10px;border-bottom:2px solid #111}
.top img{height:32px}
.top .doc{text-align:right}.top .doc b{display:block;font-size:21px;font-weight:800}.top .doc span{font-size:10.5px;color:#9aa0a8;white-space:nowrap}
.car{display:flex;justify-content:space-between;align-items:center;margin:14px 0 14px;min-height:36mm}
.car small{font-size:12px;color:#6b7079}
.car h1{font-size:27px;font-weight:800;margin:6px 0 6px;letter-spacing:-.045em}
.car h1 em{font-style:normal;font-size:15px;font-weight:700;color:#6b7079;margin-left:6px}
.car p{font-size:12px;color:#8a8f98;white-space:nowrap}
.car > div{flex:1}
.car img{width:72mm;height:36mm;object-fit:contain}
.hero{background:#f4f4f2;border-radius:18px;padding:15px 20px;display:flex}
.sc{flex:1}.sc+.sc{border-left:1px solid #deded9;padding-left:20px}.sc:first-child{padding-right:20px}
.sc .q{font-size:12px;color:#6b7079;font-weight:700}
.sc .ans{font-size:20px;font-weight:800;margin:4px 0 10px;letter-spacing:-.04em;line-height:1.3}
.sc .ans b{font-size:30px}
.c-fin{color:#1f4fd8}.c-inst{color:#0d8a6a}
.bar{display:flex;align-items:center;gap:8px;font-size:11.5px;margin-top:7px}
.bar span{width:28px;font-weight:700}
.bar .track{flex:1}
.bar i{display:block;height:8px;border-radius:8px;background:#cfd2d7}
.bar i.fin{background:#1f4fd8}.bar i.inst{background:#0d8a6a}
.why{font-size:10.5px;color:#8a8f98;margin-top:8px}
.lab{font-size:11px;color:#9aa0a8;font-weight:700;margin:12px 0 4px}
table{width:100%;border-collapse:collapse;font-size:12.5px;margin-top:16px}
th{font-size:11.5px;font-weight:800;text-align:right;padding:0 0 7px;width:30%;vertical-align:bottom}th:first-child{text-align:left;width:40%}
th .lb{display:block;font-size:13px;color:#111;font-weight:800}th .lb small{display:block;font-size:10px;color:#9aa0a8;font-weight:600;margin-top:2px}
td{padding:6px 0;border-top:1px solid #ededed;text-align:right;font-weight:700}
td:first-child{text-align:left;color:#4b5058;font-weight:500}
td.dim{color:#a3a8b0;font-weight:600}
tr.grp td{padding:9px 0 2px;border-top:0;font-size:11px;font-weight:800;color:#9aa0a8}
tr.sum td{border-top:1.5px solid #111;font-weight:800;color:#111;font-size:14.5px;padding:9px 0}
tr.sum td:first-child{font-size:13px}tr.sum td:first-child small{font-size:11px;color:#6b7079;font-weight:700;margin-left:5px}
tr.sum td.c-fin{color:#1f4fd8}tr.sum td.c-inst{color:#0d8a6a}
.cond{font-size:10.5px;color:#6b7079;margin-top:14px;background:#f6f6f4;border-radius:10px;padding:8px 14px;line-height:1.7}
.cond .ln{display:block}.cond b{display:inline-block;width:17mm}
.cond s{text-decoration:none;white-space:nowrap}
.cond em{font-style:normal;color:#a3a8b0;margin-left:10px;white-space:nowrap}
.cond b{font-weight:800;color:#111;margin-right:6px}
.cond .sep{width:1px;height:12px;background:#cfd2d7}
.note{font-size:10px;color:#9aa0a8;margin-top:6px}
.gal{display:flex;gap:8px;margin-top:14px}
.gal img{flex:1;width:0;height:30mm;object-fit:cover;border-radius:10px}
.spacer{flex:1 1 auto}
.next{margin-top:14px}
.next .row{display:flex;gap:10px}
.next .card{flex:1;border:1px solid #e3e3df;border-radius:14px;padding:10px 14px;display:flex;justify-content:space-between;align-items:center;gap:10px}
.next .card b{display:block;font-size:13px;font-weight:800}
.next .card small{display:block;font-size:10.5px;color:#8a8f98;margin-top:3px;line-height:1.4}
.next .btn{white-space:nowrap;text-decoration:none;font-size:11.5px;font-weight:800;padding:8px 13px;border-radius:99px;background:#111;color:#fff}
.next .btn.line{background:#fff;color:#111;border:1.5px solid #111}
.next p{font-size:10px;color:#9aa0a8;margin-top:8px;text-align:right}
.next .plain{display:flex;justify-content:space-between;gap:12px;text-align:left;margin-top:6px;font-size:9.5px;color:#8a8f98}
.next .plain span{white-space:nowrap}
.imgfoot{border-top:1px solid #e3e3df;padding-top:12px;line-height:1.6}
.imgfoot b{display:block;font-size:13.5px;font-weight:800;color:#111;letter-spacing:-.03em}
.imgfoot span{display:block;font-size:12px;color:#6b7079;font-weight:600}
/* 2장: 이해를 돕는 내용 */
.p2h,.p2s,.sec{line-height:1.3}
.page+.page{page-break-before:always}
.top.mini{border-bottom-width:1px}.top.mini img{height:24px}.top.mini .doc span{font-size:10px}
.p2h{font-size:22px;font-weight:800;letter-spacing:-.045em;margin:14px 0 2px}
.p2s{font-size:14px;color:#3d4249;font-weight:600;margin:0 0 11px;letter-spacing:-.03em}
.fit{display:flex;gap:10px}
.fit .box{flex:1;border-radius:16px;padding:11px 16px;background:#f4f4f2}
.fit .box.inst{background:#eef7f3}.fit .box.fin{background:#eef2fc}
.fit h4{font-size:14px;font-weight:800;margin-bottom:4px}
.fit ul{list-style:none}
.fit li{font-size:12px;font-weight:600;color:#33373d;padding:3px 0 3px 20px;position:relative}
.fit li:before{content:"✓";position:absolute;left:0;font-weight:800}
.fit .inst li:before{color:#0d8a6a}.fit .fin li:before{color:#1f4fd8}
.fit .m{font-size:10.5px;color:#6b7079;margin-top:5px;line-height:1.45}
.sec{font-size:13.5px;color:#111;font-weight:800;margin:13px 0 5px;letter-spacing:-.03em}
.faq div{padding:5px 0;border-bottom:1px solid #ededed}.faq div:first-child{border-top:1px solid #ededed}
.faq b{display:block;font-size:12.5px;font-weight:800}.faq b i{font-style:normal;color:#1f4fd8;margin-right:5px}
.faq span{display:block;font-size:11.5px;color:#4b5058;margin-top:2px;padding-left:17px}
.words{display:flex;flex-wrap:wrap;justify-content:space-between}
.words div{width:48.5%;padding:5px 0;border-bottom:1px solid #ededed;font-size:11.5px;line-height:1.45}
.words b{display:block;font-size:12.5px;font-weight:800;margin-bottom:2px}
.words span{color:#4b5058}
.steps{display:flex;gap:8px}
.steps div{flex:1;border:1px solid #e3e3df;border-radius:14px;padding:8px 12px}
.steps i{font-style:normal;font-size:10.5px;font-weight:800;color:#9aa0a8}
.steps b{display:block;font-size:12.5px;font-weight:800;margin:1px 0 2px}
.steps span{font-size:10.5px;color:#6b7079;line-height:1.45}
.gal2{display:flex;gap:8px}
.gal2 img{flex:1;width:0;height:22mm;object-fit:cover;border-radius:12px}
.foot{display:flex;justify-content:space-between;align-items:center;border-top:1px solid #ededed;padding-top:10px;font-size:11px;color:#6b7079}
.foot b{color:#111;font-weight:800}
.foot a{color:#111;font-weight:800;text-decoration:none;white-space:nowrap}
"""

# 2장에 쓰는 글: 고객 화면 '선택 가이드'와 영업 가이드의 쉬운 설명을 그대로 가져온다
FIT = {
    "inst": (["5~10년 이상 오래 탈 계획", "취등록세 등 초기비용 부담 가능", "내 명의 자산을 원함"],
             "5년 이상 보유하고 초기비용·대출 영향을 감당할 수 있다면 할부가 맞을 수 있어요."),
    "rent": (["주택 마련 등 대출 한도를 고려함", "3~5년마다 차를 바꾸고 싶음", "세금·보험·사고처리를 간편하게"],
             "5년 이하로 이용하고 보험·세금·관리 부담을 줄이고 싶다면 렌트가 맞을 수 있어요."),
    "lease": (["취등록세 초기 목돈 지출이 부담스러움", "하·허·호 대신 일반 번호판을 원함", "렌트보다 자차와 유사한 만족감을 원함"],
              "일반 번호판을 원하고 개인 보험요율을 유지하고 싶다면 리스가 맞을 수 있어요."),
}
WORDS = [
    ("선납금", "미리 내고, 매달 내는 돈을 줄여요."),
    ("보증금", "맡겨 두는 대신 총비용 할인 효과가 커요. 만기에 돌려받아요."),
    ("인수금(잔존가치)", "만기 때 이 차를 살 수 있는 값을 미리 정해둔 거예요."),
    ("인수할 때 세금", "만기에 사면 그때 처음 내 차가 되면서 세금이 한 번 붙어요."),
]
# 자주 묻는 질문: 영업 가이드에서 답이 확인된 것만 쓴다
FAQ = {
    "rent": [("렌트하면 대출 한도 줄어요?", "렌트는 빌려 타는 임대 상품이라 대출로 잡히지 않아요."),
             ("렌트 쓰면 보험 경력 끊겨요?", "안 끊겨요. 장기렌트 기간도 보험 가입경력으로 인정돼요."),
             ("중간에 그만두면 위약금 있어요?", "상품마다 달라요. 위약금 없이 반납할 수 있는 자율반납 상품도 있어요.")],
    "lease": [("중간에 그만두면 위약금 있어요?", "상품마다 달라요. 위약금 없이 반납할 수 있는 자율반납 상품도 있어요."),
              ("만기에 사면 세금 또 내요?", "네, 인수금 기준으로 취득세가 한 번 나와요. 처음 살 때보다는 적어요.")],
}
STEPS = [("조건 정하기", "담당자와 차량·기간·선납금을 정해요."),
         ("33개 금융사 비교·심사", "맞는 조건을 찾고, 심사 결과로 금리·월 납입이 확정돼요."),
         ("계약 · 출고", "계약서를 쓰고 차를 받아요.")]


def _w(v):
    return f"{int(round(v)):,}원"


def _man(v):
    v = int(round(v))
    return f"{v / 10000:,.0f}만 원" if abs(v) >= 10000 else f"{v:,}원"


def _e(t):
    return html.escape(str(t if t is not None else ""))


def totals(v):
    """고객 화면(customer_v2)과 같은 식"""
    months = int(v["months"])
    lease = v["finance_mode"] == "lease"
    inst_take = v["installment_prepaid"] + v["inst_monthly_pay"] * months + v["installment_interest"] + v["reg_tax"] + v["total_tax"] + v["total_ins"]
    fin_extra = (v["total_ins"] + (0 if v["lease_tax_included"] else v["total_tax"])) if lease else 0
    fin_ret = v["rent_monthly_pay"] * months + v["rent_deposit"] + fin_extra
    return {
        "inst_ret": inst_take - v["car_sell_value"], "fin_ret": fin_ret,
        "inst_take": inst_take, "fin_take": fin_ret + v["rent_takeover_price"] + v["rent_takeover_tax"],
        "fin_extra": fin_extra,
    }


def _scenario(title, inst, fin, fin_word, why_inst, why_fin):
    lo, hi = min(inst, fin), max(inst, fin) or 1
    if abs(inst - fin) < 10000:
        ans = '<div class="ans">거의 <b>비슷해요</b></div>'
        why = ""
        w_i = w_f = None
    elif fin < inst:
        ans = f'<div class="ans"><span class="c-fin">{fin_word}</span>가 <b class="c-fin">{_man(inst - fin)}</b> 덜 들어요</div>'
        why, w_i, w_f = why_fin, None, "fin"
    else:
        ans = f'<div class="ans"><span class="c-inst">할부</span>가 <b class="c-inst">{_man(fin - inst)}</b> 덜 들어요</div>'
        why, w_i, w_f = why_inst, "inst", None
    bar = lambda label, cls, val, win: (f'<div class="bar"><span class="{cls}">{label}</span><div class="track">'
                                        f'<i class="{win or ""}" style="width:{max(8, val / hi * 100):.1f}%"></i></div></div>')
    return (f'<div class="sc"><div class="q">{title}</div>{ans}'
            + bar("할부", "c-inst", inst, w_i) + bar(fin_word, "c-fin", fin, w_f)
            + "</div>")


def scenarios_shown(visible):
    """고객 화면에서 '만기 때 돌려주면'·'만기 때 차를 사면'을 켜고 끈 대로. 둘 다 꺼져 있으면 둘 다 보여준다."""
    visible = visible or {}
    on = lambda k: visible.get(k, True) is not False
    ret = on("summary") and on("summary_return")
    take = on("summary") and on("summary_takeover")
    return (ret, take) if (ret or take) else (True, True)


def build_sheet_html(v, *, photos=None, link="", staff_name="", staff_phone="", now=None, for_image=False):
    now = now or datetime.now(KST)
    show_ret, show_take = scenarios_shown(v.get("visible_sections"))
    t = totals(v)
    lease = v["finance_mode"] == "lease"
    fin_word = "리스" if lease else "렌트"
    months = int(v["months"])
    brand, model, spec, trim = split_car_name(v["car_name"])
    title = " ".join(x for x in [brand, model] if x) or v["car_name"]
    spec_line = " · ".join(spec_groups(spec)[:2]) if spec else ""
    price = v.get("finance_car_price") or v.get("car_price") or 0
    logo = "data:image/png;base64," + base64.b64encode((ROOT / "carfreeoh-logo-transparent.png").read_bytes()).decode()
    photos = photos or {}
    hero_img = photos.get("hero")
    gallery = [g for g in (photos.get("gallery") or []) if g][:3]

    hero = ((_scenario("만기 때 돌려주면", t["inst_ret"], t["fin_ret"], fin_word,
                       "할부는 끝날 때 차를 팔아 돌려받는 돈이 있어요.",
                       f"{fin_word}는 보험료·자동차세가 월 납입에 들어 있어요." if not lease else "") if show_ret else "")
            + (_scenario("만기 때 차를 사면", t["inst_take"], t["fin_take"], fin_word,
                         f"{fin_word}는 인수금에 인수할 때 세금이 더해져요.",
                         "할부는 이자와 세금·보험료가 따로 들어요.") if show_take else ""))

    def win(a, b):
        return ("c-inst", "") if a + 10000 <= b else ("", "c-fin") if b + 10000 <= a else ("", "")

    r_i, r_f = win(t["inst_ret"], t["fin_ret"])
    k_i, k_f = win(t["inst_take"], t["fin_take"])
    tax_ins = v["reg_tax"] + v["total_tax"] + v["total_ins"]
    fin_tax_cell = f'<td>{_w(t["fin_extra"])}</td>' if t["fin_extra"] else '<td class="dim">월 납입에 포함</td>'
    rows = f"""
<tr><th><span class="lb">{months}개월 동안 드는 돈<small>심사 전 예상 금액</small></span></th><th class="c-inst">할부</th><th class="c-fin">{fin_word}</th></tr>
<tr><td>처음 내는 돈</td><td>{_w(v['installment_prepaid'])}</td><td>{_w(v['rent_deposit'])}</td></tr>
<tr><td>매달 내는 돈</td><td>{_w(v['inst_monthly_pay'])}</td><td>{_w(v['rent_monthly_pay'])}</td></tr>
<tr><td>할부 이자</td><td>{_w(v['installment_interest'])}</td><td class="dim">없음</td></tr>
<tr><td>세금 · 보험료</td><td>{_w(tax_ins)}</td>{fin_tax_cell}</tr>
"""
    if show_ret:
        rows += f"""
<tr><td>차를 팔아 돌려받는 돈</td><td>−{_w(v['car_sell_value'])}</td><td class="dim">—</td></tr>
<tr class="sum"><td>총비용<small>돌려주면</small></td><td class="{r_i}">{_w(t['inst_ret'])}</td><td class="{r_f}">{_w(t['fin_ret'])}</td></tr>"""
    if show_take:
        rows += f"""
<tr><td>인수금 + 인수할 때 세금</td><td class="dim">—</td><td>{_w(v['rent_takeover_price'] + v['rent_takeover_tax'])}</td></tr>
<tr class="sum"><td>총비용<small>사면</small></td><td class="{k_i}">{_w(t['inst_take'])}</td><td class="{k_f}">{_w(t['fin_take'])}</td></tr>"""

    common = [f"{months}개월"]
    _mil = str(v.get("mileage") or "").replace(" ", "").replace("KM", "km").replace("Km", "km")
    if _mil:
        common.append("주행 무제한" if "무제한" in _mil else f"연 {_e(_mil)}")
    inst = [f"금리 {float(v['installment_rate']):g}%", f"선납금 {_man(v['installment_prepaid'])}"]
    if v.get("insurance_annual"):
        inst.append(f"보험료 연 {_man(v['insurance_annual'])}")
    if v.get("installment_resale_pct") is not None:
        inst.append(f"잔존가치 {float(v['installment_resale_pct']):g}%")
    if v.get("is_corporate"):
        inst.append("법인")
    # 항목 하나가 중간에서 끊기지 않게(예: '잔존가치 / 42%') 한 줄씩, 항목 단위로만 줄바꿈
    _items = lambda xs: " · ".join(f"<s>{x}</s>" for x in xs)
    cond_html = (f'<div class="cond"><span class="ln"><b>공통</b>{_items(common)}</span>'
                 f'<span class="ln"><b>할부 조건</b>{_items(inst)}<em>금리는 신용점수·금융사마다 달라요</em></span></div>')

    car_text = (f'<div><small>{_e(v.get("customer_name") or "고객")}님을 위해 할부와 {fin_word}를 비교했어요.</small>'
                f'<h1>{_e(title)}{f"<em>{_e(trim)}</em>" if trim else ""}</h1>'
                f'<p>{_e(spec_line + " · " if spec_line else "")}차량가 {_w(price)}</p></div>')
    car_img = f'<img src="{_e(hero_img)}" alt="">' if hero_img else ""
    phone = "".join(ch for ch in str(staff_phone or "") if ch.isdigit() or ch == "+")
    cards = []
    if link.startswith("https://"):
        cards.append(f'<div class="card"><div><b>내 조건으로 다시 계산해 보기</b><small>금리·보험료·선납금을 바꾸면 바로 다시 계산돼요.</small></div>'
                     f'<a class="btn" href="{_e(link)}">직접 바꿔보기 →</a></div>')
    if phone:
        cards.append(f'<div class="card"><div><b>궁금한 점은 편하게</b><small>{_e(staff_name or "담당자")} · {_e(staff_phone)}</small></div>'
                     f'<a class="btn line" href="tel:{_e(phone)}">전화하기</a></div>')
    next_html = ('<div class="next"><div class="row">' + "".join(cards) + '</div></div>') if cards else ""
    if for_image:
        # 사진은 누를 수 없으니 버튼 대신 안내 두 줄(눌러야 할 것처럼 보이는 모양은 쓰지 않음)
        who = " · ".join(x for x in [f"담당 {_e(staff_name)}" if staff_name else "", _e(staff_phone)] if x)
        next_html = ('<div class="imgfoot"><b>직접 바꿔 보고 싶으시면 "링크"라고만 남겨 주세요.</b>'
                     '<span>금리·선납금을 내 조건으로 넣어 바로 계산해 볼 수 있어요.</span>'
                     '<span>궁금한 점도 언제든 편하게 물어보세요.' + (f' {who}' if who else "") + '</span></div>')
    doc_no = now.strftime("C-%y%m%d-%H%M")
    fin_key = "lease" if lease else "rent"
    fit = "".join(
        f'<div class="box {cls}"><h4 class="c-{cls}">{label}가 맞는 분</h4><ul>' + "".join(f"<li>{_e(x)}</li>" for x in FIT[key][0])
        + f'</ul><div class="m">{_e(FIT[key][1]).replace("다면 ", "다면<br>")}</div></div>'
        for key, cls, label in [("inst", "inst", "할부"), (fin_key, "fin", fin_word)])
    # 인수를 끈 견적이면 인수 관련 단어·질문도 뺀다
    _words = [w for w in WORDS if show_take or "인수" not in w[0]]
    _faq = [f for f in FAQ[fin_key] if show_take or "사면" not in f[0]]
    words = "".join(f"<div><b>{_e(a)}</b><span>{_e(b)}</span></div>" for a, b in _words)
    faq = "".join(f"<div><b><i>Q</i>{_e(q)}</b><span>{_e(a)}</span></div>" for q, a in _faq)
    steps = "".join(f"<div><i>{i}</i><b>{_e(a)}</b><span>{_e(b)}</span></div>" for i, (a, b) in enumerate(STEPS, 1))
    # 사진 3장은 1장에(숫자만 있으면 시각적 피로가 커서)
    gal = ('<div class="gal">' + "".join(f'<img src="{_e(g)}" alt="">' for g in gallery) + "</div>") if gallery else ""
    page2 = f"""<div class="page">
<div class="top mini"><img src="{logo}" alt="CARFREEOH"><div class="doc"><span>{doc_no} · 2/2</span></div></div>
<div class="p2h">어떤 방식이 맞을까요?</div>
<div class="p2s">금액만큼 중요한 건 타는 방식이에요.<br>할부가 맞으면, 할부가 맞다고 말씀드려요.</div>
<div class="fit">{fit}</div>
<div class="sec">가장 많이 묻는 질문 TOP {len(_faq)}</div>
<div class="faq">{faq}</div>
<div class="sec">알아두면 좋은 단어</div>
<div class="words">{words}</div>
<div class="sec">진행은 이렇게 돼요</div>
<div class="steps">{steps}</div>
<div class="spacer"></div>
{next_html}
</div>"""
    return f"""<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><title>총비용 비교서</title><style>{CSS}</style></head>
<body><div class="page">
<div class="top"><img src="{logo}" alt="CARFREEOH"><div class="doc"><b>총비용 비교서</b><span>{doc_no} · {now.year}년 {now.month}월 {now.day}일</span></div></div>
<div class="car">{car_text}{car_img}</div>
<div class="hero">{hero}</div>
<table>{rows}</table>
{cond_html}
{gal}
<div class="spacer"></div>
{next_html}
</div>
{page2}
</body></html>"""


def build_sheet_pdf(v, **kw):
    """PDF 바이트. 서버에 WeasyPrint가 없으면 None"""
    try:
        from weasyprint import HTML
    except Exception:
        return None
    return HTML(string=build_sheet_html(v, **kw), base_url=str(ROOT)).write_pdf()
