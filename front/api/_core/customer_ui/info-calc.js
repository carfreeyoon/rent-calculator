/* (i)는 툴팁으로 짧게, 숫자 바꾸기는 '직접 입력하기' 시트 한 곳에서(차즘식). 공식은 app.py 계산과 같다(정수 내림 포함). */
(() => {
  const C = window.CALC; if (!C) return;
  const base = {prepaid: C.prepaid, rate: C.rate, ins: C.ins, resale: C.resale};
  let p = {...base};
  const won = n => Math.trunc(n).toLocaleString('ko-KR') + '원';
  const man = n => (n % 10000 === 0 ? (n / 10000).toLocaleString('ko-KR') + '만 원' : Math.round(n).toLocaleString('ko-KR') + '원');
  const years = C.months % 12 === 0 ? (C.months / 12) + '년' : C.months + '개월';
  function calc(q) {
    const loan = C.price - q.prepaid, r = q.rate / 100 / 12, n = C.months;
    const monthly = Math.trunc(loan / n);
    const eq = r > 0 ? loan * (r * Math.pow(1 + r, n)) / (Math.pow(1 + r, n) - 1) : loan / n;
    const interest = Math.trunc(eq * n - loan);
    const totalIns = Math.trunc(q.ins / 12 * n);
    const sell = Math.trunc(C.price * (q.resale / 100) * (q.corp ?? C.corp));
    const instTake = q.prepaid + monthly * n + interest + C.regTax + C.totalTax + totalIns;
    const finRet = C.rentMonthly * n + C.rentDeposit + (C.lease ? totalIns + (C.taxIncluded ? 0 : C.totalTax) : 0);
    return {monthly, interest, totalIns, sell, plainSell: Math.trunc(C.price * (q.resale / 100)), instTake, instRet: instTake - sell, finRet, finTake: finRet + C.takeoverPrice + C.takeoverTax};
  }
  const TIP = {
    '할부이자': () => `연 ${p.rate}%로 ${C.months}개월 낸 이자예요.`,
    '보험료': () => (p.ins === C.insDefault ? `차량가 ${C.insPct}%, 연 ${man(p.ins)} × ${years}이에요.` : `연 ${man(p.ins)} × ${years}이에요.`) + (C.lease ? '' : ' 렌트는 포함돼 있어요.'),
    '만기 차량 매각': () => `${years} 뒤 차량가의 ${p.resale}%로 잡았어요.`,
  };
  const firstText = el => (el && el.childNodes[0] ? el.childNodes[0].textContent.trim() : '');

  /* ---------- (i) 툴팁 ---------- */
  const tip = document.createElement('div'); tip.className = 'tip-bubble'; tip.hidden = true; document.body.appendChild(tip);
  let tipFor = null;
  function hideTip() { tip.hidden = true; tipFor = null; }
  function showTip(btn) {
    if (tipFor === btn) { hideTip(); return; }
    tip.textContent = btn.dataset.text || TIP[btn.dataset.key](); tip.hidden = false; tipFor = btn;
    const vw = document.documentElement.clientWidth, w = Math.min(230, vw - 24);
    const r = btn.getBoundingClientRect();
    const left = Math.max(12, Math.min(r.left + r.width / 2 - 24, vw - w - 12));
    tip.style.width = w + 'px';
    tip.style.left = (left + window.scrollX) + 'px';
    tip.style.top = (r.bottom + 8 + window.scrollY) + 'px';
    tip.style.setProperty('--arrow', Math.round(r.left + r.width / 2 - left) + 'px');
  }
  function addTip(labelEl, key) {
    const first = labelEl.childNodes[0];
    const wrap = document.createElement('span'); wrap.className = 'tip-wrap'; wrap.dataset.label = key;
    wrap.append(first.textContent.trim());
    const b = document.createElement('button');
    b.type = 'button'; b.className = 'tip-i'; b.dataset.key = key; b.setAttribute('aria-label', key + ' 설명'); b.textContent = 'i';
    wrap.appendChild(b); labelEl.replaceChild(wrap, first);
  }
  document.querySelectorAll('#return, #takeover').forEach(sec => {
    sec.querySelectorAll('.compare-rows > .row:not(.headings) > span:first-child').forEach(s => { const k = firstText(s); if (TIP[k]) addTip(s, k); });
    sec.querySelectorAll('.bundle-labels span').forEach(s => { const k = firstText(s); if (TIP[k]) addTip(s, k); });
    const rows = sec.querySelector('.compare-rows');
    if (rows) rows.insertAdjacentHTML('afterend', '<div class="try-row"><button type="button" class="try-open">금리·보험료 직접 입력하기</button></div>');
    const head = sec.querySelector('.head');
    if (head) head.insertAdjacentHTML('afterend', '<div class="custom-flag" hidden><span>직접 입력한 숫자로 계산 중이에요</span><button type="button" class="try-reset">원래대로</button></div>');
  });

  /* ---------- 직접 입력하기 시트 ---------- */
  // 고객 링크에서는 iframe이 페이지 높이만큼 늘어나 있어서 바깥 문서에 띄워야 화면 아래에 붙는다.
  let back = null, sheet = null;
  const toMan = v => (Math.round(v / 1000) / 10).toLocaleString('ko-KR');
  const toField = (f, v) => (f === 'ins' || f === 'prepaid') ? String(Math.round(v / 1000) / 10) : String(v);
  function build() {
    // 고객 링크에서는 iframe이 페이지 높이만큼 늘어나 있어서 바깥 문서에 띄워야 화면 아래에 붙는다.
    let host = document;
    try { if (window.frameElement && document.documentElement.scrollHeight <= window.innerHeight + 40) host = window.parent.document; } catch (_) {}
    if (back && back.ownerDocument === host) return;
    if (back) back.remove();
    if (host !== document && !host.getElementById('caprio-sheet-style')) {
      const s = host.createElement('style'); s.id = 'caprio-sheet-style'; s.textContent = document.getElementById('sheet-style').textContent; host.head.appendChild(s);
    }
    host.querySelectorAll('.cf-sheet-back').forEach(n => n.remove());
    back = host.createElement('div'); back.className = 'cf-sheet-back'; back.hidden = true;
    // 문구·값은 새 사이트(carfreeoh.gabia.io) '내 조건으로 직접 계산해요' 시트와 같게
    const CHIPS = {
      rate: [[4.5, '4.5%', '낮게'], [5.8, '5.8%', '보통'], [7, '7%', '넉넉히']],
      ins: [[600000, '60만', '낮게'], [800000, '80만', '보통'], [1000000, '100만', '넉넉히']],
      prepaid: [[0, '없음', ''], [5000000, '500만', ''], [10000000, '1,000만', '']],
      resale: [[60, '60%', '잘 받으면'], [50, '50%', '보통'], [40, '40%', '덜 받으면']],
    };
    // 설명은 i를 누를 때만 말풍선으로, 선택은 한 줄 칸 안에서 흰 판이 미끄러진다
    const field = (f, title, sub, unit) => `<div class="cf-g" data-f="${f}">
      <div class="cf-t"><b>${title}</b><button type="button" class="cf-i" aria-label="${title} 설명" aria-expanded="false">i</button><label class="cf-in"><input data-f="${f}" inputmode="decimal" aria-label="${title}"><span>${unit}</span></label></div>
      <div class="cf-tip" role="tooltip" hidden>${sub}</div>
      <div class="cf-chips">${CHIPS[f].map(([v, t, k]) => `<button type="button" data-v="${v}">${k ? `<small>${k}</small>` : ''}<b>${t}</b></button>`).join('')}</div></div>`;
    back.innerHTML = `<div class="cf-sheet" role="dialog" aria-modal="true" aria-label="내 조건으로 직접 계산해요">
    <div class="cf-grab"></div><button type="button" class="cf-x" aria-label="닫기">✕</button>
    <div class="cf-title">내 조건으로 직접 계산해요</div>
    <p class="cf-sub">아는 것만 바꿔 주세요. 나머지는 평균값이에요.</p>
    <div class="cf-fields">
    ${field('rate', '할부 금리', '은행·캐피탈에서 안내받은 이자율', '%')}
    ${field('ins', '1년 보험료', '차값으로 계산한 값이에요. 모르면 그대로 두세요', '만 원')}
    ${field('prepaid', '처음에 낼 돈', '할부 선납금이에요. 없으면 0', '만 원')}
    ${field('resale', `${years} 뒤 팔 때 받는 돈`, '처음 차값의 몇 %를 받을지예요', '%')}
    </div>
    <button type="button" class="cf-apply">이 조건으로 다시 계산</button>
  </div>`;
    host.body.appendChild(back);
    sheet = back.querySelector('.cf-sheet');
    back.addEventListener('click', e => { if (e.target === back || e.target.closest('.cf-x')) closeSheet(); });
    sheet.querySelector('.cf-apply').addEventListener('click', apply);
    const tips = keep => sheet.querySelectorAll('.cf-g').forEach(g => { if (g === keep) return; g.querySelector('.cf-tip').hidden = true; g.querySelector('.cf-i').setAttribute('aria-expanded', 'false'); });
    sheet.addEventListener('click', e => {
      const i = e.target.closest('.cf-i'), ig = i && i.closest('.cf-g'); tips(ig);
      if (i) { const t = ig.querySelector('.cf-tip'); t.hidden = !t.hidden; i.setAttribute('aria-expanded', String(!t.hidden)); t.style.setProperty('--a', (i.offsetLeft + i.offsetWidth / 2 - 5) + 'px'); return; }
      const c = e.target.closest('.cf-chips button'); if (!c) return; e.preventDefault();
      const g = c.closest('.cf-g'), f = g.dataset.f, inp = g.querySelector('input');
      inp.value = toField(f, Number(c.dataset.v)); mark(g);
    });
    sheet.addEventListener('input', e => { const g = e.target.closest('.cf-g'); if (g) mark(g); });
  }
  function fromField(f, raw) {
    const v = Number(String(raw).replace(/[^0-9.]/g, ''));
    return (f === 'ins' || f === 'prepaid') ? Math.round(v * 10000) : v;
  }
  function mark(g) {
    const f = g.dataset.f, cur = fromField(f, g.querySelector('input').value);
    const bs = [...g.querySelectorAll('.cf-chips button')], at = bs.findIndex(b => Number(b.dataset.v) === cur), box = g.querySelector('.cf-chips'), inp = g.querySelector('input');
    bs.forEach((b, i) => { b.classList.toggle('on', i === at); b.setAttribute('aria-pressed', String(i === at)); });
    box.classList.toggle('has', at >= 0); if (at >= 0) box.style.setProperty('--i', at);
    inp.style.setProperty('--w', Math.max(2, inp.value.length) + 'ch');
  }
  function openSheet() {
    hideTip(); build();
    sheet.querySelectorAll('input').forEach(inp => inp.value = toField(inp.dataset.f, p[inp.dataset.f]));
    sheet.querySelectorAll('.cf-g').forEach(mark); sheet.querySelectorAll('.cf-tip').forEach(t => { t.hidden = true; });
    back.hidden = false; requestAnimationFrame(() => requestAnimationFrame(() => back.classList.add('on')));
  }
  function closeSheet() { back.classList.remove('on'); setTimeout(() => { back.hidden = true; }, 260); }
  function apply() {
    const q = {...p};
    sheet.querySelectorAll('input').forEach(inp => {
      const raw = inp.value.replace(/[^0-9.]/g, ''); if (raw === '' || isNaN(Number(raw))) return;
      let v = Number(raw); const f = inp.dataset.f; if (inp.value === toField(f, p[f])) return;
      if (f === 'rate') v = Math.min(Math.max(Math.round(v * 100) / 100, 0), 30);
      if (f === 'resale') v = Math.min(Math.max(Math.round(v), 0), 100);
      if (f === 'ins') v = Math.max(Math.round(v * 10000), 0);
      if (f === 'prepaid') v = Math.min(Math.max(Math.round(v * 10000), 0), C.price);
      q[f] = v;
    });
    p = q; render(); closeSheet();
  }

  /* ---------- 다시 그리기 ---------- */
  function rowOf(sec, label) {
    return [...sec.querySelectorAll('.compare-rows > .row')].find(r => {
      const s = r.querySelector('span'); if (!s) return false;
      const w = s.querySelector('.tip-wrap'); return (w ? w.dataset.label : firstText(s)) === label;
    });
  }
  function put(b, val) { if (b && b.textContent !== val) { b.textContent = val; b.classList.remove('flash'); void b.offsetWidth; b.classList.add('flash'); } }
  // 사이트 화면(site-view.js)이 같은 계산을 쓰도록 연다. 사업자 체크는 corp만 바꾼다
  window.CF_CALC = {
    get: () => ({ v: calc(p), p: { ...p }, C }),
    setCorp: (on) => { p = { ...p, corp: on ? 0.9 : 1 }; render(); },
  };
  function render() {
    const v = calc(p), changed = Object.keys(base).some(k => p[k] !== base[k]);
    document.querySelectorAll('.custom-flag').forEach(f => f.hidden = !changed);
    [['return', v.instRet, v.finRet], ['takeover', v.instTake, v.finTake]].forEach(([sid, inst, fin]) => {
      const sec = document.getElementById(sid); if (!sec) return;
      const r1 = rowOf(sec, '선납금'); if (r1) put(r1.querySelector('b'), won(p.prepaid));
      const r2 = rowOf(sec, '월 납입금'); if (r2) put(r2.querySelector('b'), won(v.monthly));
      const r3 = rowOf(sec, '할부이자'); if (r3) put(r3.querySelector('b'), won(v.interest));
      const r4 = rowOf(sec, '만기 차량 매각'); if (r4) put(r4.querySelector('b'), '−' + won(v.sell));
      const r5 = rowOf(sec, '월 평균 환산'); if (r5) { const bs = r5.querySelectorAll('b'); put(bs[0], won(inst / C.months)); put(bs[1], won(fin / C.months)); }
      const tot = sec.querySelector('.row.total'); if (tot) { const bs = tot.querySelectorAll('b'); put(bs[0], won(inst)); put(bs[1], won(fin)); }
      sec.querySelectorAll('.cost-bundle .bundle-values').forEach(col => { const bs = col.querySelectorAll('b'); if (bs.length === 3) put(bs[2], won(v.totalIns)); });
      const am = sec.querySelectorAll('.amounts b'); if (am.length === 2) { am[0].textContent = won(inst); am[1].textContent = won(fin); }
      const diff = sec.querySelector('.difference');
      if (diff) diff.innerHTML = inst === fin ? '두 방식의 총 투입 비용이 같아요.' : `${inst < fin ? '할부' : C.finName}가 <strong>${won(Math.abs(inst - fin))}</strong> 적게 들어요.`;
    });
    document.dispatchEvent(new CustomEvent('cf-recalc'));
    const facts = document.querySelectorAll('#installment .facts b');
    if (facts.length >= 5) { facts[1].textContent = won(p.prepaid); facts[2].textContent = p.rate + '%'; facts[3].textContent = won(p.ins); facts[4].textContent = p.resale + '%'; }
  }

  document.addEventListener('click', e => {
    const b = e.target.closest('.tip-i');
    if (b) { e.preventDefault(); e.stopPropagation(); showTip(b); return; }
    if (!e.target.closest('.tip-bubble')) hideTip();
    if (e.target.closest('.try-open')) openSheet();
    if (e.target.closest('.try-reset')) { p = {...base, corp: p.corp}; render(); }
  });
})();
