"""영업자용 사이드바 설명 칩 + 개념·고객 질문 가이드(검색형). 프로토타입."""
import html
import re

import streamlit as st

# ---------------------------------------------------------------------------
# 사이드바: 입력칸마다 효과 칩 + 한 줄 설명
# ---------------------------------------------------------------------------
SIDE_CSS = """<style>
.sg-legend{display:flex;gap:6px;flex-wrap:wrap;margin:-4px 0 10px}
.sg-chip{display:inline-flex;align-items:center;gap:3px;font-size:11px;font-weight:800;padding:2px 8px;border-radius:999px;line-height:1.6;white-space:nowrap}
.sg-chip.inst{background:#e8f0ff;color:#1d4ed8}
.sg-chip.rent{background:#fff4e0;color:#b45309}
.sg-chip.neu{background:#f1f5f9;color:#475569}
.sg-hint{position:relative;margin:-8px 0 12px}
.sg-hint .sg-chip{cursor:help}
.sg-hint .sg-tip{position:absolute;left:0;top:calc(100% + 6px);z-index:50;width:230px;padding:9px 11px;border-radius:10px;background:#0f172a;color:#fff!important;-webkit-text-fill-color:#fff!important;font-size:12px!important;font-weight:600;line-height:1.5;box-shadow:0 10px 24px rgba(15,23,42,.25);opacity:0;transform:translateY(-4px);pointer-events:none;transition:opacity .15s,transform .15s}
.sg-hint .sg-tip:before{content:"";position:absolute;left:16px;top:-5px;width:10px;height:10px;background:#0f172a;transform:rotate(45deg)}
.sg-hint:hover .sg-tip{opacity:1;transform:none}
html.caprio-dark .sg-chip.inst{background:#1e2d4d;color:#93c5fd}
html.caprio-dark .sg-chip.rent{background:#3a2a10;color:#fcd34d}
.st-key-ed-guide-btn{display:flex!important;justify-content:flex-end!important;width:100%!important}
html body div.st-key-ed-guide-btn div[data-testid="stButton"] button[data-testid]{white-space:nowrap!important;font-size:13px!important;border-radius:999px!important;font-weight:800!important;border:0!important;color:#fff!important;-webkit-text-fill-color:#fff!important;background:#2563eb!important;padding:6px 16px!important;box-shadow:0 6px 16px rgba(37,99,235,.35)!important}
html body div.st-key-ed-guide-btn div[data-testid="stButton"] button[data-testid] p{color:#fff!important;-webkit-text-fill-color:#fff!important;font-weight:800!important}
html body div.st-key-ed-guide-btn div[data-testid="stButton"] button[data-testid]:hover{background:#1d4ed8!important;transform:translateY(-1px)}
[role="dialog"] [data-testid="stExpander"] details{border:0!important;border-radius:14px!important;background:#f1f5fd!important;margin-bottom:8px;overflow:hidden}
[role="dialog"] [data-testid="stExpander"] summary{padding:13px 16px!important}
[role="dialog"] [data-testid="stExpander"] summary p{font-size:15px!important;font-weight:800!important;color:#0a245d!important;-webkit-text-fill-color:#0a245d!important}
[role="dialog"] [data-testid="stExpander"] summary:hover{background:#e3ecfd!important}
[role="dialog"] [data-testid="stExpander"] details[open]{background:#fff!important;box-shadow:0 0 0 2px #2563eb inset}
[role="dialog"] [data-testid="stExpander"] details[open] summary{background:#2563eb!important}
[role="dialog"] [data-testid="stExpander"] details[open] summary p,[role="dialog"] [data-testid="stExpander"] details[open] summary svg{color:#fff!important;-webkit-text-fill-color:#fff!important;fill:#fff!important}
[role="dialog"] button[data-variant="pills"]{font-weight:800!important;border-width:1.5px!important}
[role="dialog"] button[data-variant="pills"][aria-checked="true"]{background:#2563eb!important;border-color:#2563eb!important;box-shadow:0 4px 12px rgba(37,99,235,.3)}
[role="dialog"] button[data-variant="pills"][aria-checked="true"] p{color:#fff!important;-webkit-text-fill-color:#fff!important}
[role="dialog"] input{border-radius:12px!important;font-size:15px!important}
.st-key-ed-step-quote{position:relative}
.st-key-ed-cartner{position:absolute!important;top:16px;right:20px;width:auto!important;z-index:3}
.st-key-ed-cartner a{border-radius:999px!important;font-size:13px!important;font-weight:800!important;padding:4px 12px!important;min-height:0!important}
.sg-card{padding:4px 2px 2px;margin:0;background:transparent}
.sg-row{display:flex;gap:10px;margin:0 0 10px;font-size:14px;line-height:1.6;color:#0f172a}
.sg-row.lead span{font-size:16px;font-weight:800;color:#0a245d}
.sg-row:last-child{margin-bottom:0}
.sg-row b.k{flex:0 0 78px;font-size:12px;color:#64748b;font-weight:800;padding-top:2px}
.sg-row.num{background:#0a245d;border-radius:12px;padding:10px 12px}
.sg-row.num b.k{color:#9ab8f9}
.sg-row.num span{color:#fff;font-weight:700}
.sg-row.say{background:#fee500;border-radius:12px;padding:10px 12px}
.sg-row.say b.k{color:#3c1e1e}
.sg-row.say span{color:#191919;font-weight:700}
.sg-todo{border:1.5px dashed #f59e0b;border-radius:10px;padding:8px 10px;font-size:13px;color:#b45309;background:#fffbeb}
.sg-cat{font-size:12px;font-weight:800;color:#2563eb;margin:0 0 2px}
p.sg-pv-title,.sg-pv-title{font-size:26px!important;font-weight:800!important;white-space:nowrap;letter-spacing:-.03em;margin:0!important;line-height:1.3!important}
.sg-empty{font-size:13px;color:#64748b;padding:10px 0}
</style>"""

INST = ("inst", "↑ 할부 유리")
RENT = ("rent", "↑ 렌트 유리")

SIDE_HINTS = {
    "corp": (("rent", "체크 시 렌트 유리"), "법인은 할부 차를 팔 때 10% 덜 받는 걸로 계산해요. 그래서 켜면 렌트가 유리해져요."),
    "prepaid": (INST, "먼저 내는 돈이 많을수록 빌리는 돈이 줄어서 할부 이자가 줄어요."),
    "rate": (RENT, "금리가 오를수록 할부 이자가 커져요. 모르면 기본 5.8%로 두세요."),
    "ins": (RENT, "렌트는 보험이 월 납입에 들어 있어요. 고객 보험료가 비쌀수록 렌트가 유리해요."),
    "resale": (INST, "만기 때 할부 차를 팔면 차값의 몇 %를 받을지예요. 높을수록 할부가 유리해요."),
}


def inject_css():
    st.markdown(SIDE_CSS, unsafe_allow_html=True)


def side_legend():
    st.sidebar.markdown(SIDE_CSS, unsafe_allow_html=True)
    show = st.sidebar.toggle("입력칸 설명 보기", value=True, key="sg_show_hints")
    if show:
        st.sidebar.markdown(
            '<div class="sg-legend"><span class="sg-chip inst">↑ 할부 유리</span>'
            '<span class="sg-chip rent">↑ 렌트 유리</span>'
            '<span style="font-size:11px;color:#94a3b8">값을 올리면 어느 쪽이 유리해지는지예요</span></div>',
            unsafe_allow_html=True,
        )
    return show


def side_hint(key):
    (kind, label), text = SIDE_HINTS[key]
    st.sidebar.markdown(
        f'<div class="sg-hint"><span class="sg-chip {kind}">{html.escape(label)} ⓘ</span><div class="sg-tip">{html.escape(text)}</div></div>',
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------------------
# 개념·고객 질문 가이드
# ---------------------------------------------------------------------------
TODO = None  # 정근님이 채울 칸

CONCEPT_CATS = ["돈 내는 방식", "만기 때", "세금·보험", "비교 기준"]
QUESTION_CATS = ["계약 전", "타는 동안", "중간에 그만두면", "끝날 때"]


def _won(v):
    try:
        return f"{int(v):,}원"
    except Exception:
        return "-"


def _man(v):
    try:
        v = int(v)
    except Exception:
        return "-"
    return f"{v / 10000:,.0f}만 원" if v >= 10000 else f"{v:,}원"


CARDS = [
    # ── 개념 ──────────────────────────────────────────
    dict(id="amort", tab="c", cat="돈 내는 방식", title="할부는 매달 어떻게 갚아요?", alias="원리금 균등상환",
         keys="원리금 균등 상환 할부 월납 매달 갚는",
         one="매달 내는 돈은 똑같아요. 그 안에서 처음엔 이자를 많이, 뒤로 갈수록 원금을 많이 갚아요.",
         easy="월급에서 매달 같은 돈이 빠져나가는데, 초반엔 이자 갚는 비중이 크다고 생각하면 돼요.",
         num=lambda c: f"이 계산기는 원금(차값−선납금)을 개월 수로 나눈 금액과, 금리 {c['rate']}%로 계산한 이자 총액을 따로 보여줘요.",
         say="매달 같은 금액 내시고요, 이자는 금리 기준으로 기간 동안 총 얼마인지 따로 보여드릴게요.",
         rel=["interest"]),
    dict(id="interest", tab="c", cat="돈 내는 방식", title="할부 이자는 어떻게 나와요?", alias="할부 이자",
         keys="이자 금리 할부이자 이율",
         one="빌린 돈(차값−선납금)에 금리를 붙여서, 기간 동안 내는 이자를 다 더한 값이에요.",
         easy="같은 차라도 금리가 1%만 달라져도 수십만 원씩 차이 나요. 그래서 금리가 할부 비교의 핵심이에요.",
         num=lambda c: f"지금 금리 {c['rate']}% · 선납금 {_man(c['prepaid'])} 기준으로 계산 중이에요.",
         say="할부는 이자가 따로 붙어서, 금리에 따라 총비용이 꽤 달라져요.",
         rel=["amort", "prepaid"]),
    dict(id="prepaid", tab="c", cat="돈 내는 방식", title="선납금이랑 보증금 뭐가 달라요?", alias="선납금 vs 보증금",
         keys="선납금 선수금 보증금 처음 돌려받 초기비용",
         one="선납금은 먼저 내고 끝이에요(안 돌려받아요). 보증금은 맡겨두고 만기에 돌려받아요.",
         easy="선납금은 월세를 미리 몰아서 내는 거고, 보증금은 전세 보증금이에요.",
         num=lambda c: f"할부 선납금은 지금 {_man(c['prepaid'])}로 들어가 있어요. 많을수록 할부 이자가 줄어요.",
         say="선납금은 월 납입을 줄이려고 먼저 내는 돈이라 안 돌려받으시고, 보증금은 끝나면 돌려받으세요.",
         rel=["interest"]),
    dict(id="return", tab="c", cat="만기 때", title="끝나면 차 돌려줘요? 사요?", alias="반납형·인수형",
         keys="반납 인수 반납형 인수형 만기 끝나면",
         one="반납형은 끝나면 차 돌려주고 끝. 인수형은 정해둔 인수금을 내고 내 차로 가져가요.",
         easy="반납형은 장기 대여, 인수형은 '마지막에 살 수 있는 옵션'이 붙은 대여예요.",
         num=None,
         say="만기 때 반납하셔도 되고, 정해진 금액 내고 인수하셔도 돼요. 둘 다 비교해 드릴게요.",
         rel=["residual", "buytax"]),
    dict(id="residual", tab="c", cat="만기 때", title="만기에 차 사려면 얼마예요?", alias="인수금(잔존가치)",
         keys="잔존가치 인수금 잔가 만기 가격 중고차",
         one="만기 때 이 차가 얼마일지 미리 정해둔 값이에요. 인수하려면 이만큼 내요.",
         easy="중고차 가격을 계약할 때 미리 예약해 두는 거예요.",
         num=lambda c: f"사이드바 '할부 잔존가치'({c['resale']}%)는 다른 거예요. 할부 차를 만기에 팔면 차값의 몇 %를 받을지예요.",
         say="계약하실 때 만기 인수 가격이 정해져 있어서, 그때 시세랑 상관없이 그 금액으로 사실 수 있어요.",
         rel=["return", "buytax", "sell"]),
    dict(id="buytax", tab="c", cat="만기 때", title="차 사면 세금 또 내요?", alias="인수 시 취등록세",
         keys="취득세 취등록세 등록세 인수 세금 7%",
         one="렌트 차는 렌트사 거라서, 만기에 사면 그때 처음 내 차가 되고 세금이 붙어요.",
         easy="중고차 살 때 세금 내는 거랑 같아요. 인수금이 중고차 값이에요.",
         num=lambda c: "인수금 × 7%예요(일반 승용 기준, 경차·전기차는 달라요). 예: 인수금 1,440만 원이면 약 100만 원.",
         say="만기에 사시면 세금이 한 번 나와요. 인수금 기준이라 처음 사실 때보다는 적어요.",
         rel=["acqtax", "residual"]),
    dict(id="acqtax", tab="c", cat="세금·보험", title="취득세는 언제 내요?", alias="취득세",
         keys="취득세 취등록세 세금 처음",
         one="할부는 살 때 차값 기준으로 한 번 내요. 렌트는 렌트사가 내서 월 납입에 들어 있어요.",
         easy="할부는 처음에 큰돈이 한 번 나가고, 렌트는 그게 월 납입에 나눠져 있다고 보면 돼요.",
         num=None,
         say="할부는 처음에 취득세가 따로 나가는데, 렌트는 월 납입에 다 들어 있어요.",
         rel=["buytax"]),
    dict(id="cartax", tab="c", cat="세금·보험", title="자동차세는 누가 내요?", alias="자동차세",
         keys="자동차세 세금 매년",
         one="할부는 내가 매년 내요. 렌트는 월 납입에 들어 있어요. 리스는 상품마다 달라요.",
         easy="렌트는 세금·보험을 렌트사가 다 처리해 주는 '올인원'이에요.",
         num=None,
         say="렌트는 자동차세가 월 납입에 포함돼 있어서 따로 안 내셔도 돼요.",
         rel=["ins"]),
    dict(id="ins", tab="c", cat="세금·보험", title="보험료는 어디에 들어가요?", alias="보험료",
         keys="보험 보험료 자동차보험",
         one="렌트는 월 납입에 보험이 들어 있어요. 할부·리스는 고객이 따로 가입해요.",
         easy="그래서 보험료가 비싼 고객(사회초년생, 첫 차)일수록 렌트가 유리해져요.",
         num=lambda c: f"지금 할부 쪽 보험료는 연 {_won(c['ins'])}로 계산 중이에요.",
         say="렌트는 보험까지 월 납입에 들어 있어서, 따로 보험 드시는 것보다 유리할 수 있어요.",
         rel=["cartax"]),
    dict(id="total", tab="c", cat="비교 기준", title="결국 뭐가 더 싸요?", alias="총 투입 비용",
         keys="총비용 총 투입 비용 비교 싸요 저렴",
         one="기간 동안 나가는 돈을 전부 더해서 비교해요. 월 납입만 보면 틀려요.",
         easy="할부는 선납금+원금+이자+취득세+자동차세+보험료, 렌트는 월 납입×개월(+보증금)이에요.",
         num=None,
         say="월 납입만 보면 헷갈리셔서, 기간 동안 나가는 돈 전부로 비교해 드렸어요.",
         rel=["sell", "real"]),
    dict(id="sell", tab="c", cat="비교 기준", title="할부 차 나중에 팔면요?", alias="만기 차량 매각",
         keys="매각 팔면 중고 잔존 처분",
         one="할부는 만기에 차가 내 거니까, 팔면 받을 돈을 빼고 비교해요.",
         easy="렌트는 돈만 나가고 끝, 할부는 나중에 차를 팔아서 일부를 돌려받는 구조예요.",
         num=lambda c: f"차값 × 할부 잔존가치 {c['resale']}%로 계산해요." + (" 법인은 여기서 10% 덜 받는 걸로 계산해요." if c["corp"] else ""),
         say="할부는 나중에 차를 파시면 이 정도 돌려받으시는 걸로 계산해서 비교했어요.",
         rel=["total", "real"]),
    dict(id="real", tab="c", cat="비교 기준", title="그래서 실제로 드는 돈은요?", alias="실질 비용",
         keys="실질 실제 비용 결론",
         one="총 투입 비용에서 팔아서 받는 돈을 뺀 게 실제로 쓴 돈이에요.",
         easy="렌트 = 낸 돈 그대로, 할부 = 낸 돈 − 중고로 판 돈. 이 둘을 비교하면 돼요.",
         num=None,
         say="낸 돈에서 나중에 돌려받는 돈까지 빼서, 실제로 쓰시는 돈으로 비교해 드렸어요.",
         rel=["total", "sell"]),
    # ── 고객 질문 ──────────────────────────────────────
    dict(id="q_cheap", tab="q", cat="계약 전", title="할부가 더 싼 거 아니에요?", alias="",
         keys="할부 싸 저렴 비교 이득",
         one="고객마다 달라요. 그래서 총비용으로 솔직하게 비교해서 보여드리는 게 우리 방식이에요.",
         easy="금리·보험료·되팔 값에 따라 할부가 맞는 고객도 있어요. 그땐 할부가 맞다고 말해도 돼요.",
         num=None,
         say="고객님 조건에 따라 달라서요, 할부랑 렌트 총비용을 같이 놓고 비교해 드릴게요.",
         rel=["total", "real"]),
    dict(id="q_loan", tab="q", cat="계약 전", title="렌트하면 대출 한도 줄어요?", alias="",
         keys="대출 한도 부채 DSR 신용",
         one="렌트는 빌려 타는 임대 상품이라 대출로 안 잡혀요.",
         easy="집 월세 산다고 대출 한도 줄지 않는 거랑 같아요.",
         num=None,
         say="렌트는 임대 상품이라 대출로 잡히지 않아요. 대출 한도에는 영향 없어요.",
         rel=[]),
    dict(id="q_credit", tab="q", cat="계약 전", title="신용점수 낮아도 돼요?", alias="",
         keys="신용 점수 심사 등급 승인",
         one=TODO, easy=TODO, num=None, say=TODO, rel=[]),
    dict(id="q_career", tab="q", cat="타는 동안", title="렌트 쓰면 보험 경력 끊겨요?", alias="",
         keys="보험 경력 가입경력 할증 첫차",
         one="안 끊겨요. 장기렌트 기간도 보험 가입경력으로 인정돼요(최대 3년).",
         easy="나중에 내 보험 들 때 렌트사 계약 확인서를 보험사에 내면 돼요. 사고 이력은 안 넘어가요.",
         num=None,
         say="장기렌트 기간도 보험 경력으로 인정돼요. 나중에 확인서만 보험사에 내시면 돼요.",
         rel=["ins"]),
    dict(id="q_accident", tab="q", cat="타는 동안", title="사고 나면 어떻게 돼요?", alias="",
         keys="사고 면책금 수리 보험처리",
         one=TODO, easy=TODO, num=None, say=TODO, rel=["ins"]),
    dict(id="q_maint", tab="q", cat="타는 동안", title="정비도 해줘요?", alias="",
         keys="정비 엔진오일 소모품 수리 관리",
         one="상품마다 달라요. 정비가 포함된 상품도 있어요.",
         easy=TODO, num=None, say=TODO, rel=[]),
    dict(id="q_cancel", tab="q", cat="중간에 그만두면", title="중간에 그만두면 위약금 있어요?", alias="",
         keys="위약금 중도해지 해지 그만 해약",
         one="위약금은 금융사·상품마다 다 달라요.",
         easy="위약금 없이 반납할 수 있는 자율반납 상품도 있어요. 불안해하는 고객이면 그쪽으로 찾아주세요.",
         num=None,
         say="위약금은 상품마다 달라서요, 원하시면 위약금 없이 반납되는 상품으로 찾아드릴게요.",
         rel=["q_free"]),
    dict(id="q_free", tab="q", cat="중간에 그만두면", title="자율반납 상품이 뭐예요?", alias="",
         keys="자율반납 반납 위약금 없는",
         one="정해진 시점 이후엔 위약금 없이 차를 돌려줄 수 있는 상품이에요.",
         easy=TODO, num=None,
         say="중간에 상황 바뀌어도 부담 없이 반납할 수 있는 상품도 있어요.",
         rel=["q_cancel"]),
    dict(id="q_buytax", tab="q", cat="끝날 때", title="만기에 사면 세금 또 내요?", alias="",
         keys="인수 세금 취득세 취등록세",
         one="네, 인수금 기준으로 취득세가 한 번 나와요(일반 승용 7%).",
         easy="렌트 차는 렌트사 이름이라, 살 때 처음 내 이름이 되면서 세금이 붙어요.",
         num=None,
         say="만기에 사시면 세금이 한 번 나와요. 인수금 기준이라 처음 살 때보다는 적어요.",
         rel=["buytax"]),
    dict(id="q_damage", tab="q", cat="끝날 때", title="반납할 때 흠집·주행거리는요?", alias="",
         keys="반납 흠집 주행거리 초과 원상복구 감가",
         one=TODO, easy=TODO, num=None, say=TODO, rel=["return"]),
]
BY_ID = {c["id"]: c for c in CARDS}


def _norm(s):
    return re.sub(r"\s+", "", str(s or "")).lower()


def _match(card, q):
    hay = _norm(" ".join(str(card.get(k) or "") for k in ("title", "alias", "keys", "one", "easy", "say", "cat")))
    toks = [t for t in re.split(r"\s+", q.strip().lower()) if t]
    return all(_norm(t) in hay for t in toks)


def _row(label, text, cls=""):
    if text is TODO:
        return f'<div class="sg-row"><b class="k">{label}</b><div class="sg-todo">정근님이 채울 칸</div></div>'
    return f'<div class="sg-row {cls}"><b class="k">{label}</b><span>{html.escape(text)}</span></div>'


def _render_card(card, ctx, show_cat=False):
    head = card["title"] + (f"  ·  {card['alias']}" if card.get("alias") else "")
    if any(card.get(k) is TODO for k in ("one", "easy", "say")):
        head += "  ✎"
    with st.expander(head):
        rows = []
        if show_cat:
            rows.append(f'<div class="sg-cat">{"📘 개념" if card["tab"] == "c" else "💬 고객 질문"} · {html.escape(card["cat"])}</div>')
        rows.append(_row("한 줄로", card["one"], "lead"))
        rows.append(_row("쉽게 말하면", card["easy"]))
        if card.get("num"):
            try:
                rows.append(_row("이 견적에선", card["num"](ctx), "num"))
            except Exception:
                pass
        rows.append(_row("고객이 물으면", card["say"], "say"))
        st.markdown(f'<div class="sg-card">{"".join(rows)}</div>', unsafe_allow_html=True)
        rel = [BY_ID[r] for r in card.get("rel", []) if r in BY_ID]
        if rel:
            st.caption("같이 보면 좋아요: " + " · ".join(r["title"] for r in rel))


@st.dialog("📘 개념·고객 질문", width="large")
def _guide_dialog(ctx):
    st.markdown(SIDE_CSS, unsafe_allow_html=True)
    q = st.text_input("검색", key="sg_q", placeholder="예: 취득세, 위약금, 보험 경력", label_visibility="collapsed")
    if q.strip():
        hits = [c for c in CARDS if _match(c, q)]
        if not hits:
            st.markdown('<div class="sg-empty">찾는 내용이 없어요. 정근님께 질문을 남겨 주세요. 자주 나오는 질문은 카드로 추가돼요.</div>', unsafe_allow_html=True)
        for c in hits:
            _render_card(c, ctx, show_cat=True)
        return
    tab_c, tab_q = st.tabs(["📘 개념", "💬 고객 질문"])
    for tab, kind, cats in ((tab_c, "c", CONCEPT_CATS), (tab_q, "q", QUESTION_CATS)):
        with tab:
            cat = st.pills("대항목", cats, default=cats[0], key=f"sg_cat_{kind}", label_visibility="collapsed") or cats[0]
            for c in CARDS:
                if c["tab"] == kind and c["cat"] == cat:
                    _render_card(c, ctx)


def guide_button(ctx):
    if st.button("📘 개념·고객 질문", key="ed-guide-btn"):
        _guide_dialog(ctx)
