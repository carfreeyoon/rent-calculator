"""총비용 비교서(A4 한 장) — 고객 화면 섹션 켜고 끄기와 상관없이 항상 같은 구성으로 만든다."""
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
body{font-family:"Pretendard","Noto Sans CJK KR","Noto Sans KR","Apple SD Gothic Neo",sans-serif;color:#111;letter-spacing:-.02em}
.page{position:relative;width:210mm;height:297mm;overflow:hidden;padding:14mm 16mm 11mm;display:flex;flex-direction:column}
.top{display:flex;justify-content:space-between;align-items:flex-end;padding-bottom:10px;border-bottom:2px solid #111}
.top img{height:32px}
.top .doc{text-align:right}.top .doc b{display:block;font-size:21px;font-weight:800}.top .doc span{font-size:10.5px;color:#9aa0a8;white-space:nowrap}
.car{display:flex;justify-content:space-between;align-items:center;margin:12px 0 10px;min-height:26mm}
.car small{font-size:12px;color:#6b7079}
.car h1{font-size:27px;font-weight:800;margin:6px 0 6px;letter-spacing:-.045em}
.car h1 em{font-style:normal;font-size:15px;font-weight:700;color:#6b7079;margin-left:6px}
.car p{font-size:12px;color:#8a8f98;white-space:nowrap}
.car > div{flex:1}
.car img{width:52mm;height:26mm;object-fit:contain}
.hero{background:#f4f4f2;border-radius:18px;padding:13px 20px;display:flex}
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
table{width:100%;border-collapse:collapse;font-size:12.5px}
th{font-size:11px;font-weight:700;text-align:right;padding:0 0 6px;width:30%}th:first-child{text-align:left;width:40%}
td{padding:4px 0;border-top:1px solid #ededed;text-align:right;font-weight:700}
td:first-child{text-align:left;color:#4b5058;font-weight:500}
td.dim{color:#a3a8b0;font-weight:600}
tr.grp td{padding:9px 0 2px;border-top:0;font-size:11px;font-weight:800;color:#9aa0a8}
tr.sum td{border-top:1.5px solid #111;font-weight:800;color:#111;font-size:14.5px;padding:8px 0}
tr.sum td.c-fin{color:#1f4fd8}tr.sum td.c-inst{color:#0d8a6a}
.cond{display:flex;align-items:center;gap:10px;font-size:10px;color:#6b7079;margin-top:10px;background:#f6f6f4;border-radius:10px;padding:8px 12px}
.cond span{white-space:nowrap}.cond span+i+span{white-space:normal}
.cond b{font-weight:800;color:#111;margin-right:6px}
.cond .sep{width:1px;height:12px;background:#cfd2d7}
.note{font-size:10px;color:#9aa0a8;margin-top:6px}
.gal{display:flex;gap:8px;margin-top:10px}
.gal img{flex:1;width:0;height:22mm;object-fit:cover;border-radius:10px}
.spacer{flex:1 1 auto}
.next{margin-top:12px}
.next h3{font-size:11px;color:#9aa0a8;font-weight:800;margin-bottom:7px}
.next .row{display:flex;gap:10px}
.next .card{flex:1;border:1px solid #e3e3df;border-radius:14px;padding:10px 14px;display:flex;justify-content:space-between;align-items:center;gap:10px}
.next .card b{display:block;font-size:13px;font-weight:800}
.next .card small{display:block;font-size:10.5px;color:#8a8f98;margin-top:3px;white-space:nowrap}
.next .btn{white-space:nowrap;text-decoration:none;font-size:11.5px;font-weight:800;padding:8px 13px;border-radius:99px;background:#111;color:#fff}
.next .btn.line{background:#fff;color:#111;border:1.5px solid #111}
.next p{font-size:10px;color:#9aa0a8;margin-top:8px;text-align:right}
"""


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
            + (f'<div class="why">{_e(why)}</div>' if why else "") + "</div>")


def build_sheet_html(v, *, photos=None, link="", staff_name="", staff_phone="", now=None):
    now = now or datetime.now(KST)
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

    hero = (_scenario("만기 때 돌려주면", t["inst_ret"], t["fin_ret"], fin_word,
                      "할부는 끝날 때 차를 팔아 돌려받는 돈이 있어요.",
                      f"{fin_word}는 보험료·자동차세가 월 납입에 들어 있어요." if not lease else "")
            + _scenario("만기 때 차를 사면", t["inst_take"], t["fin_take"], fin_word,
                        f"{fin_word}는 인수금에 인수할 때 세금이 더해져요.",
                        "할부는 이자와 세금·보험료가 따로 들어요."))

    def win(a, b):
        return ("c-inst", "") if a + 10000 <= b else ("", "c-fin") if b + 10000 <= a else ("", "")

    r_i, r_f = win(t["inst_ret"], t["fin_ret"])
    k_i, k_f = win(t["inst_take"], t["fin_take"])
    tax_ins = v["reg_tax"] + v["total_tax"] + v["total_ins"]
    fin_tax_cell = f'<td>{_w(t["fin_extra"])}</td>' if t["fin_extra"] else '<td class="dim">월 납입에 포함</td>'
    rows = f"""
<tr><th></th><th class="c-inst">할부</th><th class="c-fin">{fin_word}</th></tr>
<tr><td>처음 내는 돈</td><td>{_w(v['installment_prepaid'])}</td><td>{_w(v['rent_deposit'])}</td></tr>
<tr><td>매달 내는 돈</td><td>{_w(v['inst_monthly_pay'])}</td><td>{_w(v['rent_monthly_pay'])}</td></tr>
<tr><td>할부 이자</td><td>{_w(v['installment_interest'])}</td><td class="dim">없음</td></tr>
<tr><td>세금 · 보험료</td><td>{_w(tax_ins)}</td>{fin_tax_cell}</tr>
<tr class="grp"><td colspan="3">만기 때 돌려주면</td></tr>
<tr><td>차를 팔아 돌려받는 돈</td><td>−{_w(v['car_sell_value'])}</td><td class="dim">—</td></tr>
<tr class="sum"><td>총비용</td><td class="{r_i}">{_w(t['inst_ret'])}</td><td class="{r_f}">{_w(t['fin_ret'])}</td></tr>
<tr class="grp"><td colspan="3">만기 때 차를 사면</td></tr>
<tr><td>인수금 + 인수할 때 세금</td><td class="dim">—</td><td>{_w(v['rent_takeover_price'] + v['rent_takeover_tax'])}</td></tr>
<tr class="sum"><td>총비용</td><td class="{k_i}">{_w(t['inst_take'])}</td><td class="{k_f}">{_w(t['fin_take'])}</td></tr>"""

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
    cond_html = (f'<div class="cond"><span><b>공통</b>{" · ".join(common)}</span><i class="sep"></i>'
                 f'<span><b>할부 조건</b>{" · ".join(inst)}</span></div>')

    car_text = (f'<div><small>{_e(v.get("customer_name") or "고객")}님을 위해 할부와 {fin_word}를 비교했어요.</small>'
                f'<h1>{_e(title)}{f"<em>{_e(trim)}</em>" if trim else ""}</h1>'
                f'<p>{_e(spec_line + " · " if spec_line else "")}차량가 {_w(price)}</p></div>')
    car_img = f'<img src="{_e(hero_img)}" alt="">' if hero_img else ""
    gal = ('<div class="gal">' + "".join(f'<img src="{_e(g)}" alt="">' for g in gallery) + "</div>") if gallery else ""
    photo_note = " 사진은 참고용이라 실제 차와 다를 수 있어요." if (hero_img or gallery) else ""
    phone = "".join(ch for ch in str(staff_phone or "") if ch.isdigit() or ch == "+")
    cards = []
    if link.startswith("https://"):
        cards.append(f'<div class="card"><div><b>조건을 바꿔보고 싶다면</b><small>금리·보험료를 바꾸면 다시 계산돼요.</small></div>'
                     f'<a class="btn" href="{_e(link)}">직접 바꿔보기 →</a></div>')
    if phone:
        cards.append(f'<div class="card"><div><b>궁금한 점은 편하게</b><small>{_e(staff_name or "담당자")} · {_e(staff_phone)}</small></div>'
                     f'<a class="btn line" href="tel:{_e(phone)}">전화하기</a></div>')
    next_html = ('<div class="next"><h3>다음에 할 수 있는 것</h3><div class="row">' + "".join(cards) + '</div>'
                 '<p>할부가 맞으면 할부가 맞다고 말씀드려요.</p></div>') if cards else ""
    doc_no = now.strftime("C-%y%m%d-%H%M")
    return f"""<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><title>총비용 비교서</title><style>{CSS}</style></head>
<body><div class="page">
<div class="top"><img src="{logo}" alt="CARFREEOH"><div class="doc"><b>총비용 비교서</b><span>{doc_no} · {now.year}년 {now.month}월 {now.day}일</span></div></div>
<div class="car">{car_text}{car_img}</div>
<div class="hero">{hero}</div>
<div class="lab">{months}개월 동안 드는 돈</div>
<table>{rows}</table>
{cond_html}
<div class="note">심사 전 예상 금액이에요. 금리는 신용점수와 금융사에 따라 달라져요.{photo_note}</div>
{gal}
<div class="spacer"></div>
{next_html}
</div></body></html>"""


def build_sheet_pdf(v, **kw):
    """PDF 바이트. 서버에 WeasyPrint가 없으면 None"""
    try:
        from weasyprint import HTML
    except Exception:
        return None
    return HTML(string=build_sheet_html(v, **kw), base_url=str(ROOT)).write_pdf()
