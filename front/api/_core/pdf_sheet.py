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
body{--fin:#185bf0;--fin-bg:#ecf2ff;word-break:keep-all;font-family:"Pretendard","Noto Sans CJK KR","Noto Sans KR","Apple SD Gothic Neo",sans-serif;color:#111;letter-spacing:-.02em}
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
.hero{background:#f2f3f5;border-radius:18px;padding:15px 20px;display:flex}
.sc{flex:1}.sc+.sc{border-left:1px solid #deded9;padding-left:20px}.sc:first-child{padding-right:20px}
.sc .q{font-size:12px;color:#6b7079;font-weight:700}
.sc .ans{font-size:20px;font-weight:800;margin:4px 0 10px;letter-spacing:-.04em;line-height:1.3}
.sc .ans b{font-size:30px}
.c-fin{color:var(--fin)}.c-inst{color:#f2682f}
.bar{display:flex;align-items:center;gap:8px;font-size:11.5px;margin-top:7px}
.bar span{width:28px;font-weight:700}
.bar .track{flex:1}
.bar i{display:block;height:9px;border-radius:9px;background:var(--fin)}
.bar .c-inst+.track i{background:#ffb08c}
.why{font-size:10.5px;color:#8a8f98;margin-top:8px}
.lab{font-size:11px;color:#9aa0a8;font-weight:700;margin:12px 0 4px}
table{width:100%;border-collapse:collapse;font-size:12.5px;margin-top:16px}
th{font-size:11.5px;font-weight:800;text-align:right;padding:0 0 7px;width:30%;vertical-align:bottom}th:first-child{text-align:left;width:40%}
th .lb{display:block;font-size:13px;color:#111;font-weight:800}th .lb small{display:block;font-size:10px;color:#9aa0a8;font-weight:600;margin-top:2px}
td{padding:6px 0;border-top:1px solid #ededed;text-align:right;font-weight:700}
td:first-child{text-align:left;color:#4b5058;font-weight:500}
td small{display:block;font-size:10px;color:#6b7079;font-weight:500;margin-top:1px}
td.dim{color:#a3a8b0;font-weight:600}
tr.grp td{padding:9px 0 2px;border-top:0;font-size:11px;font-weight:800;color:#9aa0a8}
tr.sum td{border-top:1.5px solid #111;font-weight:800;color:#111;font-size:14.5px;padding:9px 0}
tr.sum td:first-child{font-size:13px}tr.sum td:first-child small{font-size:11px;color:#6b7079;font-weight:700;margin-left:5px}
tr.sum td.c-fin{color:var(--fin)}tr.sum td.c-inst{color:#f2682f}
.cond{font-size:12.5px;color:#4b5058;margin-top:14px;background:#f2f3f5;border-radius:10px;padding:8px 14px;line-height:1.7}
.cond .ln{display:block}.cond b{display:inline-block;width:17mm}
.cond s{text-decoration:none;white-space:nowrap}
.cond em{font-style:normal;color:#8a8f98;margin-left:10px;white-space:nowrap}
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
.next .btn{display:inline-block;white-space:nowrap;text-decoration:none;font-size:11.5px;font-weight:800;padding:8px 13px;border-radius:99px;background:#111;color:#fff}
.next .btn.line{background:#fff;color:#111;border:1.5px solid #111}
.next p{font-size:10px;color:#9aa0a8;margin-top:8px;text-align:right}
.next .plain{display:flex;justify-content:space-between;gap:12px;text-align:left;margin-top:6px;font-size:9.5px;color:#8a8f98}
.next .plain span{white-space:nowrap}
.imgfoot{border-top:1px solid #e3e3df;padding-top:12px;line-height:1.6}
.imgfoot b{display:block;font-size:13.5px;font-weight:800;color:#111;letter-spacing:-.03em}
.imgfoot span{display:block;font-size:12px;color:#6b7079;font-weight:600}
body.lease{--fin:#6a3fd6;--fin-bg:#f1ebff}
.eye{font-size:11.5px;font-weight:700;color:#185bf0;margin:10px 0 0}
.eye+.p2h{margin-top:2px}
.fit li{padding:2px 0 2px 18px!important}
.fit li b{display:block;font-size:12px;font-weight:800;color:#111;line-height:1.35}
.fit li span{display:block;font-size:10.5px;font-weight:500;color:#4b5058;line-height:1.35}
.fit .m b{color:#15181f;margin-right:6px;font-weight:800}
table.diff{margin-top:4px;font-size:11.5px}
table.diff th{text-align:left;width:auto;font-size:12px;padding:0 8px 5px 0}
table.diff td{text-align:left;font-weight:600;color:#33373d;padding:7px 8px 2px 0;vertical-align:top;line-height:1.45;width:35%}
table.diff td.k{width:30%}
table.diff td.k i{display:inline-block;white-space:nowrap;font-style:normal;font-size:10px;font-weight:700;color:#4b5058;background:#eef0f3;border-radius:5px;padding:1px 6px;margin-bottom:3px}
table.diff td.k b{display:block;font-size:12px;font-weight:800;color:#111}
table.diff tr.tip td{border-top:0;padding:2px 0 7px;font-size:10.5px;color:#8a8f98;font-weight:500}
/* 2장: 이해를 돕는 내용 */
.p2h,.p2s,.sec{line-height:1.3}
.page+.page{page-break-before:always}
.top.mini{border-bottom-width:1px}.top.mini img{height:24px}.top.mini .doc span{font-size:10px}
.p2h{font-size:22px;font-weight:800;letter-spacing:-.045em;margin:14px 0 2px}
.p2s{font-size:14px;color:#3d4249;font-weight:600;margin:0 0 11px;letter-spacing:-.03em}
.fit{display:flex;gap:10px}
.fit .box{flex:1;border-radius:16px;padding:12px 16px;background:#f2f3f5}
.fit .box.inst{background:#fff4ec}.fit .box.fin{background:var(--fin-bg)}
.fit h4{font-size:14px;font-weight:800;margin-bottom:4px}
.fit ul{list-style:none}
.fit li{font-size:12px;font-weight:600;color:#33373d;padding:3px 0 3px 20px;position:relative}
.fit li:before{content:"✓";position:absolute;left:0;font-weight:800}
.fit .inst li:before{color:#f2682f}.fit .fin li:before{color:var(--fin)}
.fit .box{position:relative;padding-bottom:50px!important}
.fit .m{position:absolute;left:14px;right:14px;bottom:12px;font-size:11px;color:#374151;font-weight:600;margin:0;line-height:1.5;padding:7px 11px;border-radius:10px;background:#fff}
.sec{font-size:13.5px;color:#111;font-weight:800;margin:13px 0 5px;letter-spacing:-.03em}
.gal2{display:flex;gap:8px}
.gal2 img{flex:1;width:0;height:22mm;object-fit:cover;border-radius:12px}
.foot{display:flex;justify-content:space-between;align-items:center;border-top:1px solid #ededed;padding-top:10px;font-size:11px;color:#6b7079}
.foot b{color:#111;font-weight:800}
.foot a{color:#111;font-weight:800;text-decoration:none;white-space:nowrap}
"""

# 2장에 쓰는 글: 고객 화면 '선택 가이드'와 영업 가이드의 쉬운 설명을 그대로 가져온다
FIT = {  # 고객 화면 사이트 '두 장 카드'와 같은 글 (customer_v2.SITE_DUO)
    "inst": ("할부가 맞아요", [("목돈이 부담되지 않을 때", "선수금을 넣으면 이자가 줄어 총비용이 줄어요"), ("차량 개조가 필요할 때", "캠핑·적재용 개조도 자유롭게"),
                         ("무사고로 아껴 탈 자신이 있다면", "팔 때 중고값을 지킬 수 있어요"), ("오래 탈 때", "다 갚은 뒤엔 유지비만 들어요")],
             "취득세·이자가 처음부터 붙고, 감가는 내 몫이에요"),
    "rent": ("렌트가 맞아요", [("목돈·대출 한도가 걱정될 때", "초기비용 0원, 대출 한도에 영향 없어요"), ("세금·보험 챙기기가 복잡할 때", "렌트료에 모두 포함돼요"),
                          ("사고가 걱정될 때", "내 보험료는 할증이 없어요"), ("감가가 걱정될 때", "감가 걱정 없이 반납할 수 있어요")],
             "'하·허·호' 렌터카 번호판을 달아요"),
    "lease": ("리스가 맞아요", [("목돈이 부담될 때", "취등록세를 처음에 한 번에 내지 않고 리스료에 나눠 내요"),
                           ("몇 년 타고 바꿀 때", "정해 둔 금액으로 반납하면 끝,\n중고 시세가 떨어져도 내 손해가 아니에요"),
                           ("사업자라면", "리스료 한 줄로 비용처리, 팔 때 내는 부가세도 없어요")],
              "약정거리를 넘거나 중간에 해지하면 추가금이 있어요"),
}
# 2장 '뭐가 다를까요?': 고객 화면 사이트 고민 카드와 같은 글 (customer_v2._apply_site_view)
DIFF = {
    "rent": [("재무·신용", "대출 계획이 있다면", "부채로 잡혀요\n차량가에 따라 건보료가 오를 수 있어요\n(4천만 원 이상)", "부채·자산으로 잡히지 않아요",
              "대출 계획이 없다면 이 차이는 크지 않아요."),
             ("비용", "처음 드는 돈과 매년 챙길 것", "취등록세 목돈\n세금·보험은 매년 따로", "0원부터 시작\n세금·보험은 월 납입금에",
              "렌트는 이 돈이 월 납입금에 들어 있어요."),
             ("보험·사고", "사고가 나면", "다음 해 보험료 할증\n사고 이력이 남아요", "내 차 수리는 면책금만\n할증·이력 없어요",
              "렌트 이용 기간도 보험 경력으로 인정돼요."),
             ("사업자·법인", "비용처리를 생각한다면", "감가상각비·이자·유지비 나눠서\n팔 때 부가세 10%", "월 렌트료 한 줄이면 끝\n반납하면 팔 일이 없어요",
              "비용으로 인정되는 한도는 둘 다 같아요.")],
    "lease": [("비용", "처음 드는 돈", "취등록세(차값의 약 7%)를\n처음에 한 번에", "리스료에 나눠서",
               "차값이 클수록 처음 내는 취등록세 목돈이 커져요."),
              ("만기", "다 타고 나면", "계속 내 차\n중고 시세가 떨어진 만큼 내 몫", "정해 둔 금액으로 반납하거나 인수\n인수하면 그때 취등록세",
               "몇 년 타고 바꿀 생각이면 리스가 편해요."),
              ("사업자·법인", "비용처리를 생각한다면", "감가상각비·이자·유지비 나눠서\n팔 때 부가세 10%", "리스료 한 줄이면 끝",
               "비용으로 인정되는 한도는 둘 다 같아요."),
              ("같은 점", "둘이 같은 것", "일반 번호판\n내 명의 보험", "일반 번호판\n내 명의 보험",
               "대출 한도에는 둘 다 영향을 줄 수 있어요.")],
}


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
                         "할부는 이자와 취등록세·보험료·자동차세가 따로 들어요.") if show_take else ""))

    def win(a, b):
        return ("c-inst", "") if a + 10000 <= b else ("", "c-fin") if b + 10000 <= a else ("", "")

    r_i, r_f = win(t["inst_ret"], t["fin_ret"])
    k_i, k_f = win(t["inst_take"], t["fin_take"])
    fin_tax_cell = f'<td>{_w(t["fin_extra"])}</td>' if t["fin_extra"] else '<td class="dim">월 납입에 포함</td>'
    rows = f"""
<tr><th><span class="lb">{months}개월 동안 드는 돈<small>심사 전 예상 금액</small></span></th><th class="c-inst">할부</th><th class="c-fin">{fin_word}</th></tr>
<tr><td>처음 내는 돈</td><td>{_w(v['installment_prepaid'] + v['reg_tax'])}<small>{(f"선납금 {v['installment_prepaid']:,} + " if v['installment_prepaid'] else "") + f"취등록세 {v['reg_tax']:,}"}</small></td><td>{_w(v['rent_deposit'])}{f"<small>선납금 {v['rent_deposit']:,}</small>" if v['rent_deposit'] else ""}</td></tr>
<tr><td>매달 내는 돈</td><td>{_w(round((v['inst_monthly_pay'] * months + v['installment_interest']) / months))}</td><td>{_w(v['rent_monthly_pay'])}</td></tr>
<tr><td>└ 이 중 이자</td><td>{_w(v['installment_interest'])}</td><td class="dim">없음</td></tr>
<tr><td>보험료 · 자동차세<small>매년</small></td><td>{_w(v['total_tax'] + v['total_ins'])}</td>{fin_tax_cell}</tr>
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
                     f'<span><a class="btn" href="{_e(link)}">직접 바꿔보기 →</a></span></div>')
    if phone:
        cards.append(f'<div class="card"><div><b>궁금한 점은 편하게</b><small>{_e(staff_name or "담당자")} · {_e(staff_phone)}</small></div>'
                     f'<span><a class="btn line" href="tel:{_e(phone)}">전화하기</a></span></div>')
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
        f'<div class="box {cls}"><h4 class="c-{cls}">{_e(FIT[key][0])}</h4><ul>' + "".join(f"<li><b>{_e(a)}</b><span>{_e(b).replace(chr(10), '<br>')}</span></li>" for a, b in FIT[key][1])
        + f'</ul><div class="m"><b>대신</b>{_e(FIT[key][2])}</div></div>'
        for key, cls in [("inst", "inst"), (fin_key, "fin")])
    br = lambda t: _e(t).replace("\n", "<br>")
    diff = "".join(f'<tr><td class="k"><i>{_e(tag)}</i><b>{_e(t)}</b></td><td>{br(a)}</td><td>{br(b)}</td></tr>'
                   f'<tr class="tip"><td></td><td colspan="2">{_e(tip)}</td></tr>' for tag, t, a, b, tip in DIFF[fin_key])
    # 사진 3장은 1장에(숫자만 있으면 시각적 피로가 커서)
    gal = ('<div class="gal">' + "".join(f'<img src="{_e(g)}" alt="">' for g in gallery) + "</div>") if gallery else ""
    page2 = f"""<div class="page">
<div class="top mini"><img src="{logo}" alt="CARFREEOH"><div class="doc"><span>{doc_no} · 2/2</span></div></div>
<div class="eye">차를 타는 또 하나의 방법</div>
<div class="p2h">{"리스" if lease else "장기렌트"}, 나에게 맞을까요?</div>
<div class="p2s">금액만큼 중요한 건 타는 방식이에요.<br>할부가 맞으면, 할부가 맞다고 말씀드려요.</div>
<div class="fit">{fit}</div>
<div class="sec">할부랑 {fin_word}, 뭐가 다를까요?</div>
<table class="diff"><tr><th></th><th class="c-inst">할부</th><th class="c-fin">{fin_word}</th></tr>{diff}</table>
<div class="spacer"></div>
{next_html}
</div>"""
    return f"""<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><title>총비용 비교서</title><style>{CSS}</style></head>
<body class="{"lease" if lease else ""}"><div class="page">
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
