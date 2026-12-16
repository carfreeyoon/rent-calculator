/* 카프리오 영업자 화면 (버셀). 화면은 스트림릿 영업자 화면을 그대로 뜬 것(index.html)이고,
   여기서는 값과 동작만 붙인다. 계산·고객 화면은 서버(/api/editor)가 스트림릿과 같은 코드로 만든다. */
(() => {
  'use strict';
  const API = '/api/editor?op=';
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const K = (k) => $('.st-key-' + k);
  const won = (n) => (Number(n) || 0).toLocaleString('ko-KR');
  const toInt = (v) => parseInt(String(v ?? '').replace(/[^0-9-]/g, ''), 10) || 0;
  const toNum = (v, d = 0) => { const n = parseFloat(String(v ?? '').replace(/[%,\s]/g, '')); return Number.isFinite(n) ? n : d; };
  const esc = (s) => String(s ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const debounce = (fn, ms) => { let t; return (...a) => { clearTimeout(t); t = setTimeout(() => fn(...a), ms); }; };
  const tpl = (id) => { const t = document.getElementById(id); const d = document.createElement('div'); d.innerHTML = t ? t.innerHTML : ''; return d.firstElementChild; };
  const normMileage = (v) => String(v || '').replace(/\s/g, '').replace(/km$/i, 'km');

  const ORDER = ['common', 'installment', 'return', 'takeover', 'rates', 'methods', 'guide', 'outro'];
  const LABELS = { common: '차량 공통 조건', installment: '할부 조건', return: '만기 반납 비교', takeover: '만기 인수 비교',
    rates: '계산 기준', methods: '이용 방식 비교', guide: '이용 방식 가이드', outro: '담당자 안내' };
  const ROW_KEYS = { intro: 'intro', common: 'common', installment: 'installment_condition', return: 'summary_return',
    takeover: 'summary_takeover', rates: 'rate_table', methods: 'compare', guide: 'guide' };
  const GROUPS = { conditions: ['common', 'installment_condition'], summary: ['summary_return', 'summary_takeover'],
    compare: ['compare_installment', 'compare_rent', 'compare_lease'], guide: ['guide_installment', 'guide_rent', 'guide_lease'] };
  const DEFAULT_VISIBLE = { intro: true, conditions: true, common: true, installment_condition: true, summary: true,
    summary_return: true, summary_takeover: true, rate_table: true, compare: true, compare_installment: true,
    compare_rent: true, compare_lease: false, guide: true, guide_installment: true, guide_rent: true, guide_lease: false, outro: true };
  const STEPS = [['name', '고객 이름'], ['contact', '담당자'], ['quote', '견적 넣기'], ['inst', '할부 조건<small>렌트 조건은 카트너와 상이 시</small>'], ['send', '저장하고 보내기']];
  const MONTHS = [24, 36, 48, 60];
  const MILEAGES = ['1만km', '1.5만km', '2만km', '2.5만km', '3만km', '4만km', '무제한'];
  const HELP = {
    catalog_url: "넣으면 고객 화면 차량 카드에 '카탈로그 보기' 버튼이 생겨요. https:// 주소만 돼요.",
    quick_mileage: '목록에 없으면 칸에 직접 쳐서 넣어요. 예: 2.2만km',
    'quick-prep-toggle': '선납금을 % 또는 원으로 바꿔 입력해요',
  };

  const S = {
    staff: null, quote: null, raw: '',
    customer_name: '', contact_name: '', contact_phone: '', catalog_url: '',
    finance_mode: 'rent', lease_tax_included: false,
    is_corporate: false, installment_prepaid: 0, installment_rate: 5.8, insurance_annual: 1000000, installment_resale_pct: 50,
    insAuto: null, insTouched: false,
    quick: { monthly: '', resale: '', months: 60, mileage: '2만km', prepMode: '%', prepValue: '', instPrice: '', finPrice: '' },
    section_order: ORDER.slice(), visible: { ...DEFAULT_VISIBLE }, view_mode: 'site', layouts: {}, // 기본 화면 = 사이트
    history: [], savedSig: null, savedCount: 0, pdf: null, pdfImg: null,
  };

  let AUTH = Promise.resolve();
  async function call(op, body, method = 'POST') {
    if (op !== 'login' && op !== 'me') { try { await AUTH; } catch (_) {} }
    const res = await fetch(API + op, { method, credentials: 'same-origin', headers: { 'Content-Type': 'application/json' },
      body: method === 'POST' ? JSON.stringify(body || {}) : undefined });
    let data = {};
    try { data = await res.json(); } catch (_) {}
    if (!res.ok) { const e = new Error(data.error || '잠시 후 다시 시도해 주세요.'); e.status = res.status; throw e; }
    return data;
  }

  /* ---------- 알림 (스트림릿 토스트 모양) ---------- */
  function toast(msg, kind) {
    let box = $('#cf-toasts');
    if (!box) { box = document.createElement('div'); box.id = 'cf-toasts'; document.body.appendChild(box); }
    const t = document.createElement('div'); t.className = 'cf-toast' + (kind ? ' ' + kind : ''); t.textContent = msg;
    box.appendChild(t); setTimeout(() => t.classList.add('out'), 3200); setTimeout(() => t.remove(), 3600);
  }

  /* ---------- 테마 ---------- */
  function applyTheme() {
    let dark = false; try { dark = localStorage.getItem('caprioTheme') === 'dark'; } catch (_) {}
    for (const el of [document.documentElement, document.body]) { el.classList.toggle('caprio-dark', dark); el.classList.toggle('caprio-light', !dark); }
    const b = $('#caprio-theme-toggle'); if (b) b.textContent = dark ? '☀️ 라이트' : '🌙 다크';
  }
  function bindTheme() {
    const b = $('#caprio-theme-toggle');
    b && b.addEventListener('click', (e) => { e.preventDefault();
      try { localStorage.setItem('caprioTheme', document.documentElement.classList.contains('caprio-dark') ? 'light' : 'dark'); } catch (_) {}
      applyTheme(); });
    applyTheme();
  }

  /* ---------- 진행 카드·단계 머리 ---------- */
  const sig = () => [S.quote && S.quote.car_name, S.quote && S.quote.rent_monthly_pay, S.quote && S.quote.months, S.quote && S.quote.mileage,
    S.finance_mode, S.customer_name, S.contact_name, S.contact_phone].map((x) => String(x ?? '')).join('|');
  function progress() {
    const done = { quote: !!S.quote, name: !!S.customer_name.trim(), contact: !!S.contact_phone.trim() && !!S.contact_name.trim(),
      inst: !!S.quote && (S.instTouched || S.savedSig !== null),
      send: !!S.quote && S.savedSig !== null && S.savedSig === sig() };
    return { done, changed: S.savedSig !== null && S.savedSig !== sig() };
  }
  function heroMessage(done, changed) {
    const n = Object.values(done).filter(Boolean).length;
    if (n === STEPS.length) return ['완성! 이제 카톡으로 보내면 끝이에요 🎉', "왼쪽 노란 '카톡 문구 복사'를 누르고 카톡에 붙여넣으면 끝이에요."];
    if (changed) return ['수정한 내용이 있어요', '다시 저장하면 바뀐 내용으로 새 링크가 만들어져요.'];
    if (!done.name) return ['누구에게 보낼 견적인가요?', '고객 이름부터 넣으면 고객 화면이 그 이름으로 인사해요.'];
    if (!done.contact) return ['좋아요! 담당자만 확인해요', '담당자 번호로 고객 화면의 전화 버튼이 연결돼요.'];
    if (!done.quote) return ['이제 견적만 붙여넣으면 돼요', '카트너 견적을 붙여넣으면 할부·렌트 비교 계산은 알아서 끝나요.'];
    if (!done.inst) return ['할부 조건을 확인해요', '금리·선납금·보험료가 고객과 다르면 왼쪽에서 고쳐요. 그대로면 저장하면 돼요.'];
    return ['거의 다 했어요! 저장만 누르면 돼요', '저장하면 고객에게 보낼 링크와 카톡 문구가 바로 나와요.'];
  }
  function renderHero() {
    const { done, changed } = progress();
    const n = Object.values(done).filter(Boolean).length; const pct = Math.floor(n / STEPS.length * 100);
    const [title, hint] = heroMessage(done, changed);
    const next = (STEPS.find(([k]) => !done[k]) || [])[0];
    const chips = STEPS.map(([k, label], i) => `<span class="ed-step ${done[k] ? 'done' : (k === next ? 'now' : '')}"><b>${done[k] ? '✓' : i + 1}</b>${label}</span>`).join('');
    const count = S.savedCount ? `<span class="ed-count">이번에 만든 견적 ${S.savedCount}건</span>` : '';
    const hero = $('.st-key-ed-hero .ed-hero');
    if (hero) hero.outerHTML = `<div class="ed-hero"><div class="ed-hero-top"><div><div class="ed-hero-msg">${esc(title)}</div><div class="ed-hero-hint">${esc(hint)}</div></div><div class="ed-hero-pct">${pct}<small>%</small></div></div><div class="ed-bar"><i style="width:${Math.max(pct, 3)}%"></i></div><div class="ed-steps">${chips}${count}</div></div>`;
    const target = { quote: 'quote', name: 'who', contact: 'who', inst: 'inst', send: 'send' }[next];
    const sel = target === 'send' ? '.st-key-ed-send-side' : target === 'inst' ? '.ed-inst-box' : `.st-key-ed-step-${target}`;
    let glow = $('#ed-glow'); if (!glow) { glow = document.createElement('style'); glow.id = 'ed-glow'; document.head.appendChild(glow); }
    const pulse = (q) => `${q}{border-color:var(--ed-blue)!important;animation:edUp .55s both,edPulse 1.8s 1s infinite!important}${q}:hover,${q}:focus-within{animation-play-state:paused!important}html.caprio-dark ${q}{border-color:#fff!important}`;
    glow.textContent = !target ? ''
      : pulse(sel) + (target === 'send' ? 'html body .st-key-ed-save button{border-color:var(--ed-blue)!important}' : '')
        + (target === 'inst' ? '#pv{animation:edPulse 1.8s 1s infinite!important}#pv:hover{animation-play-state:paused!important}' : '');
    // 단계 머리
    head('who', 1, '누구에게 보낼까요', '고객 이름을 넣으면 고객 화면이 그 이름으로 인사해요. 담당자 번호로 전화 버튼이 연결돼요.', done.name && done.contact, done.name && done.contact ? '완료' : '여기부터');
    head('quote', 2, '견적 넣기', '카트너 렌트 견적을 그대로 붙여넣으면 할부와 비교 계산이 바로 끝나요.', done.quote, done.quote ? '완료' : null);
    head('cond', 3, '조건 확인', '렌트·리스를 고르고, 월납입이나 기간이 다르면 여기서 바로 고쳐요.', done.quote, done.quote ? '계산 반영됨' : null);
    head('compose', 4, '고객 화면 구성', '⠿를 잡고 끌어 순서를 바꾸고, 스위치로 켜고 꺼요. 오른쪽 미리보기에 바로 보여요.', done.quote, null);
    const ready = done.name && done.contact && done.quote;
    const sideHead = $('.st-key-ed-send-side .ed-head');
    if (sideHead) {
      const badge = done.send ? '보낼 준비 완료' : (ready ? '저장만 남았어요' : '');
      sideHead.parentElement.innerHTML = `<div class="ed-head"><span class="ed-num${done.send ? ' done' : ''}">${done.send ? '✓' : '↗'}</span><span class="ed-title" style="font-size:16px">보내기</span>${badge ? `<span class="ed-badge${done.send ? ' done' : ''}">${badge}</span>` : ''}</div><div class="ed-sub" style="margin-left:0">저장하면 고객 링크가 생기고, 노란 버튼으로 카톡 문구를 복사해요.</div>`;
    }
  }
  /* 사이드바 할부 조건 칸들을 한 상자로 묶어 4단계 안내(두근)를 걸 수 있게 */
  function wrapInst() {
    if ($('.ed-inst-box')) return;
    const last = K('installment_resale_pct_input'); if (!last || !last.parentElement) return;
    const kids = [...last.parentElement.children]; const end = kids.indexOf(last);
    const start = kids.findIndex((c, i) => i < end && c.textContent.trim() === '할부 조건'); if (start < 0) return;
    const box = document.createElement('div'); box.className = 'ed-inst-box';
    last.parentElement.insertBefore(box, kids[start]); kids.slice(start, end + 1).forEach((c) => box.appendChild(c));
  }
  function head(card, num, title, sub, done, badge) {
    const h = $(`.st-key-ed-step-${card} .ed-head`); if (!h) return;
    h.parentElement.innerHTML = `<div class="ed-head"><span class="ed-num${done ? ' done' : ''}">${done ? '✓' : num}</span><span class="ed-title">${esc(title)}</span>${badge ? `<span class="ed-badge${done ? ' done' : ''}">${esc(badge)}</span>` : ''}</div><div class="ed-sub">${esc(sub)}</div>`;
  }

  /* ---------- 위젯 도우미 ---------- */
  const inputOf = (k) => { const c = K(k); return c && $('input:not([type=radio]):not([type=checkbox]),textarea', c); };
  function setVal(k, v) { const el = inputOf(k); if (el) el.value = v ?? ''; }

  // 체크박스: 켜짐 모양은 떠 둔 '법인 고객 여부 켜짐'에서 가져온다
  let CHECK_ON = null;
  function setCheck(container, on) {
    if (!container) return;
    const box = $('[data-testid=stCheckbox]', container); const label = $('label', box); const mark = label && label.children[1];
    if (!CHECK_ON) { const t = tpl('t-corp-on'); const m = t && $('label', t).children[1]; CHECK_ON = m ? { cls: m.className, svg: m.innerHTML } : null; }
    if (!mark) return;
    if (!mark.dataset.offCls) mark.dataset.offCls = mark.className;
    box.toggleAttribute('data-selected', on); label.toggleAttribute('data-selected', on);
    if (on && CHECK_ON) { mark.className = CHECK_ON.cls; mark.innerHTML = CHECK_ON.svg; } else { mark.className = mark.dataset.offCls; mark.innerHTML = ''; }
    const inp = $('input[type=checkbox]', container); if (inp) inp.checked = on;
  }
  function bindCheck(container, onChange) {
    if (!container) return;
    $('label', container).addEventListener('click', (e) => { e.preventDefault(); const on = !$('[data-testid=stCheckbox]', container).hasAttribute('data-selected'); setCheck(container, on); onChange(on); });
  }

  // 숫자칸 −/+
  function bindNumber(k, step, digits, min, max, onChange) {
    const c = K(k); if (!c) return; const el = $('input', c);
    const fmt = (v) => digits ? Number(v).toFixed(digits) : String(Math.round(v));
    const set = (v) => { if (min != null) v = Math.max(min, v); if (max != null) v = Math.min(max, v); el.value = fmt(v); onChange(Number(fmt(v))); };
    $('button[aria-label=Decrement]', c).addEventListener('click', (e) => { e.preventDefault(); set(toNum(el.value) - step); });
    $('button[aria-label=Increment]', c).addEventListener('click', (e) => { e.preventDefault(); set(toNum(el.value) + step); });
    el.addEventListener('change', () => set(toNum(el.value)));
    el.addEventListener('keydown', (e) => { if (e.key === 'Enter') set(toNum(el.value)); });
    el.addEventListener('blur', () => set(toNum(el.value)));
  }

  // 펼침 칸
  function bindExpander() {
    const box = $('[data-testid=stExpander]'); if (!box) return;
    const det = $('details', box); const sum = $('summary', det); const body = $('[data-testid=stExpanderDetails]', det);
    const t = tpl('t-expander-open'); const openSum = t && $('summary', t);
    const closedCls = sum.className; const openCls = openSum ? openSum.className : closedCls;
    const icon = $('[data-testid=stIconMaterial]', sum);
    const right = icon ? icon.innerHTML : '';
    const down = '<svg viewBox="0 0 24 24" width="1em" height="1em" fill="currentColor" aria-hidden="true"><path d="M7.41 8.59 12 13.17l4.59-4.58L18 10l-6 6-6-6z"/></svg>';
    sum.addEventListener('click', (e) => { e.preventDefault(); const open = !det.open; det.open = open;
      sum.className = open ? openCls : closedCls; if (icon) icon.innerHTML = open ? down : right; body.toggleAttribute('inert', !open); });
  }

  // 도움말 말풍선
  function bindTooltips() {
    const make = () => tpl('t-tooltip');
    for (const [k, text] of Object.entries(HELP)) {
      const c = K(k); if (!c) continue;
      const target = $('[data-testid=stTooltipHoverTarget], button[aria-label^=Help]', c); if (!target) continue;
      let tip = null;
      target.addEventListener('mouseenter', () => { tip = make(); if (!tip) return; $('p', tip).textContent = text;
        document.body.appendChild(tip); const r = target.getBoundingClientRect(); const w = tip.offsetWidth;
        tip.style.transform = `translate(${Math.max(8, r.left + r.width / 2 - w / 2)}px, ${r.bottom + 6}px)`; });
      target.addEventListener('mouseleave', () => { if (tip) tip.remove(); tip = null; });
    }
  }

  // 고르기 칸(개월수·약정거리): 스트림릿 펼침 목록 모양
  let openPop = null;
  function closePop() { if (openPop) { openPop.remove(); openPop = null; } }
  function bindSelect(k, options, { free = false, onPick }) {
    const c = K(k); if (!c) return; const group = $('[role=group]', c); const el = $('input', c);
    const show = (filter) => {
      closePop();
      const pop = tpl('t-select-pop'); if (!pop) return;
      const box = $('[data-testid=stSelectboxVirtualDropdown]', pop); const list = $('[role=listbox]', box); const proto = $('[role=option]', list);
      list.innerHTML = '';
      const opts = options().filter((o) => !filter || String(o).includes(filter));
      if (free && filter && !opts.map(String).includes(filter)) opts.push(filter);
      for (const o of opts) {
        const it = proto.cloneNode(true); for (const a of ['data-selected', 'data-focused', 'data-focus-visible']) it.removeAttribute(a);
        it.setAttribute('aria-selected', String(String(o) === el.value)); if (String(o) === el.value) it.setAttribute('data-selected', 'true');
        $('[data-item-hl]', it).textContent = (free && filter === o && !options().map(String).includes(o)) ? `"${o}" 추가` : o;
        it.addEventListener('mouseenter', () => { $$('[role=option]', list).forEach((x) => x.removeAttribute('data-focused')); it.setAttribute('data-focused', 'true'); });
        it.addEventListener('mousedown', (e) => { e.preventDefault(); el.value = o; closePop(); onPick(o); el.blur(); });
        list.appendChild(it);
      }
      const r = group.getBoundingClientRect();
      box.style.transform = `translate(${r.left}px, ${r.bottom + 4}px)`; box.style.left = '0'; box.style.top = '0'; box.style.width = r.width + 'px';
      box.style.setProperty('--trigger-width', r.width + 'px');
      document.body.appendChild(pop); openPop = pop;
    };
    el.readOnly = !free;
    let typed = false;
    el.addEventListener('focus', () => { typed = false; show(''); });
    el.addEventListener('click', () => { if (!openPop) show(''); });
    $('button[aria-label=Open]', c).addEventListener('click', (e) => { e.preventDefault(); if (openPop) closePop(); else el.focus(); });
    if (free) {
      el.addEventListener('input', () => { typed = true; show(el.value.trim()); });
      el.addEventListener('keydown', (e) => { if (e.key === 'Enter') { e.preventDefault(); const v = normMileage(el.value.trim()); if (v) { el.value = v; onPick(v); } closePop(); el.blur(); } });
    }
    el.addEventListener('blur', () => { setTimeout(closePop, 120); if (free && typed) { const v = normMileage(el.value.trim()); if (v) onPick(v); } });
    window.addEventListener('scroll', closePop, true);
  }

  // 렌트·리스 고르기
  let RADIO = null;
  function setFinanceRadio(mode) {
    const opts = $$('.st-key-finance_mode_choice [data-testid=stRadioOption]');
    if (opts.length < 2) return;
    if (!RADIO) {
      const sel = opts.find((o) => o.hasAttribute('data-selected')) || opts[0]; const other = opts.find((o) => o !== sel);
      const pick = (o) => { const d = $('.ex50key4', o); return { outer: d.className, inner: d.firstElementChild ? d.firstElementChild.className : '' }; };
      RADIO = { on: pick(sel), off: pick(other) };
    }
    opts.forEach((o, i) => { const on = (i === 1) === (mode === 'lease'); const d = $('.ex50key4', o); const v = on ? RADIO.on : RADIO.off;
      d.className = v.outer; if (d.firstElementChild) d.firstElementChild.className = v.inner;
      o.toggleAttribute('data-selected', on); o.parentElement.toggleAttribute('data-selected', on); $('input', o).checked = on; });
    // 리스일 때만 '자동차세 포함' 칸
    const anchor = $('.finance-lease-tax-empty, .finance-tax-checkbox-anchor');
    const col = anchor && anchor.closest('[data-testid=stColumn]');
    if (col) {
      if (!col.dataset.rentHtml) col.dataset.rentHtml = col.innerHTML;
      if (mode === 'lease' && !$('.st-key-lease_tax_included', col)) {
        const block = tpl('t-lease-tax'); const vb = $('[data-testid=stVerticalBlock]', col);
        const a = $('.finance-lease-tax-empty', col); if (a) a.className = 'finance-tax-checkbox-anchor';
        if (block && vb) { vb.appendChild(block); setCheck(block, S.lease_tax_included); bindCheck(block, (on) => { S.lease_tax_included = on; changed(); }); }
      } else if (mode !== 'lease' && $('.st-key-lease_tax_included', col)) {
        col.innerHTML = col.dataset.rentHtml;
      }
    }
  }

  /* ---------- 입력 묶기 ---------- */
  function bindInputs() {
    for (const k of ['customer_name', 'contact_name', 'contact_phone', 'catalog_url']) {
      const el = inputOf(k); if (!el) continue;
      el.addEventListener('input', () => { S[k] = el.value; changed(k !== 'catalog_url' && k !== 'customer_name' ? 'contact' : null); });
    }
    const phone = inputOf('contact_phone'); phone && phone.addEventListener('blur', () => { phone.value = S.contact_phone = formatPhone(phone.value); changed('contact'); });

    // 견적 붙여넣기: 붙여넣거나 Ctrl+Enter / 칸을 벗어나면 바로 계산
    const raw = inputOf('raw_quote_input');
    raw.addEventListener('input', debounce(() => parseRaw(raw.value), 350));
    raw.addEventListener('keydown', (e) => { if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) { e.preventDefault(); parseRaw(raw.value); } });

    // 링크로 다시 불러오기 (Ctrl+Enter)
    const share = inputOf('share_url_input');
    share && share.addEventListener('keydown', (e) => { if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) { e.preventDefault(); loadLink(share.value); } });
    const loadBtn = $('.st-key-FormSubmitter-share_url_load_form----- button'); loadBtn && loadBtn.addEventListener('click', (e) => { e.preventDefault(); loadLink(share.value); });

    // 사이드바 할부 조건
    const instTouch = () => { S.instTouched = true; changed(); };
    wrapInst();
    bindCheck(K('is_corporate_checkbox'), (on) => { S.is_corporate = on; instTouch(); });
    const prepaid = inputOf('installment_prepaid_input');
    prepaid.addEventListener('change', () => { S.installment_prepaid = toInt(prepaid.value); prepaid.value = won(S.installment_prepaid); instTouch(); });
    const ins = inputOf('insurance_annual_input');
    ins.addEventListener('change', () => { S.insurance_annual = toInt(ins.value) || 1000000; ins.value = won(S.insurance_annual); S.insTouched = true; instTouch(); });
    for (const el of [prepaid, ins]) el.addEventListener('keydown', (e) => { if (e.key === 'Enter') el.dispatchEvent(new Event('change')); });
    bindNumber('installment_rate_input', 0.1, 2, null, null, (v) => { S.installment_rate = v; instTouch(); });
    bindNumber('installment_resale_pct_input', 1, 0, 0, 100, (v) => { S.installment_resale_pct = v; instTouch(); });

    // 조건 확인
    $$('.st-key-finance_mode_choice [data-testid=stRadioOption]').forEach((o, i) => o.addEventListener('click', (e) => { e.preventDefault(); setFinanceMode(i === 1 ? 'lease' : 'rent'); }));
    bindSelect('quick_months', () => { const l = MONTHS.slice(); if (!l.includes(+S.quick.months)) l.push(+S.quick.months); return l.sort((a, b) => a - b); },
      { onPick: (v) => { S.quick.months = +v; } });
    bindSelect('quick_mileage', () => { const l = MILEAGES.slice(); if (S.quick.mileage && !l.includes(S.quick.mileage)) l.push(S.quick.mileage); return l; },
      { free: true, onPick: (v) => { S.quick.mileage = normMileage(v); } });
    for (const [k, f] of [['quick_rent_monthly_pay', 'monthly'], ['quick_rent_resale_pct', 'resale'], ['quick_prepayment_value', 'prepValue'],
      ['quick_installment_car_price', 'instPrice'], ['quick_finance_car_price', 'finPrice']]) {
      const el = inputOf(k); if (!el) continue;
      el.addEventListener('input', () => { S.quick[f] = el.value; if (f === 'prepValue') prepHelper(); if (f === 'instPrice' || f === 'finPrice') discLine(); });
      el.addEventListener('keydown', (e) => { if (e.key === 'Enter') { e.preventDefault(); applyQuick(); } });
    }
    $('.st-key-quick-prep-toggle button').addEventListener('click', (e) => { e.preventDefault(); togglePrep(); });
    $('.st-key-quick-apply button').addEventListener('click', (e) => { e.preventDefault(); applyQuick(); });

    // 보내기
    $('.st-key-ed-save button').addEventListener('click', (e) => { e.preventDefault(); if (S.quote && !catGuideOff() && (!S.catalog_url.trim() || !(S.quote.rent_discount || S.quote.installment_discount))) openCatalogPrompt(); else save(); });
    $('.st-key-ed-clear button').addEventListener('click', (e) => { e.preventDefault(); clearHistory(); });
    const pdfBtn = $('.st-key-ed-pdf button'); pdfBtn && pdfBtn.addEventListener('click', (e) => { e.preventDefault(); makePdf(); });
    $('.st-key-ed-guide-btn button').addEventListener('click', (e) => { e.preventDefault(); openGuide(); });
    bindExpander(); bindTooltips();
    // 사이드바 접기
    const collapse = $('[data-testid=stSidebarCollapseButton] button');
    collapse && collapse.addEventListener('click', () => { const sb = $('[data-testid=stSidebar]'); const open = sb.getAttribute('aria-expanded') !== 'false';
      sb.setAttribute('aria-expanded', String(!open)); document.body.classList.toggle('cf-side-closed', open); });
  }

  function formatPhone(v) {
    const d = String(v || '').replace(/[^0-9]/g, '');
    if (d.length === 11) return `${d.slice(0, 3)}-${d.slice(3, 7)}-${d.slice(7)}`;
    if (d.length === 10) return `${d.slice(0, 3)}-${d.slice(3, 6)}-${d.slice(6)}`;
    return String(v || '');
  }

  /* ---------- 견적 ---------- */
  let parseSeq = 0;
  async function parseRaw(text) {
    const raw = String(text || '').trim();
    if (raw === S.raw) return;
    S.raw = raw;
    if (!raw) return;
    const seq = ++parseSeq;
    try {
      const d = await call('parse', { raw });
      if (seq !== parseSeq) return;
      setQuote(d.fields);
      if (!S.insTouched && d.insurance_default) { S.insurance_annual = d.insurance_default; S.insAuto = d.insurance_default; setVal('insurance_annual_input', won(S.insurance_annual)); }
      changed();
    } catch (e) { if (e.status === 401) return relogin(); toast(e.message, 'warn'); }
  }
  function setQuote(fields) {
    S.quote = { ...fields };
    const q = S.quote;
    q.installment_car_price = q.installment_car_price || q.car_price; q.finance_car_price = q.finance_car_price || q.car_price;
    q.rent_discount = toInt(q.rent_discount); q.installment_discount = toInt(q.installment_discount);
    S.quick = { monthly: won(q.rent_monthly_pay), resale: String(+q.rent_resale_pct || 58).replace(/\.0+$/, ''), months: +q.months || 60,
      mileage: normMileage(q.mileage), prepMode: q.rent_deposit ? '원' : '%', prepValue: q.rent_deposit ? won(q.rent_deposit) : '',
      instPrice: q.installment_discount ? won(q.installment_discount) : '', finPrice: q.rent_discount ? won(q.rent_discount) : '' };
    fillQuick();
  }
  /* 렌트·리스 할인 → 월납입 줄어드는 예상치 (quote_core.rent_discount_cut 과 같은 식) */
  function discountCut(d, ratePct, months, resalePct) {
    d = toInt(d); if (d <= 0 || months <= 0) return 0;
    const i = (+ratePct || 5.8) / 100 / 12, balloon = d * (+resalePct || 0) / 100;
    if (i <= 0) return Math.round((d - balloon) / months);
    const f = Math.pow(1 + i, months); return Math.round((d - balloon / f) * i / (1 - 1 / f));
  }
  function discLine() {
    const host = K('quick_finance_car_price'); if (!host || !S.quote) return;
    const row = host.closest('[data-testid=stHorizontalBlock]') || host.parentElement;
    let line = $('.cf-disc-line'); if (!line) { line = document.createElement('div'); line.className = 'cf-disc-line'; row.after(line); }
    const q = S.quote, k = S.quick, base = toInt(k.monthly) || q.rent_monthly_pay;
    const cut = discountCut(k.finPrice, S.installment_rate, +k.months || q.months, toNum(k.resale, q.rent_resale_pct));
    const fin = S.finance_mode === 'lease' ? '리스' : '렌트';
    line.innerHTML = cut > 0 ? `${fin} 월 <s>${won(base)}원</s> → <b>${won(base - cut)}원</b> <small>할인 반영 예상 · ${toInt(k.finPrice) === toInt(q.rent_discount) ? '적용됨' : '적용을 눌러야 바뀌어요'}</small>`
      : (toInt(k.instPrice) ? '할부는 차값에서 빼고 이자·취등록세가 다시 계산돼요 · 적용을 눌러야 바뀌어요' : '할인을 넣으면 줄어드는 월납입이 여기 바로 보여요');
  }
  function fillQuick() {
    const q = S.quick;
    setVal('quick_rent_monthly_pay', q.monthly); setVal('quick_rent_resale_pct', q.resale); setVal('quick_months', q.months);
    setVal('quick_mileage', q.mileage); setVal('quick_prepayment_value', q.prepValue);
    setVal('quick_installment_car_price', q.instPrice); setVal('quick_finance_car_price', q.finPrice);
    prepLabels(); discLine();
    const fixed = $('.rent-fixed-resale-value'); if (fixed) fixed.textContent = S.quote ? String(+S.quote.rent_resale_pct || 58).replace(/\.0+$/, '') : '58';
  }
  function prepLabels() {
    const m = S.quick.prepMode;
    $$('.st-key-quick-prep-toggle p').forEach((p) => { p.textContent = `${m} ⇄`; });
    const lab = $('.quick-prepayment-label span'); if (lab) lab.textContent = `선납금(${m})`;
    const el = inputOf('quick_prepayment_value'); if (el) el.placeholder = m === '%' ? '퍼센트 기준으로 입력' : '원 기준으로 입력';
    prepHelper();
  }
  function prepHelper() {
    const h = $('.quick-prepayment-helper'); if (!h) return;
    const price = S.quote ? +S.quote.car_price : 0; const v = S.quick.prepValue; let out = '';
    if (toInt(v) && price) {
      if (S.quick.prepMode === '%') { const a = Math.floor(price * toNum(v) / 100); out = a ? won(a) + '원' : ''; }
      else { const p = toInt(v) / price * 100; out = p ? p.toFixed(1) + '%' : ''; }
    }
    h.textContent = out;
  }
  function togglePrep() {
    const price = S.quote ? +S.quote.car_price : 0; const v = S.quick.prepValue;
    if (price) {
      if (S.quick.prepMode === '%') { const a = Math.floor(price * toNum(v) / 100); S.quick.prepValue = a ? won(a) : ''; }
      else { const p = toInt(v) / price * 100; S.quick.prepValue = p ? p.toFixed(1) : ''; }
    } else S.quick.prepValue = '';
    S.quick.prepMode = S.quick.prepMode === '%' ? '원' : '%';
    setVal('quick_prepayment_value', S.quick.prepValue); prepLabels();
  }
  function applyQuick() {
    if (!S.quote) return;
    const q = S.quote; const k = S.quick;
    q.rent_monthly_pay = toInt(k.monthly); q.rent_resale_pct = toNum(k.resale, q.rent_resale_pct);
    q.installment_discount = toInt(k.instPrice); q.rent_discount = toInt(k.finPrice);
    q.months = +k.months || q.months; q.mileage = normMileage(k.mileage) || q.mileage;
    q.rent_deposit = k.prepMode === '%' ? Math.floor(q.finance_car_price * toNum(k.prepValue) / 100) : toInt(k.prepValue);
    fillQuick(); changed();
  }
  function setFinanceMode(mode) {
    S.finance_mode = mode;
    const v = S.visible; v.compare = true; v.compare_installment = true; v.guide = true; v.guide_installment = true;
    v.compare_rent = v.guide_rent = mode !== 'lease'; v.compare_lease = v.guide_lease = mode === 'lease';
    setFinanceRadio(mode); renderSorter(); changed(); saveSettings();
  }

  /* ---------- 고객 화면 구성 (스트림릿 부품 그대로) ---------- */
  const sorter = () => $('#sorter');
  function sorterItems() {
    const lease = S.finance_mode === 'lease';
    return normalizeOrder(S.section_order).map((key) => {
      const share = ROW_KEYS[key] || null;
      const it = { key, label: LABELS[key], share_key: share, visible: share ? S.visible[share] !== false : true };
      if (key === 'methods' || key === 'guide') {
        const parent = key === 'methods' ? 'compare' : 'guide';
        it.chips = GROUPS[parent].map((child, i) => ({ share_key: child, label: ['할부', '렌트', '리스'][i], checked: !!S.visible[child], def: i !== 2 || lease }));
      }
      return it;
    });
  }
  function normalizeOrder(order) {
    const out = (Array.isArray(order) ? order : []).filter((k, i, a) => k in LABELS && a.indexOf(k) === i);
    return out.concat(ORDER.filter((k) => !out.includes(k)));
  }
  /* 꼼꼼한·바쁜 고객용은 화면 구성(순서·켜고 끄기)을 따로 가진다 */
  const QUICK_ORDER = ['return', 'takeover', 'common', 'installment', 'rates', 'methods', 'guide', 'outro'];
  // 사이트 기본: 인사 → 비교한 차 → 할부 조건 → 숫자 카드 → 계산 기준 → 두 장 카드 → 뭐가 다를까요 → 담당자
  const SITE_ORDER = ['common', 'installment', 'return', 'takeover', 'rates', 'guide', 'methods', 'outro'];
  const SITE_V = 2; // 사이트 기본 배치가 바뀌면 올린다. 예전 기본으로 저장된 사이트 구성은 새 기본으로
  const curLayout = () => ({ order: normalizeOrder(S.section_order), visible: { ...S.visible }, ...(S.view_mode === 'site' ? { v: SITE_V } : {}) });
  function layoutOf(mode) {
    const L = S.layouts[mode];
    if (L && Array.isArray(L.order) && (mode !== 'site' || L.v === SITE_V)) return L;
    if (mode === 'site') return { order: SITE_ORDER.slice(), visible: { ...DEFAULT_VISIBLE, installment_condition: true }, v: SITE_V };
    return mode === 'quick' ? { order: QUICK_ORDER.slice(), visible: { ...S.visible } } : { order: ORDER.slice(), visible: { ...DEFAULT_VISIBLE } };
  }
  function switchView(mode) {
    mode = ['quick', 'site'].includes(mode) ? mode : 'detail';
    if (mode === S.view_mode) return;
    S.layouts[S.view_mode] = curLayout();
    const L = layoutOf(mode);
    S.view_mode = mode; S.section_order = normalizeOrder(L.order); S.visible = { ...DEFAULT_VISIBLE, ...L.visible };
    renderSorter(); compareWarning();
  }
  function renderSorter() { const f = sorter(); if (f && f.contentWindow) f.contentWindow.postMessage({ type: 'streamlit:render', args: { items: sorterItems() } }, '*'); }
  function compareWarning() {
    const n = ['compare_installment', 'compare_rent', 'compare_lease'].filter((k) => S.visible[k]).length;
    let w = $('#cf-compare-warn');
    const need = S.visible.compare !== false && n < 2;
    if (need && !w) {
      w = document.createElement('div'); w.id = 'cf-compare-warn'; w.className = 'cf-alert';
      w.textContent = '이용 방식 비교는 2개 이상 골라 주세요. 저장할 때 할부·렌트로 맞춰져요.';
      const box = K('ed-section-sorter'); box && box.after(w);
    } else if (!need && w) w.remove();
  }
  window.addEventListener('message', (e) => {
    const d = e.data || {}; const f = sorter();
    if (!d.isStreamlitMessage || !f || e.source !== f.contentWindow) return;
    if (d.type === 'streamlit:componentReady') renderSorter();
    else if (d.type === 'streamlit:setFrameHeight') { f.style.height = d.height + 'px'; f.setAttribute('height', d.height); }
    else if (d.type === 'streamlit:setComponentValue') {
      const v = d.value || {};
      S.section_order = normalizeOrder(v.order);
      for (const [k, on] of Object.entries(v.visible || {})) if (k in DEFAULT_VISIBLE) S.visible[k] = !!on;
      for (const [parent, kids] of Object.entries(GROUPS)) if (parent === 'conditions' || parent === 'summary') S.visible[parent] = kids.some((c) => S.visible[c]);
      syncViewBar(); compareWarning(); changed(); saveSettings();
    }
  });

  /* ---------- 미리보기 ---------- */
  function payload() {
    const vis = { ...S.visible };
    return {
      ...(S.quote || {}), customer_name: S.customer_name, contact_name: S.contact_name, contact_phone: S.contact_phone,
      catalog_url: S.catalog_url, finance_mode: S.finance_mode, lease_tax_included: S.lease_tax_included,
      is_corporate: S.is_corporate, installment_prepaid: S.installment_prepaid, installment_rate: S.installment_rate,
      insurance_annual: S.insurance_annual, installment_resale_pct: S.installment_resale_pct,
      section_order: normalizeOrder(S.section_order), visible_sections: vis, view_mode: S.view_mode,
    };
  }
  const DEMO = { car_name: '기아 카니발 가솔린 1.6 터보 하이브리드 2WD 7인승 노블레스', car_option: '-', car_price: 47810000, months: 60,
    mileage: '2만Km', rent_monthly_pay: 600930, rent_deposit: 0, cc_text: '1598', cc_raw_text: '1598cc', fuel_text: '하이브리드',
    passenger_count: 7, car_shape: '일반', rent_resale_pct: 58 };
  let pvSeq = 0;
  const renderPreview = debounce(async () => {
    const seq = ++pvSeq;
    const p = payload(); if (!S.quote) Object.assign(p, DEMO, { ...p, ...DEMO });
    try {
      const d = await call('preview', { payload: p });
      if (seq !== pvSeq) return;
      const f = $('#pv');
      f.onload = () => decorate(f);
      f.srcdoc = d.html;
      setBasis(d.basis);
    } catch (e) { if (e.status === 401) relogin(); }
  }, 250);

  function changed() {
    renderHero(); updateSendSide(); renderPreview(); composeTitle();
  }

  /* 미리보기 위 편집: 손잡이를 잡으면 모든 칸이 제목 줄로 줄어들고, 인사말도 숨길 수 있다 */
  const EDIT_CSS = `
  body.cf-collapse main>section.section{padding-top:14px!important;padding-bottom:14px!important;margin:8px 0!important}
  body.cf-collapse main>section.section>*:not(.head):not(.pv-grip):not(.pv-sw){display:none!important}
  body.cf-collapse main>section.section .head{margin-bottom:0!important}
  body.cf-collapse main>section.intro{display:none!important}
  .app{border:0!important;border-radius:0!important;margin:0 auto!important;box-shadow:none!important;min-height:0!important}
  html,body{overflow:hidden!important}
  .brand:before{display:none!important}
  html{scrollbar-width:none}html::-webkit-scrollbar{display:none}
  .cf-drag{box-shadow:0 14px 30px #1543a740!important;outline:2px solid #2563eb;z-index:20;background:#fff!important;opacity:1!important}
  .pv-grip{touch-action:none}
  .intro .pv-sw.cf-intro-sw{top:12px;right:132px;opacity:1}
  .intro.cf-intro-off{padding:14px 18px!important;min-height:0!important;background:#e9edf5!important}
  .intro.cf-intro-off>*:not(.pv-sw):not(.cf-intro-badge):not(.pv-replay){display:none!important}
  .intro .cf-intro-badge{display:none}
  .intro.cf-intro-off .cf-intro-badge{display:block;font-size:13px;font-weight:800;color:#8a97b2;text-decoration:line-through}
  .intro.cf-intro-off .pv-replay{display:none}
  body.cf-collapse main.sv>section.section[data-cf-name]{display:flex!important;align-items:center;height:52px;box-sizing:border-box;padding:0 90px 0 18px!important;margin:0 0 8px!important;background:#fff!important;border-radius:14px!important;border:1px solid #e6e9ef!important;box-shadow:none!important}
  body.cf-collapse main.sv>section.section[data-cf-name]:before{content:attr(data-cf-name);font-size:14.5px;font-weight:800;color:#141416}
  body.cf-collapse main.sv>section.section[data-cf-name].pv-off:before{color:#8a97b2;text-decoration:line-through}
  body.cf-collapse main.sv>section.section[data-cf-name].pv-off>b,body.cf-collapse main.sv>section.section[data-cf-name].pv-off>small{display:none!important}
  body.cf-collapse main.sv>section.section[data-cf-name] .pv-grip,body.cf-collapse main.sv>section.section[data-cf-name] .pv-sw{top:50%!important;transform:translateY(-50%)}
  body.cf-collapse main.sv>section.section.cf-drag{border-color:#2563eb!important}
  body.cf-collapse main.sv>.sv-intro{display:block!important}`;
  const SITE_NAMES = { 'sv-num': '숫자 카드', common: '비교한 차', installment: '할부 조건', rates: '계산 기준', outro: '담당자',
    guide: (d) => (d.querySelector('main.sv.lease') ? '리스' : '장기렌트') + ' 두 장 카드',
    methods: (d) => '할부랑 ' + (d.querySelector('main.sv.lease') ? '리스' : '렌트') + ', 뭐가 다를까요' };
  function decorate(frame) {
    const doc = frame.contentDocument; const win = frame.contentWindow; if (!doc) return;
    const st = doc.createElement('style'); st.textContent = EDIT_CSS; doc.head.appendChild(st);
    const ready = () => {
      // 인사말 켜고 끄기
      const intro = doc.getElementById('intro');
      const site = !!doc.querySelector('.sv-app');
      // 사이트 화면: 인사('할부로 살까, 렌트로 탈까?')는 늘 보인다. 끌 때 칸마다 이름표
      if (site) $$('main > .section[id]', doc).forEach((sec) => { const n = SITE_NAMES[sec.id]; if (n) sec.dataset.cfName = typeof n === 'function' ? n(doc) : n; });
      if (intro && !site && !$('.cf-intro-sw', intro)) {
        const sw = doc.createElement('button'); sw.className = 'pv-sw cf-intro-sw' + (S.visible.intro === false ? ' off' : ''); sw.title = '인사말 보이기/숨기기';
        const badge = doc.createElement('b'); badge.className = 'cf-intro-badge'; badge.textContent = '인사말 · 고객에게 안 보여요';
        intro.classList.toggle('cf-intro-off', S.visible.intro === false);
        sw.addEventListener('click', (e) => { e.stopPropagation(); S.visible.intro = S.visible.intro === false; sw.classList.toggle('off', S.visible.intro === false);
          intro.classList.toggle('cf-intro-off', S.visible.intro === false); saveSettings(); renderHero(); updateSendSide(); });
        intro.append(badge, sw);
      }
      // 손잡이: 잡으면 줄어들고, 놓으면 펼쳐진다
      $$('.pv-grip', doc).forEach((g) => {
        if (g.dataset.cf) return; g.dataset.cf = '1';
        const sec = g.closest('.section');
        g.addEventListener('mousedown', (e) => { e.stopImmediatePropagation(); }, true);
        g.addEventListener('pointerdown', (e) => startDrag(e, sec, frame));
      });
    };
    // 미리보기 높이 = 고객 화면 전체 길이. 카드 뒤집기·섹션 켜고 끄기로 길이가 바뀌면 따라간다
    const fit = () => { if (frame.dataset.hold) return; const h = Math.max(600, Math.ceil($('.app', doc)?.getBoundingClientRect().height || doc.body.scrollHeight) + 16);
      if (Math.abs((parseFloat(frame.style.height) || 0) - h) > 2) frame.style.setProperty('height', h + 'px', 'important'); };
    const watch = () => { fit(); try { new win.ResizeObserver(fit).observe($('.app', doc) || doc.body); } catch (_) {} setTimeout(fit, 400); setTimeout(fit, 1500); };
    if (doc.readyState === 'complete') { setTimeout(ready, 0); watch(); } else win.addEventListener('load', () => { setTimeout(ready, 0); watch(); });
  }
  function startDrag(e, sec, frame) {
    // 미리보기는 고객 화면 길이만큼 펼쳐져 있고 스크롤은 바깥 페이지가 한다. 잡는 동안엔 높이를 고정해 화면이 접혀 보이지 않게
    e.preventDefault(); sec.draggable = false;
    const doc = frame.contentDocument; const main = sec.parentElement;
    const sc = $('[data-testid=stMain]') || document.scrollingElement;
    frame.dataset.hold = '1';
    const before = sec.getBoundingClientRect().top;
    doc.body.classList.add('cf-collapse'); sec.classList.add('cf-drag');
    sc.scrollBy(0, sec.getBoundingClientRect().top - before);
    let y = e.clientY; let raf = 0;
    const movable = () => $$(':scope > .section[id]:not(#intro)', main);
    // 자리가 바뀔 때 다른 칸들이 툭 튀지 않고 미끄러지게 (FLIP)
    const slide = (fn) => {
      const list = movable().filter((s) => s !== sec); const before = new Map(list.map((s) => [s, s.getBoundingClientRect().top]));
      fn();
      list.forEach((s) => { const d = before.get(s) - s.getBoundingClientRect().top; if (!d) return;
        s.style.transition = 'none'; s.style.transform = `translateY(${d}px)`; s.getBoundingClientRect();
        s.style.transition = 'transform .18s cubic-bezier(.2,.8,.2,1)'; s.style.transform = '';
        setTimeout(() => { s.style.transition = ''; }, 200); });
    };
    const reorder = () => {
      const others = movable().filter((s) => s !== sec);
      const target = others.find((s) => { const r = s.getBoundingClientRect(); return y < r.top + r.height / 2; });
      if (target) { if (sec.nextElementSibling !== target) slide(() => main.insertBefore(sec, target)); }
      else { const last = others[others.length - 1]; if (last && last.nextElementSibling !== sec) slide(() => last.after(sec)); }
    };
    const auto = () => {
      const top = frame.getBoundingClientRect().top, outer = top + y, h = window.innerHeight; let dy = 0;
      if (outer < 150) dy = -Math.ceil((150 - outer) / 5); else if (outer > h - 70) dy = Math.ceil((outer - h + 70) / 5);
      if (dy) { const was = sc.scrollTop; sc.scrollBy(0, dy); y += sc.scrollTop - was; reorder(); }
      raf = requestAnimationFrame(auto);
    };
    raf = requestAnimationFrame(auto);
    const move = (ev) => { y = ev.clientY; reorder(); };
    const outer = (ev) => { y = ev.clientY - frame.getBoundingClientRect().top; reorder(); };
    const up = () => {
      cancelAnimationFrame(raf);
      doc.removeEventListener('pointermove', move); doc.removeEventListener('pointerup', up); doc.removeEventListener('pointercancel', up);
      window.removeEventListener('pointermove', outer); window.removeEventListener('pointerup', up);
      const top = sec.getBoundingClientRect().top;
      doc.body.classList.remove('cf-collapse'); sec.classList.remove('cf-drag');
      sc.scrollBy(0, sec.getBoundingClientRect().top - top);
      delete frame.dataset.hold;
      // 사이트 화면의 숫자 카드(sv-num)는 반납·인수 비교 자리
      const order = movable().flatMap((s) => (s.id === 'sv-num' ? ['return', 'takeover'] : [s.id])).filter((id) => id in LABELS);
      S.section_order = normalizeOrder(order);
      renderSorter(); changed(); saveSettings();
    };
    doc.addEventListener('pointermove', move); doc.addEventListener('pointerup', up); doc.addEventListener('pointercancel', up);
    window.addEventListener('pointermove', outer); window.addEventListener('pointerup', up);
  }

  /* 미리보기 위 줄: 꼼꼼한/바쁜 고객용 · 만기 반납/인수 */
  function buildViewBar() {
    const guide = tpl('t-dlg-guide'); if (!guide) return;
    const seg = $('.st-key-sg_kind', guide); const pills = $('.st-key-sg_cat_c', guide);
    const bar = document.createElement('div'); bar.id = 'cf-viewbar';
    const a = seg.cloneNode(true); a.className = a.className.replace('st-key-sg_kind', 'st-key-cf-view');
    const segBtns = $$('button', a); const segProto = segBtns[0];
    segBtns.forEach((b) => b.remove());
    const segBox = segProto.parentElement || $('[data-testid=stButtonGroup] > div', a);
    const host = $$('[data-testid=stButtonGroup] > div', a)[0];
    [['site', '🌐', '사이트'], ['detail', '🔍', '꼼꼼해요'], ['quick', '⚡', '바빠요']].forEach(([v, ico, label]) => {
      const b = segProto.cloneNode(true); b.dataset.v = v; $('[data-testid=stIconEmoji]', b).textContent = ico; $('p', b).textContent = label;
      if (v === 'site') { b.classList.add('cf-rec'); const t = document.createElement('span'); t.className = 'cf-rec-badge'; t.textContent = '추천'; b.appendChild(t); }
      b.addEventListener('click', () => { switchView(v); syncViewBar(); changed(); saveSettings(); }); host.appendChild(b);
    });
    const p = pills.cloneNode(true); p.className = p.className.replace('st-key-sg_cat_c', 'st-key-cf-ends');
    const pHost = $$('[data-testid=stButtonGroup] > div', p)[0]; const pProto = $('button', pHost); $$('button', pHost).forEach((b) => b.remove());
    const endLab = document.createElement('span'); endLab.className = 'cf-ends-lab'; endLab.textContent = '만기 때 비교'; pHost.appendChild(endLab);
    [['summary_return', '반납'], ['summary_takeover', '인수']].forEach(([k, label]) => {
      const b = pProto.cloneNode(true); b.dataset.k = k; $('p', b).textContent = label;
      const chk = document.createElement('span'); chk.className = 'cf-chk'; chk.setAttribute('aria-hidden', 'true'); b.prepend(chk);
      b.addEventListener('click', () => {
        const other = k === 'summary_return' ? 'summary_takeover' : 'summary_return';
        S.visible[k] = S.visible[k] === false;
        if (!S.visible[k] && S.visible[other] === false) { S.visible[other] = true; toast('반납·인수 비교 중 하나는 켜 둬야 해요'); }
        S.visible.summary = S.visible.summary_return !== false || S.visible.summary_takeover !== false;
        syncViewBar(); renderSorter(); changed(); saveSettings();
      });
      pHost.appendChild(b);
    });
    for (const el of [a, p]) { const lab = $('[data-testid=stWidgetLabel]', el); if (lab) lab.remove(); }
    bar.append(a, p);
    const pv = K('customer-preview'); pv && pv.parentElement.insertBefore(bar, pv);
    syncViewBar();
  }
  /* 계산 기준표: 가운데 카드 옆에 늘 펼쳐 둔다. 고객 화면 '계산에 사용한 기준'과 같은 표, 초록이 지금 견적 */
  function buildBasisRail() {
    const step = K('ed-step-quote'); if (!step || $('#cf-basis')) return;
    const col = step.closest('[data-testid=stColumn]'); const box = col && col.querySelector(':scope>[data-testid=stVerticalBlock]');
    if (!box) return;
    const rail = document.createElement('aside'); rail.id = 'cf-basis';
    rail.innerHTML = '<div class="cf-basis-top"><b>계산 기준표</b><small>초록 = 현재 할부 조건 · 참고하면 좋아요</small></div><div class="cf-basis-body"></div>';
    box.appendChild(rail); box.classList.add('cf-railed');
    const kids = [...box.children]; const hero = K('ed-hero'); const top = kids.findIndex((k) => hero && k.contains(hero));
    if (top >= 0) kids[top].classList.add('cf-span');
    kids.forEach((k, i) => { if (k !== rail) { k.style.gridRow = String(i + 1); k.classList.toggle('cf-after', i > top); } });
    rail.style.gridRow = `${top + 2} / ${kids.length}`;
  }
  function setBasis(html) {
    buildBasisRail();
    const body = $('#cf-basis .cf-basis-body'); if (!body || typeof html !== 'string' || !html) return;
    if (body.innerHTML !== html) body.innerHTML = html;
    try { localStorage.setItem('cf_basis_v1', html); } catch (_) {}
  }
  // 첫 화면: 지난번 기준표를 바로 띄우고, 로그인 확인과 동시에 미리보기를 먼저 받아 둔다
  function earlyPreview() {
    try { const c = localStorage.getItem('cf_basis_v1'); if (c) setBasis(c); else buildBasisRail(); } catch (_) { buildBasisRail(); }
    const seq = pvSeq; const p = payload(); Object.assign(p, DEMO, { ...p, ...DEMO });
    call('preview', { payload: p }).then((d) => {
      setBasis(d.basis);
      if (pvSeq !== seq) return;
      const f = $('#pv'); f.onload = () => decorate(f); f.srcdoc = d.html;
    }).catch(() => {});
  }
  /* 왼쪽: 보이는 게 없는 칸(스타일만 든 칸)이 줄 간격만 차지하지 않게 접는다 */
  function tidySidebar() {
    $$('[data-testid=stSidebarUserContent] [data-testid=stElementContainer]').forEach((el) => {
      if (el.innerText.trim() || $('input,button,img,hr,textarea,iframe', el)) return;
      el.classList.add('cf-void');
    });
  }
  function composeTitle() {
    const box = K('ed-step-compose');
    if (box) {
      const h = [...box.querySelectorAll('*')].find((n) => n.childElementCount === 0 && /^고객 화면 구성/.test(n.textContent.trim()));
      if (h) h.textContent = '고객 화면 구성 · ' + ({ quick: '바빠요', site: '사이트' }[S.view_mode] || '꼼꼼해요');
    }
  }
  function syncViewBar() {
    composeTitle();
    $$('#cf-viewbar .st-key-cf-view button').forEach((b) => b.setAttribute('aria-checked', String(b.dataset.v === S.view_mode)));
    $$('#cf-viewbar .st-key-cf-ends button').forEach((b) => b.setAttribute('aria-checked', String(S.visible[b.dataset.k] !== false)));
  }

  /* ---------- 보내기: PDF · 저장 · 이력 ---------- */
  let SIDE_SAVED = null;
  function sideParts() {
    if (SIDE_SAVED) return SIDE_SAVED;
    const t = tpl('t-side-saved');
    const pdfRow = $('.st-key-ed-pdf-pv', t).closest('[data-testid=stLayoutWrapper]') || $('.st-key-ed-pdf-pv', t).closest('[data-testid=stHorizontalBlock]');
    const pdfImg = $('.st-key-ed-pdf-img', t);
    const hist = $('.st-key-history_0', t).closest('[data-testid=stLayoutWrapper]') || $('.st-key-history_0', t).closest('[data-testid=stHorizontalBlock]');
    SIDE_SAVED = { pdfRow, pdfImg, hist };
    return SIDE_SAVED;
  }
  function updateSendSide() {
    const pdf = K('ed-pdf'); if (pdf) pdf.style.display = S.quote ? '' : 'none';
    const fresh = S.pdf && S.pdf.sig === pdfSig();
    $$('.cf-pdf-extra').forEach((n) => n.remove());
    if (fresh && pdf) {
      const { pdfRow, pdfImg } = sideParts();
      const row = pdfRow.cloneNode(true); row.classList.add('cf-pdf-extra');
      const img = pdfImg.cloneNode(true); img.classList.add('cf-pdf-extra');
      const hint = document.createElement('div'); hint.className = 'cf-pdf-extra cf-pdf-hint';
      hint.innerHTML = '<span>ⓘ PDF 속 버튼이 안 눌리는 고객도 있어요. 필요하면 링크도 함께 보내 주세요.</span><button type="button">링크 복사</button>';
      $('button', hint).addEventListener('click', async (e) => { try { await navigator.clipboard.writeText(S.pdf.link || ''); e.target.textContent = '복사됨 ✓'; } catch (_) {} });
      pdf.after(row, img, hint);
      $('.st-key-ed-pdf-pv button', row).addEventListener('click', () => showPages('t-dlg-pdf', S.pdf));
      $('.st-key-ed-pdf-dl button', row).addEventListener('click', () => download(S.pdf.pdf, pdfName(), 'application/pdf'));
      $('.st-key-ed-pdf-img button', img).addEventListener('click', () => makeImages());
      if (!S.pdf.link) hint.remove();
    }
    renderHistory();
  }
  const pdfSig = () => JSON.stringify(payload());
  function pdfName() {
    let c = (S.customer_name || '고객').trim() || '고객'; if (!c.endsWith('님')) c += '님';
    return `${c}_할부${S.finance_mode === 'lease' ? '리스' : '렌트'}_총비용비교_카프리오.pdf`;
  }
  function busy(btn, on, text) {
    if (!btn) return; const p = $('p', btn);
    if (on) { btn.dataset.label = p.textContent; p.textContent = text; btn.disabled = true; } else { p.textContent = btn.dataset.label || p.textContent; btn.disabled = false; }
  }
  // 서버가 PDF 대신 비교서 HTML을 주면(버셀) 크롬 함수로 찍는다
  async function pdfCall(body) {
    const d = await call('pdf', body);
    if (!d.html) return d;
    const res = await fetch('/api/pdf', { method: 'POST', credentials: 'same-origin', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ html: d.html, image: !!body.image }) });
    let out = {}; try { out = await res.json(); } catch (_) {}
    if (!res.ok) { const e = new Error(out.error || 'PDF를 만들지 못했어요. 잠시 후 다시 눌러 주세요.'); e.status = res.status; throw e; }
    return out;
  }
  async function makePdf() {
    if (!S.quote) return;
    const btn = $('.st-key-ed-pdf button'); busy(btn, true, 'PDF 만드는 중…');
    try {
      let link = '';
      try { const s = await call('save', { payload: payload(), settings: settingsBody() }); link = s.url; } catch (_) {}
      const d = await pdfCall({ payload: payload(), link });
      S.pdf = { sig: pdfSig(), pdf: d.pdf, pages: d.pages, link };
      updateSendSide();
    } catch (e) { toast(e.message, 'warn'); }
    finally { busy(btn, false); }
  }
  async function makeImages() {
    const btn = $('.cf-pdf-extra .st-key-ed-pdf-img button'); busy(btn, true, '사진 만드는 중…');
    try {
      if (!S.pdfImg || S.pdfImg.sig !== pdfSig()) { const d = await pdfCall({ payload: payload(), image: true }); S.pdfImg = { sig: pdfSig(), pages: d.pages }; }
      showPages('t-dlg-img', S.pdfImg, true);
    } catch (e) { toast(e.message, 'warn'); }
    finally { busy(btn, false); }
  }
  function download(b64, name, mime) {
    const bin = atob(b64); const u = new Uint8Array(bin.length); for (let i = 0; i < bin.length; i++) u[i] = bin.charCodeAt(i);
    const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([u], { type: mime })); a.download = name; document.body.appendChild(a); a.click();
    setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 1000);
  }

  // 대화상자 (스트림릿 모양)
  function openDialog(id, title) {
    closeDialog();
    const d = tpl(id); if (!d) return null;
    d.id = 'cf-dialog';
    if (title) { const h = $('h2 p', d); if (h) h.textContent = title; }
    document.body.appendChild(d); document.body.style.overflow = 'hidden';
    const close = () => closeDialog();
    $('button[aria-label=Close]', d).addEventListener('click', close);
    d.addEventListener('mousedown', (e) => { if (!e.target.closest('section[role=dialog]')) close(); });
    return d;
  }
  function closeDialog() { const d = $('#cf-dialog'); if (d) d.remove(); document.body.style.overflow = ''; }
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape') { closeDialog(); closePop(); } });

  function showPages(id, data, perPage) {
    const d = openDialog(id); if (!d) return;
    const imgs = $$('img', d);
    const cols = imgs.map((im) => im.closest('[data-testid=stColumn]'));
    const pages = data.pages || [];
    cols.forEach((col, i) => {
      if (!col) return;
      if (i >= pages.length) { col.remove(); return; }
      const im = $('img', col); im.src = 'data:image/png;base64,' + pages[i]; im.removeAttribute('srcset');
      const cap = $('[data-testid=stCaptionContainer] p', col); if (cap && !perPage) cap.textContent = `${i + 1} / ${pages.length}장`;
      if (perPage) {
        if (!$('button', col)) { const src = cols.find((c) => c && $('[data-testid=stDownloadButton]', c)); const b0 = src && $('[data-testid=stDownloadButton]', src).closest('.stElementContainer'); if (b0) col.querySelector('[data-testid=stVerticalBlock]').appendChild(b0.cloneNode(true)); }
        const btn = $('button', col); const name = ['앞장', '뒷장'][i] || `${i + 1}장`;
        if (btn) { $('p', btn).textContent = `🖼️ ${name} 받기`; btn.addEventListener('click', () => download(pages[i], `${pdfName().replace(/\.pdf$/, '')}_${name}.png`, 'image/png')); }
      }
    });
    if (!perPage) { const dl = $$('button', d).find((b) => /PDF 받기/.test(b.textContent)); dl && dl.addEventListener('click', () => download(data.pdf, pdfName(), 'application/pdf')); }
  }

  function settingsBody() {
    return { section_order: normalizeOrder(S.section_order), visible_sections: S.visible, contact_name: S.contact_name,
      contact_phone: S.contact_phone, view_mode: S.view_mode, layouts: { ...S.layouts, [S.view_mode]: curLayout() } };
  }
  const ME_KEY = 'cf_me_v1';
  const readMe = () => { try { return JSON.parse(localStorage.getItem(ME_KEY) || 'null'); } catch (_) { return null; } };
  const keepMe = (d) => { try { localStorage.setItem(ME_KEY, JSON.stringify(d)); } catch (_) {} };
  const saveSettings = debounce(() => {
    const body = settingsBody(); const me = readMe();
    if (me && S.staff && me.staff && me.staff.staffId === S.staff.staffId) keepMe({ ...me, settings: { ...(me.settings || {}), ...body } });
    call('settings', body).catch(() => {});
  }, 800);

  async function save() {
    if (!S.quote) { toast('저장할 견적 데이터가 없습니다.', 'warn'); return; }
    const btn = $('.st-key-ed-save button'); busy(btn, true, '저장 중…');
    try {
      const d = await call('save', { payload: payload(), settings: settingsBody() });
      const q = S.quote; const short = q.car_name.length > 15 ? q.car_name.slice(0, 15) + '...' : q.car_name;
      S.history.push({ title: `${short}\n월 ${won(q.rent_monthly_pay)}원｜${q.months}개월｜${q.mileage}`, url: d.url, message: d.message, snap: snapshot() });
      S.history = S.history.slice(0, 5);
      S.savedSig = sig(); S.savedCount += 1;
      changed();
      if (progress().done.send && Object.values(progress().done).every(Boolean)) confetti();
    } catch (e) { if (e.status === 401) return relogin(); toast(e.message, 'warn'); }
    finally { busy(btn, false); }
  }
  /* 저장 전 한 번: 카탈로그 링크 넣기 안내 팝업. '다시 보지 않기'를 누르면 이 브라우저에서는 계속 안 뜬다 */
  const CAT_OFF = 'cf_cat_guide_off';
  const catGuideOff = () => { try { return localStorage.getItem(CAT_OFF) === '1'; } catch (_) { return false; } };
  function closeCatalogPrompt() { const w = $('#cf-catpop'); if (w) w.remove(); document.body.style.overflow = ''; }
  function openCatalogPrompt() {
    closeCatalogPrompt();
    const q = S.quote, fin = S.finance_mode === 'lease' ? '리스' : '렌트';
    const w = document.createElement('div'); w.id = 'cf-catpop';
    w.innerHTML = `<div class="cp-box" role="dialog" aria-modal="true" aria-labelledby="cp-t"><button type="button" class="cp-x" aria-label="닫기">✕</button>
      <h3 id="cp-t">보내기 전에 하나만 더 넣어 볼까요?</h3><p>넣으면 고객님이 더 좋아하실 거예요!</p>
      <div class="cp-cols">
        <section><div class="cp-h">할인</div><iframe class="cp-guide" src="/editor/guide-mini.html?k=disc&wait=1" title="할인 넣는 법" scrolling="no"></iframe>
          <label class="cp-lab" for="cp-rd">${fin} 할인</label><input id="cp-rd" class="cp-in" inputmode="numeric" placeholder="0" value="${q.rent_discount ? won(q.rent_discount) : ''}">
          <label class="cp-lab" for="cp-id">할부 할인 <small>(선택)</small></label><input id="cp-id" class="cp-in" inputmode="numeric" placeholder="0" value="${q.installment_discount ? won(q.installment_discount) : ''}">
          <div class="cp-live"></div></section>
        <section><div class="cp-h">카탈로그</div><iframe class="cp-guide" src="/editor/guide-mini.html?k=cat&wait=1" title="카탈로그 링크 넣는 법" scrolling="no"></iframe>
          <label class="cp-lab" for="cp-in">카탈로그 링크</label><input id="cp-in" class="cp-in" type="url" placeholder="여기에 붙여넣기 (Ctrl + V)" autocomplete="off" value="${esc(S.catalog_url)}">
          <div class="cp-err" role="alert"></div></section>
      </div>
      <div class="cp-foot"><label class="cp-off"><input type="checkbox"> 다시 보지 않기</label><button type="button" class="cp-skip">그냥 저장</button><button type="button" class="cp-ok">넣고 저장</button></div></div>`;
    document.body.appendChild(w); document.body.style.overflow = 'hidden';
    // 안내 재생: 할인 먼저, 끝나면 카탈로그 (각자 끝 화면에서 멈춤)
    const [gd, gc] = $$('.cp-guide', w); let started = false;
    const go = () => { if (started) return; started = true; gd.contentWindow.postMessage({ cmd: 'play' }, '*'); };
    let loaded = 0; for (const f of [gd, gc]) f.addEventListener('load', () => { if (++loaded === 2) go(); });
    const onMsg = (e) => {
      if (!document.body.contains(w)) { removeEventListener('message', onMsg); return; }
      if (e.source === gd.contentWindow && e.data && e.data.guide === 'done' && !gc.dataset.played) { gc.dataset.played = '1'; gc.contentWindow.postMessage({ cmd: 'play' }, '*'); }
    };
    addEventListener('message', onMsg);
    const inp = $('#cp-in', w), rd = $('#cp-rd', w), idc = $('#cp-id', w), err = $('.cp-err', w), off = $('.cp-off input', w), live = $('.cp-live', w);
    const remember = () => { if (off.checked) { try { localStorage.setItem(CAT_OFF, '1'); } catch (_) {} } };
    const showLive = () => {
      const base = q.rent_monthly_pay, cut = discountCut(rd.value, S.installment_rate, q.months, q.rent_resale_pct);
      live.innerHTML = cut > 0 ? `${fin} 월 <s>${won(base)}원</s> → <b>${won(base - cut)}원</b><small>할인 반영 예상</small>` : '';
    };
    for (const el of [rd, idc]) el.addEventListener('input', () => { const n = toInt(el.value); el.value = n ? won(n) : ''; showLive(); });
    showLive();
    const done = (apply) => {
      if (apply) {
        const v = inp.value.trim();
        if (v && !/^https:\/\/\S+$/.test(v)) { err.textContent = 'https:// 로 시작하는 주소를 붙여넣어 주세요.'; inp.focus(); return; }
        if (v) { S.catalog_url = v; setVal('catalog_url', v); }
        q.rent_discount = toInt(rd.value); q.installment_discount = toInt(idc.value);
        S.quick.finPrice = q.rent_discount ? won(q.rent_discount) : ''; S.quick.instPrice = q.installment_discount ? won(q.installment_discount) : '';
        fillQuick(); changed();
      }
      remember(); closeCatalogPrompt(); save();
    };
    $('.cp-ok', w).addEventListener('click', () => done(true));
    $('.cp-skip', w).addEventListener('click', () => done(false));
    $('.cp-x', w).addEventListener('click', () => { remember(); closeCatalogPrompt(); });
    w.addEventListener('mousedown', (e) => { if (e.target === w) { remember(); closeCatalogPrompt(); } });
    inp.addEventListener('input', () => { err.textContent = ''; });
    w.addEventListener('keydown', (e) => { if (e.key === 'Escape') closeCatalogPrompt(); });
    setTimeout(() => rd.focus(), 60);
  }
  function snapshot() {
    return JSON.parse(JSON.stringify({ quote: S.quote, raw: inputOf('raw_quote_input').value, quick: S.quick, finance_mode: S.finance_mode,
      lease_tax_included: S.lease_tax_included, visible: S.visible, section_order: S.section_order, view_mode: S.view_mode, layouts: S.layouts }));
  }
  function clearHistory() {
    S.history = []; S.raw = ''; setVal('raw_quote_input', ''); changed();
  }
  function renderHistory() {
    $$('.cf-hist').forEach((n) => n.remove());
    const cap = [...$$('.st-key-ed-send-side [data-testid=stCaptionContainer]')].find((c) => /저장된 견적이 없습니다/.test(c.textContent));
    const capBox = cap && cap.closest('[data-testid=stElementContainer]');
    if (capBox) capBox.style.display = S.history.length ? 'none' : '';
    if (!S.history.length) return;
    const { hist } = sideParts();
    const anchor = capBox || K('ed-clear');
    S.history.forEach((item, i) => {
      const row = hist.cloneNode(true); row.classList.add('cf-hist');
      $$('.st-key-history_0 p', row).forEach((p) => { p.textContent = `견적 ${i + 1}`; });
      const tip = $('[data-testid=stTooltipHoverTarget]', row); if (tip) tip.title = item.title;
      $$('.st-key-history_0 button', row).forEach((b) => b.addEventListener('click', () => restore(item.snap)));
      const slot = $('.snap-iframe', row);
      if (slot) {
        const b = document.createElement('button'); b.type = 'button'; b.className = 'cf-kakao'; b.textContent = '카톡 문구 복사';
        b.addEventListener('click', async () => { try { await navigator.clipboard.writeText(item.message); b.textContent = '복사됨 ✓'; b.classList.add('done'); } catch (_) { toast('복사가 막혔어요. 다시 눌러 주세요', 'warn'); } });
        slot.replaceWith(b);
      }
      anchor.parentElement.insertBefore(row, anchor);
    });
  }
  function restore(s) {
    if (!s) return;
    S.quote = s.quote; S.quick = s.quick; S.finance_mode = s.finance_mode; S.lease_tax_included = s.lease_tax_included;
    S.visible = s.visible; S.section_order = s.section_order; S.view_mode = s.view_mode; if (s.layouts) S.layouts = s.layouts;
    S.raw = (s.raw || '').trim(); setVal('raw_quote_input', s.raw || '');
    fillQuick(); setFinanceRadio(S.finance_mode); renderSorter(); syncViewBar(); changed();
  }
  function confetti() {
    const c = document.createElement('canvas'); c.style.cssText = 'position:fixed;inset:0;width:100vw;height:100vh;pointer-events:none;z-index:999999';
    document.body.appendChild(c); const x = c.getContext('2d'); const W = c.width = innerWidth, H = c.height = innerHeight;
    const col = ['#2563eb', '#60a5fa', '#93c5fd', '#facc15', '#34d399', '#f472b6'];
    const P = Array.from({ length: 160 }, () => ({ x: W / 2 + (Math.random() - .5) * W * .3, y: H * .3, vx: (Math.random() - .5) * 14, vy: -Math.random() * 14 - 4,
      s: Math.random() * 7 + 4, r: Math.random() * 6, vr: (Math.random() - .5) * .3, c: col[Math.floor(Math.random() * col.length)] }));
    let t = 0; (function f() { x.clearRect(0, 0, W, H); P.forEach((p) => { p.vy += .35; p.vx *= .99; p.x += p.vx; p.y += p.vy; p.r += p.vr;
      x.save(); x.translate(p.x, p.y); x.rotate(p.r); x.fillStyle = p.c; x.globalAlpha = Math.max(0, 1 - t / 150); x.fillRect(-p.s / 2, -p.s / 4, p.s, p.s / 2); x.restore(); });
    if (++t < 160) requestAnimationFrame(f); else c.remove(); })();
  }

  /* ---------- 보냈던 고객 링크로 다시 불러오기 (CRM에서 링크를 넣어 열어도 같은 동작) ---------- */
  async function loadLink(value) {
    const v = String(value || '').trim(); if (!v) return;
    try {
      const { payload: p } = await call('load', { q: v });
      const keys = ['car_name', 'car_option', 'car_price', 'installment_car_price', 'finance_car_price', 'months', 'mileage',
        'rent_monthly_pay', 'rent_deposit', 'cc_text', 'cc_raw_text', 'fuel_text', 'passenger_count', 'car_shape', 'rent_resale_pct'];
      setQuote(Object.fromEntries(keys.map((k) => [k, p[k]])));
      S.raw = ''; setVal('raw_quote_input', '');
      S.customer_name = String(p.customer_name || '').trim(); setVal('customer_name', S.customer_name);
      S.catalog_url = p.catalog_url || ''; setVal('catalog_url', S.catalog_url);
      S.is_corporate = !!p.is_corporate; setCheck(K('is_corporate_checkbox'), S.is_corporate);
      S.installment_prepaid = toInt(p.installment_prepaid); setVal('installment_prepaid_input', won(S.installment_prepaid));
      S.installment_rate = toNum(p.installment_rate, 5.8); setVal('installment_rate_input', S.installment_rate.toFixed(2));
      S.insurance_annual = toInt(p.insurance_annual) || 1000000; setVal('insurance_annual_input', won(S.insurance_annual)); S.insTouched = true;
      S.installment_resale_pct = Math.round(toNum(p.installment_resale_pct, 50)); setVal('installment_resale_pct_input', S.installment_resale_pct);
      S.finance_mode = p.finance_mode === 'lease' ? 'lease' : 'rent'; S.lease_tax_included = !!p.lease_tax_included;
      // 그 링크를 만들 때의 화면 구성도 그대로
      if (p.visible_sections && typeof p.visible_sections === 'object') S.visible = { ...DEFAULT_VISIBLE, ...p.visible_sections };
      if (Array.isArray(p.section_order)) S.section_order = normalizeOrder(p.section_order);
      if (p.view_mode) S.view_mode = ['quick', 'site'].includes(p.view_mode) ? p.view_mode : 'detail';
      setFinanceRadio(S.finance_mode); renderSorter(); syncViewBar(); compareWarning();
      S.savedSig = null; changed();
      toast('불러왔어요. 고치고 저장하면 새 링크가 만들어져요');
    } catch (e) { if (e.status === 401) return relogin(); toast(e.message, 'warn'); }
  }

  /* ---------- 개념·고객 질문 ---------- */
  let GUIDE = null;
  async function openGuide() {
    const ctx = { rate: S.installment_rate, prepaid: S.installment_prepaid, ins: S.insurance_annual, resale: S.installment_resale_pct, corp: S.is_corporate };
    try { GUIDE = await call('guide', { ctx }); } catch (e) { if (e.status === 401) return relogin(); toast(e.message, 'warn'); return; }
    const d = openDialog('t-dlg-guide'); if (!d) return;
    const g = { kind: 'c', cat: { c: GUIDE.concept_cats[0], q: GUIDE.question_cats[0] }, thread: [], q: '' };
    const body = $('[data-testid=stVerticalBlock] [data-testid=stVerticalBlock]', d) || $('[data-testid=stVerticalBlock]', d);
    const seg = $('.st-key-sg_kind', d); const catBox = $('.st-key-sg_cat_c', d); const label = [...$$('.sg-label', d)][0];
    const labelBox = label && label.closest('[data-testid=stElementContainer]'); const pickBox = $('.st-key-sg_pick_c', d);
    const pillProto = $('button', pickBox).cloneNode(true); const visibleLabel = $('[data-testid=stSidebar] [data-testid=stWidgetLabel]');
    const input = $('.st-key-sg_q input', d);
    const fillPills = (box, items, picked, onPick) => {
      const host = $$('[data-testid=stButtonGroup] > div', box)[0]; host.innerHTML = '';
      for (const it of items) { const b = pillProto.cloneNode(true); $('p', b).textContent = it.title || it; b.setAttribute('aria-checked', String(picked === (it.id || it)));
        b.addEventListener('click', () => onPick(it)); host.appendChild(b); }
    };
    const pillGroup = (title, items, onPick) => {
      const box = pickBox.cloneNode(true); box.classList.add('cf-dyn');
      const lab = $('[data-testid=stWidgetLabel]', box);
      if (lab && visibleLabel) { lab.className = visibleLabel.className; lab.removeAttribute('visibility'); $('p', lab).textContent = title; }
      fillPills(box, items, null, onPick); return box;
    };
    const ask = (id, reset) => { const t = reset ? [] : g.thread.filter((x) => x !== id); t.push(id); g.thread = t.slice(-4); draw(); };
    const draw = () => {
      $$('.cf-dyn', d).forEach((n) => n.remove());
      const searching = g.q.trim();
      for (const el of [seg, catBox, labelBox, pickBox]) if (el) el.style.display = searching ? 'none' : '';
      if (searching) {
        const toks = searching.toLowerCase().split(/\s+/).filter(Boolean).map((t) => t.replace(/\s+/g, ''));
        const hits = GUIDE.cards.filter((c) => toks.every((t) => c.hay.includes(t)));
        const after = $('.st-key-sg_q', d);
        if (hits.length) after.after(pillGroup('찾은 질문', hits, (c) => ask(c.id, true)));
        else { const e = document.createElement('div'); e.className = 'cf-dyn sg-empty'; e.textContent = '찾는 내용이 없어요. 정근님께 질문을 남겨 주세요. 자주 나오는 질문은 카드로 추가돼요.'; after.after(e); }
      } else {
        $$('button', seg).forEach((b, i) => b.setAttribute('aria-checked', String((i === 0) === (g.kind === 'c'))));
        const cats = g.kind === 'c' ? GUIDE.concept_cats : GUIDE.question_cats;
        fillPills(catBox, cats, g.cat[g.kind], (c) => { g.cat[g.kind] = c; draw(); });
        const titles = GUIDE.cards.filter((c) => c.tab === g.kind && c.cat === g.cat[g.kind]);
        fillPills(pickBox, titles, null, (c) => ask(c.id, true));
      }
      if (!g.thread.length) return;
      const wrap = document.createElement('div'); wrap.className = 'cf-dyn';
      wrap.innerHTML = '<div class="sg-line"></div>' + g.thread.map((id) => { const c = GUIDE.cards.find((x) => x.id === id);
        return `<div class="sg-me"><span>${esc(c.title)}</span></div>${GUIDE.answers[id] || ''}`; }).join('');
      body.appendChild(wrap);
      const last = GUIDE.cards.find((x) => x.id === g.thread[g.thread.length - 1]);
      const rel = (last.rel || []).map((r) => GUIDE.cards.find((x) => x.id === r)).filter((c) => c && !g.thread.includes(c.id));
      if (rel.length) body.appendChild(pillGroup('이어서 물어보기', rel, (c) => ask(c.id, false)));
    };
    $$('button', seg).forEach((b, i) => b.addEventListener('click', () => { g.kind = i === 0 ? 'c' : 'q'; draw(); }));
    input.value = ''; input.addEventListener('input', () => { g.q = input.value; draw(); });
    draw();
  }

  /* ---------- 로그인 ---------- */
  function relogin() { showGate('로그인이 끝났어요. CRM에서 견적 비교 버튼을 다시 눌러 주세요.'); }
  function showGate(msg) {
    let g = $('#cf-gate');
    if (!g) { g = document.createElement('div'); g.id = 'cf-gate'; g.innerHTML = '<div><h2>CRM에서 열어 주세요</h2><p></p></div>'; document.body.appendChild(g); }
    $('p', g).textContent = msg || 'CRM에서 견적 비교 버튼을 누르면 바로 열려요.';
  }
  async function boot() {
    bindTheme();
    const params = new URLSearchParams(location.search);
    const ticket = params.get('ticket'); const q = params.get('q');
    // 지난번 로그인 정보로 화면을 먼저 띄우고, 확인은 뒤에서 (같은 영업자일 때만)
    const cached = readMe();
    const sameStaff = (id) => cached && cached.staff && id && String(cached.staff.staffId) === String(id);
    let early = false;
    if (ticket) {
      history.replaceState(null, '', location.pathname + (q ? '?q=' + encodeURIComponent(q) : ''));
      let tid = null;
      try { tid = JSON.parse(decodeURIComponent(escape(atob(ticket.split('.')[0].replace(/-/g, '+').replace(/_/g, '/'))))).staffId; } catch (_) {}
      const login = call('login', { ticket }); AUTH = login; earlyPreview();
      if (sameStaff(tid)) { early = true; start(cached); if (q) loadLink(q); }
      try { const data = await login; keepMe(data); if (!early) { start(data); if (q) loadLink(q); } }
      catch (e) { showGate(e.message); }
      return;
    }
    earlyPreview();
    if (cached && cached.staff) { early = true; start(cached); if (q) loadLink(q); }
    try {
      const data = await call('me', null, 'GET'); keepMe(data);
      if (!early) { start(data); if (q) loadLink(q); }
      else if (String(data.staff.staffId) !== String(cached.staff.staffId)) location.reload();
    } catch (e) { showGate(''); }
  }
  function start({ staff, settings }) {
    S.staff = staff; settings = settings || {};
    const staffLine = $('.ed-staff'); if (staffLine) staffLine.innerHTML = `<i></i>${esc([staff.name, staff.position].filter(Boolean).join(' '))} · CRM 로그인`;
    S.contact_name = settings.contact_name || [staff.name, staff.position].filter(Boolean).join(' ');
    S.contact_phone = formatPhone(settings.contact_phone || staff.phone);
    if (Array.isArray(settings.section_order)) S.section_order = normalizeOrder(settings.section_order);
    if (settings.visible_sections && typeof settings.visible_sections === 'object') S.visible = { ...DEFAULT_VISIBLE, ...settings.visible_sections };
    if (['detail', 'quick', 'site'].includes(settings.view_mode)) S.view_mode = settings.view_mode;
    // 이번 사이트 기본 배치(SITE_V)를 아직 못 본 영업자는 한 번 사이트 화면·새 기본 배치로 시작. 이후엔 각자 고른 대로
    const siteSeen = settings.layouts && settings.layouts.site && settings.layouts.site.v === SITE_V;
    const prev = S.view_mode; if (!siteSeen) S.view_mode = 'site';
    if (settings.layouts && typeof settings.layouts === 'object') {
      S.layouts = { ...settings.layouts };
      if (!siteSeen && prev !== 'site' && !S.layouts[prev]) S.layouts[prev] = curLayout(); // 쓰던 구성은 그 화면 것으로 남겨 둠
      const L = layoutOf(S.view_mode);
      if (L && Array.isArray(L.order)) { S.section_order = normalizeOrder(L.order); S.visible = { ...DEFAULT_VISIBLE, ...(L.visible || {}) }; }
    } else if (S.view_mode !== 'detail') {
      // 따로 저장하기 전 설정: 저장돼 있던 구성은 꼼꼼해요 것으로 두고, 지금 화면은 기본 배치
      S.layouts[prev === 'site' ? 'detail' : prev] = curLayout(); const L = layoutOf(S.view_mode); S.section_order = L.order.slice(); S.visible = { ...DEFAULT_VISIBLE, ...L.visible };
    }
    // 처음 값 (스트림릿 기본값과 같게)
    setVal('contact_name', S.contact_name); setVal('contact_phone', S.contact_phone);
    setCheck(K('is_corporate_checkbox'), false);
    setVal('installment_prepaid_input', '0'); setVal('installment_rate_input', '5.80'); setVal('insurance_annual_input', won(S.insurance_annual));
    setVal('installment_resale_pct_input', '50');
    setVal('quick_months', ''); setVal('quick_mileage', '');
    setFinanceRadio('rent'); prepLabels();
    bindInputs(); buildViewBar(); renderSorter(); compareWarning(); tidySidebar();
    changed();
  }

  boot();
})();
