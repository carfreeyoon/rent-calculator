/* 사이트 화면: 새 사이트(작업실 cf-v4.js) 고민 카드 숫자 카드·읽기 모션·장기렌트 두 장 카드 동작을 그대로 옮김.
   숫자는 info-calc.js 계산(window.CF_CALC)을 읽어 온다 — 조건 시트로 바꾸면 여기도 같이 바뀐다. */
(() => {
  const calm = matchMedia('(prefers-reduced-motion: reduce)').matches || document.documentElement.classList.contains('no-motion');
  const M = (n) => Math.round(n / 10000).toLocaleString('ko-KR') + '만';
  const won = (n) => n.toLocaleString('ko-KR');
  // 숫자 굴리기는 고객이 누를 때 생기는 움직임이라 미리보기(no-motion)에서도 보이게. 움직임 줄이기 설정만 끈다
  const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const count = (el, to, ms = 800) => {
    const from = +(el.dataset.v || 0), t0 = performance.now(); el.dataset.v = to;
    if (still) { el.textContent = won(to); return; }
    const f = (t) => { const k = Math.min(1, (t - t0) / ms), e = 1 - Math.pow(1 - k, 3); el.textContent = won(Math.round(from + (to - from) * e)); if (k < 1) requestAnimationFrame(f); };
    requestAnimationFrame(f);
  };

  /* ---------- 숫자 카드 (고민 카드 '금액 차이도 궁금하지 않나요?') ---------- */
  const card = document.querySelector('#sv-num .num');
  if (card) {
    const wrap = card.parentElement;
    const bz = card.querySelector('.biz'), bi = bz.querySelector('input');
    let cur = wrap.dataset.first || 'ret';
    let shown = false;
    const show = (k) => {
      if (!window.CF_CALC) return;
      const { v, p, C } = window.CF_CALC.get();
      cur = k; bz.style.visibility = k === 'own' ? 'hidden' : '';
      const corp = (p.corp ?? C.corp) < 1; bi.checked = corp; bz.classList.toggle('on', corp && k === 'ret');
      const fin = C.finWord || '렌트';
      const a = Math.round((k === 'ret' ? v.instRet : v.instTake) / 10000), b = Math.round((k === 'ret' ? v.finRet : v.finTake) / 10000);
      card.querySelector('.car').textContent = `${C.months}개월 · ${k === 'ret' ? '만기에 반납할 때' : '만기에 인수할 때'} 총비용`;
      card.querySelectorAll('.seg button').forEach((x) => x.classList.toggle('on', x.dataset.k === k));
      const win = a <= b ? 'a' : 'b';
      card.querySelector('.res .who').textContent = win === 'a' ? '할부가' : `${fin === '리스' ? '리스가' : '렌트가'}`;
      card.querySelector('.res .tail').textContent = '가벼워요';
      card.querySelector('.res em').className = win;
      count(card.querySelector('.cu'), Math.abs(a - b));
      // 다 굴러가면 금액이 한 번 톡 (사이트 계산기 landed)
      clearTimeout(card._land); card.classList.remove('landed');
      if (!still) card._land = setTimeout(() => { card.classList.add('landed'); setTimeout(() => card.classList.remove('landed'), 650); }, 780);
      const showVat = corp && k === 'ret' && v.plainSell > v.sell;
      const vn = card.querySelector('.vat'), st = card.querySelector('.bar.a s');
      vn.hidden = !showVat; st.hidden = !showVat;
      if (showVat) { vn.querySelector('.vw').textContent = M(v.plainSell - v.sell) + ' 원'; st.textContent = M(v.instRet - (v.plainSell - v.sell)); }
      const mx = Math.max(a, b) || 1;
      card.querySelectorAll('.bar').forEach((bar) => {
        const val = bar.classList.contains('a') ? a : b;
        bar.querySelector('b').style.width = (val / mx * 100) + '%';
        count(bar.querySelector('.cn'), val);
        bar.classList.toggle('win', bar.classList.contains(win));
      });
      // 사이트 숫자표와 같은 항목·같은 ⓘ (보험료·자동차세는 따로: 취등록세를 따로 뺐으니 '세금'이 겹치지 않게)
      const rows = [
        ['선납금', won(p.prepaid) + '원', won(C.rentDeposit || 0) + '원', 'down'],
        ['월 납입', M(v.monthly), M(C.rentMonthly), 'monthly'],
        ['할부이자', M(v.interest), '없음', 'rate'],
        ['보험료', M(v.totalIns), C.lease ? M(v.totalIns) : '포함', 'ins'],
        ['취등록세', M(C.regTax), C.lease ? '리스료에' : '포함'],
        ['자동차세', M(C.totalTax), C.lease && !C.taxIncluded ? M(C.totalTax) : '포함', 'tax'],
        k === 'ret' ? ['만기 때', '팔면 −' + M(v.sell), '반납', 'sell'] : ['만기 때', '계속 내 차', '인수 ' + M(C.takeoverPrice + C.takeoverTax)],
      ];
      // 월 환산 (사이트 숫자표의 '월환산'): 총비용 ÷ 개월
      const n = C.months, instTot = k === 'ret' ? v.instRet : v.instTake, finTot = k === 'ret' ? v.finRet : v.finTake;
      rows.push(['월 환산', '월 ' + (instTot / n / 10000).toFixed(1) + '만', '월 ' + (finTot / n / 10000).toFixed(1) + '만']);
      card.querySelector('.mini').innerHTML = `<dt class="hd"></dt><dd class="a hd">할부</dd><dd class="b hd">${fin}</dd>`
        + rows.map((r, i) => (i === rows.length - 1 ? '<i class="sep"></i>' : '') + `<dt${i === rows.length - 1 ? ' class="mo"' : ''}>${r[0]}${r[3] ? `<button type="button" class="sv-info" data-info="${r[3]}" aria-label="${r[0]} 계산 기준" aria-expanded="false">ⓘ</button>` : ''}</dt><dd class="a${i === rows.length - 1 ? ' mo' : ''}">${r[1]}</dd><dd class="b${i === rows.length - 1 ? ' mo' : ''}">${r[2]}</dd>`).join('');
    };
    card.querySelectorAll('.seg button').forEach((b) => { b.onclick = () => show(b.dataset.k); });
    bi.onchange = () => { window.CF_CALC && window.CF_CALC.setCorp(bi.checked); };
    document.addEventListener('cf-recalc', () => { if (shown) show(cur); });
    const go = () => { if (shown) return; if (!window.CF_CALC) { setTimeout(go, 120); return; } shown = true; show(cur); };
    if (calm) setTimeout(go, 0); else new IntersectionObserver((es, io) => es.forEach((e) => { if (e.isIntersecting) { io.disconnect(); go(); } }), { threshold: 0.2 }).observe(card);
    setTimeout(go, 1500);
    /* ⓘ: 사이트 calc-compact-v2.js 그대로 — 누르면 항목별 계산 근거가 표 위에 뜬다 */
    const yrs = (C) => { const y = C.months / 12; return (Number.isInteger(y) ? y : y.toFixed(1)) + '년'; };
    const man = (n) => (Math.round(n / 1000) / 10).toLocaleString('ko-KR') + '만 원';
    const describe = (key) => {
      const { p, C } = window.CF_CALC.get(); const product = C.lease ? '리스' : '장기렌트', n = C.months;
      return {
        down: ['선납금', C.prepaidInclTax && p.prepaid === C.prepaid
          ? `입력하신 ${won(C.prepaidInput)}원에서 취등록세 ${won(C.regTax)}원을 뺀 금액이에요. 처음 내는 돈은 ${won(C.prepaidInput)}원이에요.`
          : `기본 0원이에요. 선납금이 늘면 할부 원금과 월납금이 줄어요. 현재 ${won(p.prepaid)}원으로 비교해요.`],
        monthly: ['월 납입', `선납금을 뺀 할부 원금을 ${n}개월로 나눈 금액이에요. 이자는 아래 할부이자에 따로 넣었어요.`],
        ins: ['보험료', `기본은 차량가의 연 ${C.insPct}%예요. 현재 연 ${man(p.ins)} × ${yrs(C)}을 반영해요. ${C.lease ? '리스는 별도로 더해요.' : '장기렌트는 월 렌트료에 포함돼요.'}`],
        rate: ['할부이자', `연 ${p.rate}% 이율과 ${n}개월 원리금균등 상환을 기준으로 계산한 이자 총액이에요. 월납금 행에는 이자가 빠져 있어요.`],
        tax: ['자동차세', `차량별 연 ${man(C.totalTax / n * 12)} × ${yrs(C)}으로 계산해요.\n${C.lease ? (C.taxIncluded ? '리스는 월 납입료에 세금이 포함돼요.' : '리스는 별도로 더해요.') : '장기렌트는 월 납입료에 세금이 포함돼요.'}`],
        sell: ['차량매각', `할부차를 ${n}개월 뒤 팔 때 받는 예상액이에요. 차량가의 ${p.resale}%를 총비용에서 빼요. ${product}는 반납해요.`],
      }[key];
    };
    let tipBtn = null, tipEl = null;
    const closeTip = () => { if (tipBtn) tipBtn.setAttribute('aria-expanded', 'false'); if (tipEl) tipEl.remove(); tipBtn = tipEl = null; };
    card.addEventListener('click', (e) => {
      const b = e.target.closest('.sv-info'); if (!b) return;
      e.stopPropagation(); if (tipBtn === b) { closeTip(); return; } closeTip();
      const [title, body] = describe(b.dataset.info) || []; if (!body) return;
      tipEl = document.createElement('div'); tipEl.className = 'sv-tip'; tipEl.setAttribute('role', 'tooltip');
      tipEl.innerHTML = '<strong></strong><span></span>'; tipEl.querySelector('strong').textContent = title; tipEl.querySelector('span').textContent = body;
      card.append(tipEl);
      const cr = card.getBoundingClientRect(), br = b.getBoundingClientRect();
      const above = innerHeight - br.bottom < tipEl.offsetHeight + 12 && br.top > tipEl.offsetHeight + 12;
      tipEl.style.top = Math.round((above ? br.top - tipEl.offsetHeight - 7 : br.bottom + 7) - cr.top) + 'px';
      b.setAttribute('aria-expanded', 'true'); tipBtn = b;
    });
    document.addEventListener('click', (e) => { if (!e.target.closest('.sv-tip')) closeTip(); });
    addEventListener('resize', closeTip);
    card.querySelectorAll('.seg button').forEach((b) => b.addEventListener('click', closeTip));
    /* 처음 보일 때 한 번: 할부·렌트 막대가 시소처럼 왔다 갔다 한 뒤 자리 잡고, 금액이 굴러가며 톡 (사이트 계산기 seesaw) */
    const seesaw = () => {
      const bA = card.querySelector('.bar.a i b'), bB = card.querySelector('.bar.b i b');
      if (calm || !bA.animate) return;
      card.classList.add('rocking');
      const A = bA.style.width || '100%', B = bB.style.width || '80%', o = { duration: 1700, easing: 'ease-in-out' };
      bA.animate([{ width: '50%' }, { width: '92%' }, { width: '38%' }, { width: '80%' }, { width: A }], o);
      bB.animate([{ width: '50%' }, { width: '35%' }, { width: '90%' }, { width: '55%' }, { width: B }], o).onfinish = () => {
        card.classList.remove('rocking');
        card.querySelectorAll('.cu, .cn').forEach((el) => { el.dataset.v = 0; });
        show(cur);
      };
    };
    if (!calm) new IntersectionObserver((es, io) => es.forEach((e) => { if (!e.isIntersecting) return; io.disconnect();
      const wait = () => (shown ? setTimeout(seesaw, 150) : setTimeout(wait, 100)); wait(); }), { threshold: 0.5 }).observe(card);
    card.querySelectorAll('.seg button').forEach((b) => b.addEventListener('click', () => {
      card.querySelectorAll('.bar i b').forEach((x) => x.getAnimations && x.getAnimations().forEach((a) => a.cancel())); card.classList.remove('rocking'); }, true));
  }

  /* ---------- 읽기 모션: 내릴 때마다 나타남, 지나가면 위로 사라짐 (고민 카드 그대로) ---------- */
  const rvs = [...document.querySelectorAll('main.sv .rv')];
  if (calm) rvs.forEach((el) => el.classList.add('in'));
  else {
    const io = new IntersectionObserver((es) => es.forEach((e) => { const t = e.target;
      if (e.intersectionRatio >= 0.15) { t.classList.add('in'); t.classList.remove('up'); }
      else if (!e.isIntersecting) { if (e.boundingClientRect.top < (e.rootBounds ? e.rootBounds.top : 0)) { t.classList.add('up'); t.classList.remove('in'); } else t.classList.remove('in', 'up'); }
    }), { threshold: [0, 0.15], rootMargin: '0px 0px -6% 0px' });
    rvs.forEach((el) => io.observe(el));
  }

  /* ---------- 어디까지 읽었는지: 맨 위 얇은 막대 (고민 카드 rd-bar) ---------- */
  const prog = document.querySelector('main.sv .sv-prog b');
  if (prog) {
    const onScroll = () => { const se = document.scrollingElement || document.documentElement; prog.style.width = Math.min(100, se.scrollTop / Math.max(1, se.scrollHeight - innerHeight) * 100) + '%'; };
    addEventListener('scroll', onScroll, { passive: true }); onScroll();
  }

  /* ---------- 인사: '할부로 살까, 렌트로 탈까?' ↔ '○○님을 위해 준비했어요' 천천히 번갈아 ---------- */
  const rot = document.querySelector('main.sv .sv-rot');
  if (rot && !calm) {
    const ph = [...rot.querySelectorAll('.sv-ph')]; let i = 0;
    setInterval(() => {
      if (document.hidden) return;
      const a = ph[i], b = ph[(i + 1) % ph.length];
      a.classList.add('out'); a.classList.remove('on');
      setTimeout(() => { a.classList.add('rs'); a.classList.remove('out'); void a.offsetWidth; a.classList.remove('rs'); }, 700); setTimeout(() => b.classList.add('on'), 380);
      i = (i + 1) % ph.length;
    }, 4200);
  }
  document.querySelectorAll('main.sv .vs > *').forEach((c, i) => { c.style.transitionDelay = (Math.floor(i / 3) * 60) + 'ms'; });

  /* ---------- 항목별 풀이: 접어 두고, 눌러서 펼침. '모두 펼치기'로 한 번에 ---------- */
  const folds = [...document.querySelectorAll('main.sv details.sv-fold')];
  const allBtn = document.querySelector('main.sv .sv-fold-all');
  const syncAll = () => { if (allBtn) allBtn.textContent = folds.length && folds.every((d) => d.open) ? '모두 접기' : '모두 펼치기'; };
  folds.forEach((d) => d.addEventListener('toggle', syncAll));
  if (allBtn) allBtn.addEventListener('click', () => { const open = !folds.every((d) => d.open); folds.forEach((d) => { d.open = open; }); syncAll(); });

  /* ---------- 장기렌트, 나에게 맞을까요? 두 장 카드 (cf-v4.js v17 그대로) ---------- */
  const duo = document.querySelector('main.sv .cf4-duo2');
  if (duo) {
    const cards = [...duo.querySelectorAll('.dc')];
    const fit = () => { cards.forEach((dc) => { const c = dc.querySelector('.card'); c.style.height = dc.classList.contains('open') ? dc.querySelector('.b').scrollHeight + 'px' : dc.classList.contains('mini') ? '56px' : ''; }); };
    const open = (dc) => {
      const was = dc.classList.contains('open');
      cards.forEach((x) => { x.classList.remove('open', 'mini'); x.querySelector('.card').setAttribute('aria-expanded', 'false'); x.style.removeProperty('--rx'); x.style.removeProperty('--ry'); });
      if (!was) { dc.classList.add('open'); dc.querySelector('.card').setAttribute('aria-expanded', 'true'); cards.filter((x) => x !== dc).forEach((x) => x.classList.add('mini')); }
      duo.classList.toggle('has-open', !was);
      requestAnimationFrame(fit);
    };
    cards.forEach((dc) => {
      const c = dc.querySelector('.card');
      c.addEventListener('click', (e) => { if (e.target.closest('.x')) { e.stopPropagation(); return open(dc); } open(dc); });
      c.addEventListener('keydown', (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); open(dc); } });
      if (!calm) {
        dc.addEventListener('pointermove', (e) => { if (e.pointerType !== 'mouse' || duo.classList.contains('has-open')) return; const r = dc.getBoundingClientRect(); const x = (e.clientX - r.left) / r.width - 0.5, y = (e.clientY - r.top) / r.height - 0.5; dc.style.setProperty('--ry', (x * 36).toFixed(1) + 'deg'); dc.style.setProperty('--rx', (-y * 8).toFixed(1) + 'deg'); dc.classList.add('hov'); });
        dc.addEventListener('pointerleave', () => { dc.style.setProperty('--ry', '0deg'); dc.style.setProperty('--rx', '0deg'); dc.classList.remove('hov'); });
      }
    });
    addEventListener('resize', fit);
    if (calm) duo.classList.add('arr');
    else {
      const io = new IntersectionObserver((es) => es.forEach((e) => { if (!e.isIntersecting) return; io.disconnect(); duo.classList.add('arr');
        if (!matchMedia('(hover: hover)').matches) setTimeout(() => { cards[0].classList.add('peek'); setTimeout(() => cards[0].classList.remove('peek'), 1300); }, 900); }), { threshold: 0.35 });
      io.observe(duo);
    }
  }

  /* ---------- 오프닝: 두 장 카드가 벌어지며 '○○님을 위해 준비했어요' → 양쪽 대각선으로 날아가며 열림 (2.5초) ----------
     고객 링크는 처음 열 때 한 번, 영업자 미리보기는 '오프닝 보기' 버튼으로 */
  const tpl = document.getElementById('sv-op');
  const playOp = () => {
    if (!tpl) return;
    document.getElementById('op')?.remove();
    const op = tpl.content.firstElementChild.cloneNode(true);
    if (window.__svPreview) op.classList.add('pv');
    document.body.appendChild(op);
    if (matchMedia('(prefers-reduced-motion: reduce)').matches) { op.remove(); return; }
    const T = []; let done = false;
    const go = () => { if (done) return; done = true; T.forEach(clearTimeout); op.classList.add('split', 'go'); setTimeout(() => op.remove(), 700); };
    requestAnimationFrame(() => requestAnimationFrame(() => op.classList.add('in')));
    T.push(setTimeout(() => op.classList.add('split'), 620), setTimeout(go, 1900));
    op.addEventListener('click', go);
  };
  window.__svOpening = playOp;
  if (window.__svPreview) {
    const intro = document.querySelector('main.sv .sv-intro');
    if (intro) { intro.style.position = 'relative'; const b = document.createElement('button'); b.type = 'button'; b.className = 'sv-op-btn'; b.textContent = '▶ 오프닝 보기'; b.addEventListener('click', playOp); intro.appendChild(b); }
  } else {
    let seen = false; const key = 'sv_op_' + location.pathname + location.search;
    try { seen = sessionStorage.getItem(key) === '1'; sessionStorage.setItem(key, '1'); } catch (_) {}
    if (!seen) playOp();
  }
})();
