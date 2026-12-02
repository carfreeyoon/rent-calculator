/* 항목별 (i) 설명과 '바꿔보기' 재계산. 공식은 app.py 계산과 같다(정수 내림 포함). */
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
    const sell = Math.trunc(C.price * (q.resale / 100) * C.corp);
    const instTake = q.prepaid + monthly * n + interest + C.regTax + C.totalTax + totalIns;
    const finRet = C.rentMonthly * n + C.rentDeposit + (C.lease ? totalIns + (C.taxIncluded ? 0 : C.totalTax) : 0);
    return {monthly, interest, totalIns, sell, instTake, instRet: instTake - sell, finRet, finTake: finRet + C.takeoverPrice + C.takeoverTax};
  }
  const TEXT = {
    '선납금': q => '계약 때 한 번 내는 돈. 클수록 월 납입이 줄어요.',
    '할부이자': q => `연 ${q.rate}%로 ${C.months}개월 낸 이자예요.`,
    '보험료': q => (q.ins === C.insDefault ? `차량가 ${C.insPct}%, 연 ${man(q.ins)} × ${years}이에요.` : `연 ${man(q.ins)} × ${years}이에요.`) + (C.lease ? '' : ' 렌트는 포함돼 있어요.'),
    '자동차세': q => `${C.cc ? C.cc + ' 기준 ' : ''}연 ${man(C.taxAnnual)}이에요.` + (C.lease && !C.taxIncluded ? '' : ` ${C.finWord}는 포함돼 있어요.`),
    '만기 차량 매각': q => `${years} 뒤 차량가의 ${q.resale}%로 잡았어요.`,
  };
  const INPUT = {'선납금': ['prepaid', '원', 100000], '할부이자': ['rate', '%', 0.1], '보험료': ['ins', '원/년', 10000], '만기 차량 매각': ['resale', '%', 1]};
  const fmt = (k, v) => (k === 'rate' || k === 'resale') ? String(v) : Math.trunc(v).toLocaleString('ko-KR');
  let seq = 0;
  function attach(labelEl, key, afterEl) {
    const id = 'ri-' + (seq++);
    const btn = document.createElement('button');
    btn.className = 'info-i row-i'; btn.type = 'button'; btn.textContent = 'i';
    btn.setAttribute('aria-expanded', 'false'); btn.setAttribute('aria-controls', id); btn.setAttribute('aria-label', key + ' 설명');
    labelEl.appendChild(btn);
    const pop = document.createElement('div');
    pop.className = 'info-pop row-pop'; pop.id = id; pop.hidden = true; pop.dataset.key = key;
    pop.innerHTML = '<p></p>';
    if (INPUT[key]) {
      const [field, unit, step] = INPUT[key];
      pop.insertAdjacentHTML('beforeend', `<label class="try"><span>바꿔보기</span><input inputmode="decimal" data-field="${field}" data-step="${step}"><em>${unit}</em></label>`);
    }
    afterEl.after(pop);
  }
  document.querySelectorAll('#return, #takeover').forEach(sec => {
    sec.querySelectorAll('.compare-rows > .row:not(.headings)').forEach(row => {
      const label = row.querySelector('span'); const key = label && label.childNodes[0] && label.childNodes[0].textContent.trim();
      if (TEXT[key]) attach(label, key, row);
    });
    const bundle = sec.querySelector('.cost-bundle');
    if (bundle) bundle.querySelectorAll('.bundle-labels span').forEach(s => { const key = s.textContent.trim(); if (TEXT[key]) attach(s, key, bundle); });
    const head = sec.querySelector('.head');
    if (head) head.insertAdjacentHTML('afterend', '<div class="custom-flag" hidden><span>직접 바꾼 숫자로 계산 중이에요</span><button type="button">원래대로</button></div>');
  });
  function render() {
    const v = calc(p), changed = Object.keys(base).some(k => p[k] !== base[k]);
    document.querySelectorAll('.row-pop').forEach(pop => {
      pop.querySelector('p').textContent = TEXT[pop.dataset.key](p);
      const inp = pop.querySelector('input'); if (inp && document.activeElement !== inp) inp.value = fmt(inp.dataset.field, p[inp.dataset.field]);
    });
    document.querySelectorAll('.custom-flag').forEach(f => f.hidden = !changed);
    if (!changed && !render.touched) return;
    render.touched = true;
    [['return', v.instRet, v.finRet], ['takeover', v.instTake, v.finTake]].forEach(([sid, inst, fin]) => {
      const sec = document.getElementById(sid); if (!sec) return;
      const set = (label, val) => { sec.querySelectorAll('.compare-rows > .row').forEach(row => { const s = row.querySelector('span'); if (s && s.childNodes[0] && s.childNodes[0].textContent.trim() === label) { const b = row.querySelector('b'); if (b) { if (b.textContent !== val) { b.textContent = val; b.classList.remove('flash'); void b.offsetWidth; b.classList.add('flash'); } } } }); };
      set('선납금', won(p.prepaid)); set('월 납입금', won(v.monthly)); set('할부이자', won(v.interest));
      set('만기 차량 매각', '−' + won(v.sell)); set('월 평균 환산', won(inst / C.months));
      const avg = [...sec.querySelectorAll('.compare-rows > .row')].find(r => r.querySelector('span')?.childNodes[0]?.textContent.trim() === '월 평균 환산');
      if (avg) avg.querySelectorAll('b')[1].textContent = won(fin / C.months);
      const tot = sec.querySelector('.row.total'); if (tot) { const bs = tot.querySelectorAll('b'); bs[0].textContent = won(inst); bs[1].textContent = won(fin); }
      sec.querySelectorAll('.cost-bundle .bundle-values').forEach(col => { const bs = col.querySelectorAll('b'); if (bs.length === 3) bs[2].textContent = won(v.totalIns); });
      const am = sec.querySelectorAll('.amounts b'); if (am.length === 2) { am[0].textContent = won(inst); am[1].textContent = won(fin); }
      const diff = sec.querySelector('.difference');
      if (diff) diff.innerHTML = inst === fin ? '두 방식의 총 투입 비용이 같아요.' : `${inst < fin ? '할부' : C.finName}가 <strong>${won(Math.abs(inst - fin))}</strong> 적게 들어요.`;
    });
    const facts = document.querySelectorAll('#installment .facts b');
    if (facts.length >= 5) { facts[1].textContent = won(p.prepaid); facts[2].textContent = p.rate + '%'; facts[3].textContent = won(p.ins); facts[4].textContent = p.resale + '%'; }
    try { window.dispatchEvent(new Event('resize')); } catch (_) {}
  }
  document.addEventListener('input', e => {
    const inp = e.target.closest('.row-pop input'); if (!inp) return;
    const raw = inp.value.replace(/[^0-9.]/g, ''); if (raw === '') return;
    let val = Number(raw); const f = inp.dataset.field;
    if (f === 'rate') val = Math.min(Math.max(val, 0), 30);
    if (f === 'resale') val = Math.min(Math.max(Math.round(val), 0), 100);
    if (f === 'prepaid') val = Math.min(Math.max(Math.round(val), 0), C.price);
    if (f === 'ins') val = Math.max(Math.round(val), 0);
    p[f] = val; render();
  });
  document.addEventListener('focusout', e => { if (e.target.closest('.row-pop input')) render(); });
  document.addEventListener('click', e => {
    if (e.target.closest('.custom-flag button')) { p = {...base}; render(); }
  });
  render();
})();
