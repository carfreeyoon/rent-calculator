"""영업자 화면(편집 화면) 전용 UI: 진행 단계 카드, 응원 문구, 모션, 파란 톤 테마.

계산·공유 형식·카톡 문구에는 손대지 않는다. 화면 배치와 스타일만 담당한다.
"""
import html
import streamlit as st
import streamlit.components.v1 as components

STEPS = [
    ("name", "고객 이름"),
    ("contact", "담당자"),
    ("quote", "견적 넣기"),
    ("send", "저장하고 보내기"),
]

EDITOR_CSS = """
<style>
:root{--ed-blue:#2563eb;--ed-blue2:#3b82f6;--ed-sky:#60a5fa;--ed-card:#ffffff;--ed-line:#e3e9f2;--ed-ink:#0f172a;--ed-sub:#64748b;--ed-soft:#eff5ff;--ed-glow:rgba(37,99,235,.28)}
html.caprio-dark{--ed-card:#111827;--ed-line:#263244;--ed-ink:#f1f5f9;--ed-sub:#94a3b8;--ed-soft:#14213a;--ed-glow:rgba(96,165,250,.32)}
@keyframes edUp{from{opacity:0;transform:translateY(14px)}to{opacity:1;transform:none}}
@keyframes edPop{0%{transform:scale(.4)}60%{transform:scale(1.18)}100%{transform:scale(1)}}
@keyframes edShine{from{background-position:-200px 0}to{background-position:200px 0}}
@keyframes edPulse{0%,100%{box-shadow:0 0 0 0 var(--ed-glow)}50%{box-shadow:0 0 0 7px transparent}}
@keyframes edFloat{0%,100%{transform:translateY(0)}50%{transform:translateY(-3px)}}
@media (prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}
/* 단계 카드 */
div[class*="st-key-ed-step-"]{background:var(--ed-card)!important;border:1px solid var(--ed-line)!important;border-radius:18px!important;padding:20px 22px 16px!important;margin-bottom:14px!important;animation:edUp .55s cubic-bezier(.2,.8,.2,1) both;transition:box-shadow .25s,border-color .25s,transform .25s}
div[class*="st-key-ed-step-"]:hover{box-shadow:0 10px 28px rgba(15,23,42,.08)}
.st-key-ed-legacy-tables{display:none!important}.ed-staff{display:flex;align-items:center;gap:7px;font-size:12px;font-weight:800;color:var(--ed-sub);margin:0 0 10px}.ed-staff i{width:7px;height:7px;border-radius:50%;background:#22c55e}.st-key-ed-send-side{background:var(--ed-card);border:1px solid var(--ed-line);border-radius:16px;padding:14px 14px 10px;margin:0 0 18px;box-shadow:0 8px 22px rgba(15,23,42,.06)}.st-key-ed-send-side .quote-history-title{display:none}.st-key-ed-step-who{animation-delay:0s!important}.st-key-ed-step-quote{animation-delay:.05s!important}.st-key-ed-step-cond{animation-delay:.12s!important}
.st-key-ed-step-compose{animation-delay:.19s!important}.st-key-ed-step-send{animation-delay:.26s!important}
.ed-head{display:flex;align-items:center;gap:12px;margin:0 0 6px}
.ed-num{flex:none;width:30px;height:30px;border-radius:10px;display:grid;place-items:center;font-weight:900;font-size:13px;background:var(--ed-soft);color:var(--ed-blue)}
.ed-num.done{background:var(--ed-blue);color:#fff;animation:edPop .45s cubic-bezier(.2,.8,.2,1)}
.ed-title{font-size:18px;font-weight:900;color:var(--ed-ink);letter-spacing:-.3px}
.ed-sub{font-size:13px;color:var(--ed-sub);margin:0 0 12px 42px}
.ed-badge{margin-left:auto;font-size:12px;font-weight:800;padding:4px 10px;border-radius:99px;background:var(--ed-soft);color:var(--ed-blue)}
.ed-badge.done{background:#dcfce7;color:#15803d}
html.caprio-dark .ed-badge.done{background:#0f2e1c;color:#4ade80}
/* 진행 히어로 */
.ed-hero{position:relative;overflow:hidden;border-radius:20px;padding:20px 22px 18px;margin:0 0 16px;color:#fff;background:linear-gradient(120deg,#1d4ed8,#2563eb 45%,#3b82f6);box-shadow:0 14px 34px rgba(37,99,235,.25);animation:edUp .5s cubic-bezier(.2,.8,.2,1) both}
.ed-hero:after{content:"";position:absolute;right:-40px;top:-60px;width:220px;height:220px;border-radius:50%;background:radial-gradient(circle,rgba(255,255,255,.22),transparent 70%);animation:edFloat 5s ease-in-out infinite}
.ed-hero-top{display:flex;align-items:flex-start;gap:12px}
.ed-hero-msg{font-size:19px;font-weight:900;letter-spacing:-.4px;line-height:1.35;animation:edUp .45s both}
.ed-hero-hint{font-size:13px;opacity:.86;margin-top:4px;animation:edUp .45s .08s both}
.ed-hero-pct{margin-left:auto;font-size:30px;font-weight:900;line-height:1;font-variant-numeric:tabular-nums}
.ed-hero-pct small{font-size:14px;opacity:.8}
.ed-bar{position:relative;height:10px;border-radius:99px;background:rgba(255,255,255,.22);margin:16px 0 12px;overflow:hidden}
.ed-bar i{position:absolute;inset:0 auto 0 0;border-radius:99px;background:linear-gradient(90deg,#bfdbfe,#fff);transition:width .9s cubic-bezier(.2,.8,.2,1)}
.ed-bar i:after{content:"";position:absolute;inset:0;background:linear-gradient(90deg,transparent,rgba(255,255,255,.75),transparent) no-repeat;background-size:120px 100%;animation:edShine 1.6s linear infinite}
.ed-steps{display:flex;gap:6px;flex-wrap:wrap}
.ed-step{display:flex;align-items:center;gap:6px;font-size:12.5px;font-weight:800;padding:6px 11px;border-radius:99px;background:rgba(255,255,255,.14);color:rgba(255,255,255,.78);transition:background .3s}
.ed-step b{width:18px;height:18px;border-radius:50%;display:grid;place-items:center;font-size:11px;background:rgba(255,255,255,.22)}
.ed-step.done{background:rgba(255,255,255,.95);color:#1d4ed8}
.ed-step.done b{background:#2563eb;color:#fff;animation:edPop .45s both}
.ed-step.now{background:rgba(255,255,255,.28);color:#fff;animation:edPulse 1.8s infinite}
.ed-count{margin-left:auto;font-size:12.5px;font-weight:800;padding:6px 11px;border-radius:99px;background:rgba(15,23,42,.22)}
/* 고객 화면 구성 목록 */
.ed-row-label{font-weight:800;color:var(--ed-ink);font-size:14.5px;padding-top:6px}
.ed-row-label span{display:inline-grid;place-items:center;width:22px;height:22px;border-radius:7px;margin-right:8px;font-size:11.5px;background:var(--ed-soft);color:var(--ed-blue)}
.ed-row-label.off{color:var(--ed-sub);text-decoration:line-through;opacity:.6}
.ed-row-fixed{font-size:12px;color:var(--ed-sub);padding-top:9px}
div[class*="st-key-ed-row-"]{border-bottom:1px dashed var(--ed-line);padding:4px 0 6px;animation:edUp .4s both}
div[class*="st-key-ed-row-"] [data-testid="stButton"] button{min-height:32px!important;height:32px!important;padding:0!important;border-radius:9px!important;border:1px solid var(--ed-line)!important;background:transparent!important;color:var(--ed-sub)!important;transition:transform .15s,background .2s,color .2s}
div[class*="st-key-ed-row-"] [data-testid="stButton"] button:hover:not(:disabled){background:var(--ed-blue)!important;color:#fff!important;transform:translateY(-1px)}
div[class*="st-key-ed-chips-"]{margin:-2px 0 4px 30px}
div[class*="st-key-ed-chips-"] [data-testid="stCheckbox"] label{border:1px solid var(--ed-line);border-radius:99px;padding:3px 12px 3px 8px;transition:border-color .2s,background .2s}
div[class*="st-key-ed-chips-"] [data-testid="stCheckbox"] label:has(input:checked){border-color:var(--ed-blue);background:var(--ed-soft)}
/* 공통 컨트롤 파란 톤 */
html body .st-key-ed-step-cond div[data-testid="stVerticalBlock"]:has(.finance-radio-anchor) div[role="radiogroup"] label:nth-child(n){border:1.5px solid var(--ed-line)!important;background:transparent!important;color:var(--ed-sub)!important;-webkit-text-fill-color:var(--ed-sub)!important;transition:transform .15s,background .25s,box-shadow .25s!important}
html body .st-key-ed-step-cond div[data-testid="stVerticalBlock"]:has(.finance-radio-anchor) div[role="radiogroup"] label:nth-child(n):hover{transform:translateY(-1px);border-color:var(--ed-blue)!important}
html body .st-key-ed-step-cond div[data-testid="stVerticalBlock"]:has(.finance-radio-anchor) div[role="radiogroup"] label:nth-child(n):has(input:checked){background:var(--ed-blue)!important;border-color:var(--ed-blue)!important;color:#fff!important;-webkit-text-fill-color:#fff!important;box-shadow:0 8px 18px var(--ed-glow)!important}
div[class*="st-key-ed-step-"] [data-testid="stButton"] button:hover:not(:disabled){transform:translateY(-1px);box-shadow:0 6px 14px rgba(15,23,42,.1)}
div[class*="st-key-ed-step-"] [data-testid="stButton"] button{transition:transform .15s,box-shadow .2s}
div[class*="st-key-ed-step-"] textarea:focus,div[class*="st-key-ed-step-"] input:focus{border-color:var(--ed-blue)!important;box-shadow:0 0 0 3px var(--ed-glow)!important}
html body div.st-key-ed-save div[data-testid="stButton"] button,html body div.st-key-ed-save button{background:var(--ed-blue)!important;color:#fff!important;border-color:var(--ed-blue)!important;font-weight:900!important;min-height:46px!important}
html body div.st-key-ed-save button:hover{box-shadow:0 10px 22px var(--ed-glow)!important}
html body div.st-key-ed-pdf-dl div[data-testid="stDownloadButton"] button,html body div.st-key-ed-pdf-dl button{background:var(--ed-blue)!important;color:#fff!important;-webkit-text-fill-color:#fff!important;border-color:var(--ed-blue)!important;font-weight:900!important}
html body div.st-key-ed-pdf-dl button p{color:#fff!important;-webkit-text-fill-color:#fff!important}
.st-key-ed-clear button{background:transparent!important;color:var(--ed-sub)!important;border:0!important;min-height:28px!important;height:28px!important;font-size:12px!important;box-shadow:none!important}.st-key-ed-clear{order:99}
/* 스타일만 담은 빈 칸이 만드는 여백 제거 */
[data-testid="stElementContainer"]:has([data-testid="stMarkdownContainer"] > style:only-child){display:none!important}
/* 진행 히어로 고정 */
.st-key-ed-hero{position:sticky;top:76px;z-index:50}
.st-key-ed-hero .ed-hero{padding:16px 20px 14px}
.ed-now{border-color:var(--ed-blue)!important;animation:edPulse 1.8s infinite!important}
</style>
"""


def inject_css():
    st.markdown(EDITOR_CSS, unsafe_allow_html=True)


def step_header(num, title, sub, done=False, badge=None):
    mark = "✓" if done else str(num)
    badge_html = ""
    if badge:
        badge_html = f'<span class="ed-badge{" done" if done else ""}">{html.escape(badge)}</span>'
    st.markdown(
        f'<div class="ed-head"><span class="ed-num{" done" if done else ""}">{mark}</span>'
        f'<span class="ed-title">{html.escape(title)}</span>{badge_html}</div>'
        f'<div class="ed-sub">{html.escape(sub)}</div>',
        unsafe_allow_html=True,
    )


def side_header(done, ready):
    staff = st.session_state.get("crm_staff")
    if staff:
        st.markdown(f'<div class="ed-staff"><i></i>{html.escape(" ".join(x for x in (staff["name"], staff["position"]) if x))} · CRM 로그인</div>', unsafe_allow_html=True)
    badge = "보낼 준비 완료" if done else ("저장만 남았어요" if ready else "")
    badge_html = f'<span class="ed-badge{" done" if done else ""}">{badge}</span>' if badge else ""
    st.markdown(
        f'<div class="ed-head"><span class="ed-num{" done" if done else ""}">{"✓" if done else "↗"}</span>'
        f'<span class="ed-title" style="font-size:16px">보내기</span>{badge_html}</div>'
        '<div class="ed-sub" style="margin-left:0">저장하면 고객 링크가 생기고, 노란 버튼으로 카톡 문구를 복사해요.</div>',
        unsafe_allow_html=True,
    )


def progress_state(state, has_quote):
    sig = quote_signature(state)
    saved_sig = state.get("ed_saved_sig")
    done = {
        "quote": bool(has_quote),
        "name": bool(str(state.get("customer_name", "") or "").strip()),
        "contact": bool(str(state.get("contact_phone", "") or "").strip()) and bool(str(state.get("contact_name", "") or "").strip()),
        "send": bool(has_quote) and saved_sig is not None and saved_sig == sig,
    }
    return done, (saved_sig is not None and saved_sig != sig)


def quote_signature(state):
    quote = state.get("active_quote_data") or {}
    return "|".join(str(x) for x in [
        quote.get("car_name"), quote.get("rent_monthly_pay"), quote.get("months"), quote.get("mileage"),
        quote.get("finance_mode"), state.get("customer_name", ""), state.get("contact_name", ""), state.get("contact_phone", ""),
    ])


def mark_saved(state):
    state["ed_saved_sig"] = quote_signature(state)
    state["ed_saved_count"] = int(state.get("ed_saved_count", 0)) + 1
    state["ed_celebrate"] = True


def _message(done, changed):
    count = sum(done.values())
    if count == 4:
        return "완성! 이제 카톡으로 보내면 끝이에요 🎉", "왼쪽 노란 '카톡 문구 복사'를 누르고 카톡에 붙여넣으면 끝이에요."
    if changed:
        return "수정한 내용이 있어요", "다시 저장하면 바뀐 내용으로 새 링크가 만들어져요."
    if not done["name"]:
        return "누구에게 보낼 견적인가요?", "고객 이름부터 넣으면 고객 화면이 그 이름으로 인사해요."
    if not done["contact"]:
        return "좋아요! 담당자만 확인해요", "담당자 번호로 고객 화면의 전화 버튼이 연결돼요."
    if not done["quote"]:
        return "이제 견적만 붙여넣으면 돼요", "카트너 견적을 붙여넣으면 할부·렌트 비교 계산은 알아서 끝나요."
    return "거의 다 했어요! 저장만 누르면 돼요", "저장하면 고객에게 보낼 링크와 카톡 문구가 바로 나와요."


def render_hero(container, done, changed, saved_count):
    count = sum(done.values())
    pct = int(count / len(STEPS) * 100)
    title, hint = _message(done, changed)
    next_key = next((key for key, _ in STEPS if not done[key]), None)
    chips = []
    for index, (key, label) in enumerate(STEPS, start=1):
        cls = "done" if done[key] else ("now" if key == next_key else "")
        mark = "✓" if done[key] else str(index)
        chips.append(f'<span class="ed-step {cls}"><b>{mark}</b>{label}</span>')
    count_chip = f'<span class="ed-count">이번에 만든 견적 {saved_count}건</span>' if saved_count else ""
    target = {"quote": "quote", "name": "who", "contact": "who", "send": "send"}.get(next_key)
    sel = ".st-key-ed-send-side" if target == "send" else f".st-key-ed-step-{target}"
    # 위 단계 칩과 같은 박자로 계속 두근두근. 저장 차례면 영역 대신 '저장하고 링크 만들기' 버튼 하나만.
    # 마우스를 올리거나 입력 중이면 멈춘다.
    if target == "send":
        glow = ('<style>html body .st-key-ed-save button{animation:edPulse 1.8s infinite!important;border-color:var(--ed-blue)!important}'
                'html body .st-key-ed-save button:hover{animation:none!important}</style>')
    elif target:
        glow = (f'<style>{sel}{{border-color:var(--ed-blue)!important;animation:edUp .55s both,edPulse 1.8s 1s infinite!important}}'
                f'{sel}:hover,{sel}:focus-within{{animation-play-state:paused!important}}</style>')
    else:
        glow = ""
    with container:
        st.markdown(
            f'{glow}<div class="ed-hero"><div class="ed-hero-top"><div>'
            f'<div class="ed-hero-msg">{html.escape(title)}</div>'
            f'<div class="ed-hero-hint">{html.escape(hint)}</div></div>'
            f'<div class="ed-hero-pct">{pct}<small>%</small></div></div>'
            f'<div class="ed-bar"><i style="width:{max(pct, 3)}%"></i></div>'
            f'<div class="ed-steps">{"".join(chips)}{count_chip}</div></div>',
            unsafe_allow_html=True,
        )
        if st.session_state.pop("ed_celebrate", False) and count == 4:
            confetti()


def confetti():
    components.html(
        """<script>(()=>{try{const d=window.parent.document;const c=d.createElement('canvas');
        c.style.cssText='position:fixed;inset:0;width:100vw;height:100vh;pointer-events:none;z-index:999999';
        d.body.appendChild(c);const x=c.getContext('2d');const W=c.width=window.parent.innerWidth,H=c.height=window.parent.innerHeight;
        const col=['#2563eb','#60a5fa','#93c5fd','#facc15','#34d399','#f472b6'];
        const P=Array.from({length:160},()=>({x:W/2+(Math.random()-.5)*W*.3,y:H*.3,vx:(Math.random()-.5)*14,vy:-Math.random()*14-4,
        s:Math.random()*7+4,r:Math.random()*6,vr:(Math.random()-.5)*.3,c:col[Math.floor(Math.random()*col.length)]}));
        let t=0;(function f(){x.clearRect(0,0,W,H);P.forEach(p=>{p.vy+=.35;p.vx*=.99;p.x+=p.vx;p.y+=p.vy;p.r+=p.vr;
        x.save();x.translate(p.x,p.y);x.rotate(p.r);x.fillStyle=p.c;x.globalAlpha=Math.max(0,1-t/150);x.fillRect(-p.s/2,-p.s/4,p.s,p.s/2);x.restore()});
        if(++t<160)requestAnimationFrame(f);else c.remove()})()}catch(e){}})();</script>""",
        height=0,
    )


@st.cache_data(show_spinner=False, max_entries=8)
def _pdf_pages(pdf_bytes, scale=1.6):
    """PDF를 그대로 그림으로 바꾼다(고객이 받는 파일과 똑같은 모습)."""
    import io
    import pypdfium2 as pdfium
    doc = pdfium.PdfDocument(pdf_bytes)
    pages = []
    for page in doc:
        buf = io.BytesIO()
        page.render(scale=scale).to_pil().save(buf, format="PNG")
        pages.append(buf.getvalue())
    return pages


@st.dialog("PDF 미리보기", width="large")
def pdf_preview_dialog(pdf_bytes, file_name):
    try:
        pages = _pdf_pages(pdf_bytes)
    except Exception:
        st.caption("미리보기를 만들지 못했어요. 받기로 열어 확인해 주세요.")
        pages = []
    cols = st.columns(max(1, len(pages)), gap="medium")
    for index, (col, png) in enumerate(zip(cols, pages), start=1):
        with col:
            st.caption(f"{index} / {len(pages)}장")
            st.image(png, use_container_width=True)
    st.download_button("⬇️ PDF 받기", pdf_bytes, key="ed-pdf-dl-dialog", use_container_width=True,
                       mime="application/pdf", file_name=file_name)


@st.dialog("사진으로 받기", width="large")
def image_download_dialog(image_pdf_bytes, file_name):
    """사진용(버튼 대신 안내 두 줄) 앞장·뒷장을 보고, 필요한 장만 골라 받는다."""
    try:
        pages = _pdf_pages(image_pdf_bytes)
        big = _pdf_pages(image_pdf_bytes, scale=2.4)  # 카톡으로 보내도 글씨가 깨지지 않게
    except Exception:
        st.caption("사진을 만들지 못했어요. PDF로 받아 주세요.")
        return
    stem = file_name.rsplit(".", 1)[0]
    names = ["앞장", "뒷장"]
    cols = st.columns(max(1, len(pages)), gap="medium")
    for index, (col, png) in enumerate(zip(cols, pages)):
        name = names[index] if index < len(names) else f"{index + 1}장"
        with col:
            st.image(png, use_container_width=True)
            st.download_button(f"🖼️ {name} 받기", big[index], key=f"ed-pdf-png-{index + 1}", use_container_width=True,
                               mime="image/png", file_name=f"{stem}_{name}.png")


def pdf_link_hint(link):
    """PDF 아래 은은한 한 줄: 버튼이 안 눌리는 뷰어도 있어서 필요하면 링크를 같이 보내도록 권한다(판단은 영업자)."""
    components.html(
        f"""<div id="h"><span>ⓘ PDF 속 버튼이 안 눌리는 고객도 있어요. 필요하면 링크도 함께 보내 주세요.</span>
        <button id="b">링크 복사</button></div>
        <style>
        body{{margin:0;font-family:-apple-system,BlinkMacSystemFont,"Apple SD Gothic Neo","Malgun Gothic",sans-serif;letter-spacing:-.02em}}
        #h{{font-size:11.5px;line-height:1.55;color:#8a94a6;padding:2px 2px 0;animation:in .6s .1s ease both;word-break:keep-all}}
        #b{{display:inline;margin-left:4px;border:0;background:none;padding:0;font:inherit;font-weight:800;color:#2563eb;cursor:pointer;text-decoration:underline;text-underline-offset:3px}}
        .dark #h{{color:#8b97ad}}.dark #b{{color:#7aa2ff}}
        @keyframes in{{from{{opacity:0;transform:translateY(4px)}}}}
        @media (prefers-reduced-motion:reduce){{#h{{animation:none}}}}
        </style>
        <script>
        try{{document.documentElement.classList.toggle('dark',parent.document.documentElement.classList.contains('caprio-dark'))}}catch(e){{}}
        document.getElementById('b').onclick=function(){{navigator.clipboard.writeText({link!r});this.textContent='복사됨 ✓';}};
        </script>""",
        height=58,
    )
