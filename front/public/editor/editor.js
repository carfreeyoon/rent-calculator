(() => {
  'use strict';
  const $ = (id) => document.getElementById(id);
  const API = '/api/editor?op=';
  const ORDER_DEFAULT = ['common', 'installment', 'return', 'takeover', 'rates', 'methods', 'guide', 'outro'];
  const VIS_KEY = { intro: 'intro', common: 'common', installment: 'installment_condition', return: 'summary_return',
    takeover: 'summary_takeover', rates: 'rate_table', methods: 'compare', guide: 'guide' };
  const LABEL = { intro: '인사말', common: '차량 공통 조건', installment: '할부 조건', return: '만기 반납 비교',
    takeover: '만기 인수 비교', rates: '계산 기준', methods: '이용 방식 비교', guide: '이용 방식 가이드', outro: '담당자 안내' };
  const MONEY = ['rent_monthly_pay', 'rent_deposit', 'car_price', 'installment_prepaid', 'insurance_annual'];
  const NUM = ['installment_rate', 'rent_resale_pct', 'installment_resale_pct'];

  const state = {
    quote: null, customer_name: '', contact_name: '', contact_phone: '', catalog_url: '',
    finance_mode: 'rent', lease_tax_included: false, is_corporate: false,
    installment_prepaid: 0, installment_rate: 5.8, insurance_annual: 1000000, installment_resale_pct: 50,
    insuranceTouched: false, section_order: ORDER_DEFAULT.slice(), visible: {}, view_mode: 'detail',
  };

  const toast = (msg) => { const t = $('toast'); t.textContent = msg; t.classList.add('on'); clearTimeout(toast.t); toast.t = setTimeout(() => t.classList.remove('on'), 2200); };
  const won = (n) => (Number(n) || 0).toLocaleString('ko-KR');
  const toInt = (v) => parseInt(String(v || '').replace(/[^0-9-]/g, ''), 10) || 0;
  const toNum = (v) => { const n = parseFloat(String(v || '').replace(/[^0-9.]/g, '')); return Number.isFinite(n) ? n : 0; };
  const debounce = (fn, ms) => { let t; return (...a) => { clearTimeout(t); t = setTimeout(() => fn(...a), ms); }; };

  async function call(op, body, method = 'POST') {
    const res = await fetch(API + op, { method, credentials: 'same-origin', headers: { 'Content-Type': 'application/json' },
      body: method === 'POST' ? JSON.stringify(body || {}) : undefined });
    let data = {};
    try { data = await res.json(); } catch (_) {}
    if (!res.ok) { const e = new Error(data.error || '잠시 후 다시 시도해 주세요.'); e.status = res.status; throw e; }
    return data;
  }

  /* ---------- 로그인 ---------- */
  async function boot() {
    const params = new URLSearchParams(location.search);
    const ticket = params.get('ticket');
    try {
      let data;
      if (ticket) {
        history.replaceState(null, '', location.pathname);
        data = await call('login', { ticket });
      } else {
        data = await call('me', null, 'GET');
      }
      start(data);
    } catch (e) {
      $('gate').hidden = false;
      if (ticket && e.message) $('gateMsg').textContent = e.message;
      $('who').querySelector('span').textContent = '로그인 필요';
    }
  }

  function start({ staff, settings }) {
    $('app').hidden = false;
    $('who').classList.add('on');
    $('who').querySelector('span').textContent = `${[staff.name, staff.position].filter(Boolean).join(' ')} · CRM 로그인`;
    settings = settings || {};
    state.contact_name = settings.contact_name || [staff.name, staff.position].filter(Boolean).join(' ');
    state.contact_phone = settings.contact_phone || formatPhone(staff.phone);
    if (Array.isArray(settings.section_order)) state.section_order = normalizeOrder(settings.section_order);
    if (settings.visible_sections && typeof settings.visible_sections === 'object') state.visible = { ...settings.visible_sections };
    if (settings.view_mode === 'quick') state.view_mode = 'quick';
    $('contact_name').value = state.contact_name;
    $('contact_phone').value = state.contact_phone;
    syncViewbar();
    bind();
  }

  function formatPhone(v) {
    const d = String(v || '').replace(/[^0-9]/g, '');
    if (d.length === 11) return `${d.slice(0, 3)}-${d.slice(3, 7)}-${d.slice(7)}`;
    if (d.length === 10) return `${d.slice(0, 3)}-${d.slice(3, 6)}-${d.slice(6)}`;
    return String(v || '');
  }
  function normalizeOrder(order) {
    const out = order.filter((k, i) => ORDER_DEFAULT.includes(k) && order.indexOf(k) === i);
    return out.concat(ORDER_DEFAULT.filter((k) => !out.includes(k)));
  }
  const isOn = (sectionId) => state.visible[VIS_KEY[sectionId]] !== false;

  /* ---------- 입력 ---------- */
  function bind() {
    for (const id of ['customer_name', 'contact_name', 'contact_phone', 'catalog_url']) {
      $(id).addEventListener('input', () => { state[id] = $(id).value; refresh(); if (id.startsWith('contact')) saveSettings(); });
    }
    $('contact_phone').addEventListener('blur', () => { $('contact_phone').value = state.contact_phone = formatPhone($('contact_phone').value); refresh(); saveSettings(); });
    $('raw').addEventListener('input', debounce(parseRaw, 250));
    for (const id of MONEY) {
      const el = $(id);
      el.addEventListener('input', () => { setField(id, toInt(el.value)); if (id === 'insurance_annual') state.insuranceTouched = true; });
      el.addEventListener('blur', () => { el.value = won(toInt(el.value)); });
    }
    for (const id of NUM) $(id).addEventListener('input', () => setField(id, toNum($(id).value)));
    for (const id of ['months', 'mileage']) $(id).addEventListener('change', () => setField(id, id === 'months' ? toInt($(id).value) : $(id).value));
    $('is_corporate').addEventListener('change', () => { state.is_corporate = $('is_corporate').checked; refresh(); });
    $('lease_tax_included').addEventListener('change', () => { state.lease_tax_included = $('lease_tax_included').checked; refresh(); });
    segment('finSeg', (v) => { state.finance_mode = v; document.querySelector('.lease-only').hidden = v !== 'lease'; refresh(); });
    segment('modeSeg', (v) => { state.view_mode = v; refresh(); saveSettings(); });
    $('showReturn').addEventListener('change', () => toggleSection('return', $('showReturn').checked));
    $('showTakeover').addEventListener('change', () => toggleSection('takeover', $('showTakeover').checked));
    $('saveBtn').addEventListener('click', save);
    $('copyBtn').addEventListener('click', copyMessage);
    $('loadBtn').addEventListener('click', loadLink);
    fillConditions();
  }

  function segment(id, onChange) {
    const box = $(id);
    box.addEventListener('click', (e) => {
      const b = e.target.closest('button'); if (!b) return;
      box.querySelectorAll('button').forEach((x) => x.classList.toggle('on', x === b));
      onChange(b.dataset.v);
    });
  }
  function setSegment(id, v) { $(id).querySelectorAll('button').forEach((x) => x.classList.toggle('on', x.dataset.v === v)); }

  function setField(id, value) {
    if (['installment_prepaid', 'installment_rate', 'insurance_annual', 'installment_resale_pct'].includes(id)) state[id] = value;
    else if (state.quote) state.quote[id] = value;
    if (id === 'car_price' && state.quote) { state.quote.installment_car_price = value; state.quote.finance_car_price = value; }
    refresh();
  }

  function fillConditions() {
    const q = state.quote || {};
    $('rent_monthly_pay').value = q.rent_monthly_pay ? won(q.rent_monthly_pay) : '';
    $('rent_deposit').value = won(q.rent_deposit || 0);
    $('car_price').value = q.car_price ? won(q.car_price) : '';
    $('rent_resale_pct').value = q.rent_resale_pct ?? '';
    if (q.months) $('months').value = String(q.months);
    if (q.mileage) {
      const m = $('mileage'); const val = String(q.mileage);
      if (![...m.options].some((o) => o.value === val)) m.add(new Option(val, val));
      m.value = val;
    }
    $('installment_rate').value = state.installment_rate;
    $('installment_prepaid').value = won(state.installment_prepaid);
    $('insurance_annual').value = won(state.insurance_annual);
    $('installment_resale_pct').value = state.installment_resale_pct;
    $('is_corporate').checked = !!state.is_corporate;
    $('lease_tax_included').checked = !!state.lease_tax_included;
    setSegment('finSeg', state.finance_mode);
    document.querySelector('.lease-only').hidden = state.finance_mode !== 'lease';
  }

  async function parseRaw() {
    const raw = $('raw').value.trim();
    $('parseErr').hidden = true;
    if (!raw) return;
    try {
      const data = await call('parse', { raw });
      state.quote = data.fields;
      if (!state.insuranceTouched && data.insurance_default) state.insurance_annual = data.insurance_default;
      fillConditions();
      showParsed();
      refresh();
    } catch (e) {
      $('parseErr').textContent = e.message; $('parseErr').hidden = false;
    }
  }

  function showParsed() {
    const q = state.quote; const box = $('parsed');
    if (!q) { box.hidden = true; return; }
    box.innerHTML = '';
    const b = document.createElement('b'); b.textContent = q.car_name || '차량명 없음';
    const s = document.createElement('span');
    s.textContent = `${won(q.car_price)}원 · ${q.months}개월 · ${q.mileage} · 월 ${won(q.rent_monthly_pay)}원`;
    box.append(b, s); box.hidden = false;
  }

  /* ---------- 미리보기 ---------- */
  function payload(forPreview) {
    const visible = { ...state.visible };
    if (forPreview) Object.keys(VIS_KEY).forEach((k) => { visible[VIS_KEY[k]] = true; });
    return {
      ...(state.quote || {}),
      customer_name: state.customer_name, contact_name: state.contact_name, contact_phone: state.contact_phone,
      catalog_url: state.catalog_url, finance_mode: state.finance_mode, lease_tax_included: state.lease_tax_included,
      is_corporate: state.is_corporate, installment_prepaid: state.installment_prepaid, installment_rate: state.installment_rate,
      insurance_annual: state.insurance_annual, installment_resale_pct: state.installment_resale_pct,
      section_order: state.section_order, visible_sections: visible, view_mode: state.view_mode,
    };
  }

  let previewSeq = 0;
  const renderPreview = debounce(async () => {
    if (!state.quote) return;
    const seq = ++previewSeq;
    try {
      const data = await call('preview', { payload: payload(true) });
      if (seq !== previewSeq) return;
      const frame = $('pv');
      const keep = frame.contentWindow ? frame.contentWindow.scrollY : 0;
      frame.onload = () => { decorate(frame); frame.contentWindow.scrollTo(0, keep); };
      frame.srcdoc = data.html;
      $('empty').hidden = true;
    } catch (e) { if (e.status === 401) location.reload(); }
  }, 300);

  function refresh() {
    $('saveBtn').disabled = !state.quote;
    $('sent').hidden = true;
    renderPreview();
  }

  /* ---------- 미리보기 위 편집: 손잡이·스위치 ---------- */
  const EDIT_CSS = `
  .motion-ready .section,.motion-ready .reveal-result{opacity:1!important;transform:none!important}
  .motion-ready .head h2 .ln>span{transform:none!important}
  section.section{position:relative}
  .cf-tools{position:absolute;top:12px;right:10px;display:flex;align-items:center;gap:6px;z-index:6}
  .intro .cf-tools{top:12px;right:12px}
  .cf-handle{width:30px;height:30px;border-radius:9px;border:1px solid #d7deeb;background:#fff;color:#6b7a99;display:grid;place-items:center;cursor:grab;touch-action:none;font-size:15px;line-height:1;user-select:none}
  .cf-handle:hover{background:#eef3ff;color:#2453d6;border-color:#b9c8ee}
  .cf-sw{width:38px;height:22px;border-radius:99px;background:#2453d6;position:relative;cursor:pointer;border:0;padding:0;flex:none;transition:background .15s}
  .cf-sw:after{content:"";position:absolute;top:3px;left:19px;width:16px;height:16px;border-radius:50%;background:#fff;transition:left .15s}
  .cf-off .cf-sw{background:#c2cad9}.cf-off .cf-sw:after{left:3px}
  .cf-off{opacity:.62;background:repeating-linear-gradient(-45deg,#fff,#fff 8px,#f3f5f9 8px,#f3f5f9 16px)!important}
  .cf-off>*:not(.head):not(.cf-tools):not(.cf-off-badge){display:none!important}
  .cf-off .head{margin-bottom:0}
  .intro.cf-off{padding:16px 20px!important;background:#e9edf5!important;opacity:1;color:#5b6b8c;border-radius:0 0 18px 18px}
  .intro.cf-off>*:not(.cf-tools):not(.cf-off-badge){display:none!important}
  .intro.cf-off .cf-off-badge{margin:0;font-size:12.5px}
  .cf-off-badge{display:none;font-size:11px;font-weight:800;color:#7a879f;margin-top:6px}
  .cf-off .cf-off-badge{display:block}
  .cf-collapse main>section.section{padding-top:14px!important;padding-bottom:14px!important;margin:8px 0!important}
  .cf-collapse main>section.section>*:not(.head):not(.cf-tools){display:none!important}
  .cf-collapse main>section.section .head{margin-bottom:0!important}
  .cf-collapse main>section.intro{display:none!important}
  .cf-drag{box-shadow:0 14px 30px #1543a740!important;outline:2px solid #2453d6;transform:scale(1.02);z-index:20;background:#fff!important;opacity:1!important}
  .cf-collapse .cf-drag .cf-handle{cursor:grabbing}
  `;

  function decorate(frame) {
    const doc = frame.contentDocument; if (!doc) return;
    const opening = doc.getElementById('comparisonOpening'); if (opening) opening.remove();
    const style = doc.createElement('style'); style.textContent = EDIT_CSS; doc.head.appendChild(style);
    const main = doc.querySelector('main');
    if (!main) return;
    for (const sec of main.querySelectorAll(':scope > section.section')) {
      const id = sec.id; if (!id || !(id in LABEL)) continue;
      const tools = doc.createElement('div'); tools.className = 'cf-tools';
      if (id !== 'intro') {
        const h = doc.createElement('span'); h.className = 'cf-handle'; h.textContent = '⠿'; h.title = '잡고 끌어서 순서 바꾸기';
        h.addEventListener('pointerdown', (e) => startDrag(e, sec, frame));
        tools.appendChild(h);
      }
      if (VIS_KEY[id]) {
        const sw = doc.createElement('button'); sw.className = 'cf-sw'; sw.title = '고객에게 보이기/숨기기';
        sw.addEventListener('click', () => toggleSection(id, !isOn(id)));
        tools.appendChild(sw);
        const badge = doc.createElement('div'); badge.className = 'cf-off-badge';
        badge.textContent = id === 'intro' ? '인사말 · 고객에게 안 보여요' : '고객에게 안 보여요';
        (id === 'intro' ? sec : (sec.querySelector('.head > div') || sec.querySelector('.head') || sec)).appendChild(badge);
      }
      sec.appendChild(tools);
    }
    applyLayout(frame);
  }

  function applyLayout(frame) {
    const doc = frame.contentDocument; const main = doc && doc.querySelector('main'); if (!main) return;
    for (const id of Object.keys(VIS_KEY)) { const s = doc.getElementById(id); if (s) s.classList.toggle('cf-off', !isOn(id)); }
    let n = 0;
    for (const sec of main.querySelectorAll(':scope > section.section')) {
      const step = sec.querySelector('.head .step');
      if (step && !sec.classList.contains('cf-off')) step.textContent = String(++n).padStart(2, '0');
    }
  }

  function toggleSection(id, on) {
    state.visible[VIS_KEY[id]] = on;
    if (id === 'return' && !on && state.visible.summary_takeover === false) { state.visible.summary_takeover = true; toast('반납·인수 비교 중 하나는 켜 둬야 해요'); }
    if (id === 'takeover' && !on && state.visible.summary_return === false) { state.visible.summary_return = true; toast('반납·인수 비교 중 하나는 켜 둬야 해요'); }
    syncViewbar();
    applyLayout($('pv'));
    $('sent').hidden = true;
    saveSettings();
  }

  function syncViewbar() {
    $('showReturn').checked = state.visible.summary_return !== false;
    $('showTakeover').checked = state.visible.summary_takeover !== false;
    setSegment('modeSeg', state.view_mode);
  }

  /* 잡으면 모든 섹션이 제목 줄로 줄어들고, 놓으면 다시 펼쳐진다 (미리보기 화면 안에서 스크롤) */
  function startDrag(e, sec, frame) {
    e.preventDefault();
    const doc = frame.contentDocument; const win = frame.contentWindow; const main = doc.querySelector('main');
    const before = sec.getBoundingClientRect().top;
    doc.body.classList.add('cf-collapse'); sec.classList.add('cf-drag');
    win.scrollBy(0, sec.getBoundingClientRect().top - before);
    let lastY = e.clientY; let raf = 0;
    const reorder = (y) => {
      const others = [...main.querySelectorAll(':scope > section.section')].filter((s) => s !== sec && s.id && s.id !== 'intro' && s.id in LABEL);
      const target = others.find((s) => { const r = s.getBoundingClientRect(); return y < r.top + r.height / 2; });
      if (target) { if (sec.nextElementSibling !== target) main.insertBefore(sec, target); }
      else { const last = others[others.length - 1]; if (last && last.nextElementSibling !== sec) last.after(sec); }
    };
    const autoscroll = () => {
      const edge = 70; const h = win.innerHeight;
      let dy = 0;
      if (lastY < edge) dy = -Math.ceil((edge - lastY) / 5);
      else if (lastY > h - edge) dy = Math.ceil((lastY - h + edge) / 5);
      if (dy) { win.scrollBy(0, dy); reorder(lastY); }
      raf = requestAnimationFrame(autoscroll);
    };
    raf = requestAnimationFrame(autoscroll);
    // 섹션을 옮기면 포인터 캡처가 풀리므로, 미리보기 문서와 바깥 화면 양쪽에서 움직임을 받는다
    const move = (ev) => { lastY = ev.clientY; reorder(ev.clientY); };
    const outerMove = (ev) => { const r = frame.getBoundingClientRect(); move({ clientY: ev.clientY - r.top }); };
    const up = () => {
      cancelAnimationFrame(raf);
      doc.removeEventListener('pointermove', move); doc.removeEventListener('pointerup', up); doc.removeEventListener('pointercancel', up);
      window.removeEventListener('pointermove', outerMove); window.removeEventListener('pointerup', up);
      const top = sec.getBoundingClientRect().top;
      doc.body.classList.remove('cf-collapse'); sec.classList.remove('cf-drag');
      win.scrollBy(0, sec.getBoundingClientRect().top - top);
      state.section_order = normalizeOrder([...main.querySelectorAll(':scope > section.section')].map((s) => s.id).filter((id) => ORDER_DEFAULT.includes(id)));
      applyLayout(frame);
      $('sent').hidden = true;
      saveSettings();
    };
    doc.addEventListener('pointermove', move); doc.addEventListener('pointerup', up); doc.addEventListener('pointercancel', up);
    window.addEventListener('pointermove', outerMove); window.addEventListener('pointerup', up);
  }

  /* ---------- 저장·설정 ---------- */
  const saveSettings = debounce(() => {
    call('settings', { section_order: state.section_order, visible_sections: state.visible, contact_name: state.contact_name,
      contact_phone: state.contact_phone, view_mode: state.view_mode }).catch(() => {});
  }, 800);

  let lastMessage = '';
  async function save() {
    const btn = $('saveBtn'); btn.disabled = true; btn.textContent = '저장 중…';
    try {
      const data = await call('save', { payload: payload(false), settings: { section_order: state.section_order, visible_sections: state.visible,
        contact_name: state.contact_name, contact_phone: state.contact_phone, view_mode: state.view_mode } });
      $('sentUrl').href = data.url; $('sentUrl').textContent = data.url; $('sent').hidden = false;
      lastMessage = data.message;
      await copyMessage();
    } catch (e) { toast(e.message); }
    finally { btn.disabled = !state.quote; btn.textContent = '저장하고 링크 만들기'; }
  }
  async function copyMessage() {
    if (!lastMessage) return;
    try { await navigator.clipboard.writeText(lastMessage); toast('카톡 문구를 복사했어요. 카톡에 붙여넣으세요'); }
    catch (_) { toast('복사가 막혔어요. 링크를 길게 눌러 복사해 주세요'); }
  }

  async function loadLink() {
    const v = $('loadCode').value.trim(); if (!v) return;
    try {
      const { payload: p } = await call('load', { q: v });
      const quoteKeys = ['car_name', 'car_option', 'car_price', 'installment_car_price', 'finance_car_price', 'months', 'mileage',
        'rent_monthly_pay', 'rent_deposit', 'cc_text', 'cc_raw_text', 'fuel_text', 'passenger_count', 'car_shape', 'rent_resale_pct'];
      state.quote = Object.fromEntries(quoteKeys.map((k) => [k, p[k]]));
      for (const k of ['customer_name', 'catalog_url', 'finance_mode', 'lease_tax_included', 'is_corporate', 'installment_prepaid', 'installment_rate', 'insurance_annual', 'installment_resale_pct']) if (k in p) state[k] = p[k];
      state.insuranceTouched = true;
      $('customer_name').value = state.customer_name || ''; $('catalog_url').value = state.catalog_url || '';
      fillConditions(); showParsed(); refresh();
      toast('불러왔어요. 고치면 새 링크로 저장돼요');
    } catch (e) { toast(e.message); }
  }

  boot();
})();
