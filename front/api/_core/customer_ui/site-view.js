/* 사이트 화면: 새 사이트(작업실 cf-v4.js) 고민 카드 숫자 카드·읽기 모션·장기렌트 두 장 카드 동작을 그대로 옮김.
   숫자는 info-calc.js 계산(window.CF_CALC)을 읽어 온다 — 조건 시트로 바꾸면 여기도 같이 바뀐다. */
(() => {
  const calm = matchMedia('(prefers-reduced-motion: reduce)').matches || document.documentElement.classList.contains('no-motion');
  const M = (n) => Math.round(n / 10000).toLocaleString('ko-KR') + '만';
  const won = (n) => n.toLocaleString('ko-KR');
  const count = (el, to, ms = 800) => {
    const from = +(el.dataset.v || 0), t0 = performance.now(); el.dataset.v = to;
    if (calm) { el.textContent = won(to); return; }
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
      cur = k; bz.hidden = k === 'own';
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
      const insTax = C.lease ? v.totalIns + (C.taxIncluded ? 0 : C.totalTax) : 0;
      const rows = [
        ['월 납입', M(v.monthly), M(C.rentMonthly)],
        ['보험·세금', M(v.totalIns + C.totalTax), C.lease ? (insTax ? M(insTax) : '포함') : '포함'],
        ['취득세', M(C.regTax), C.lease ? '리스료에' : '포함'],
        ['할부이자', M(v.interest), '없음'],
        k === 'ret' ? ['만기 때', '팔면 −' + M(v.sell), '반납'] : ['만기 때', '계속 내 차', '인수 ' + M(C.takeoverPrice + C.takeoverTax)],
      ];
      card.querySelector('.mini').innerHTML = rows.map((r) => `<dt>${r[0]}</dt><dd class="a">${r[1]}</dd><dd class="b">${r[2]}</dd>`).join('');
      // 뒷면: 새 사이트 숫자표 (세부항목 | 할부 구매 | 장기렌트·리스)
      const finName = C.lease ? '리스' : '장기렌트', n = C.months;
      const sellA = k === 'ret' ? '−' + M(v.sell) : '0원', sellB = k === 'ret' ? '반납' : '+' + M(C.takeoverPrice + C.takeoverTax);
      const instTot = k === 'ret' ? v.instRet : v.instTake, finTot = k === 'ret' ? v.finRet : v.finTake;
      const ln = (cls, a, b, c) => `<div class="ln ${cls}"><span>${a}</span><span>${b}</span><span>${c}</span></div>`;
      const left = [['할부이자', M(v.interest)], ['보험료', M(v.totalIns)], ['취등록세', M(C.regTax)], ['자동차세', M(C.totalTax)]];
      const body = C.lease
        ? ln('', '할부이자', M(v.interest), '없음') + ln('', '보험료', M(v.totalIns), M(v.totalIns)) + ln('', '취등록세', M(C.regTax), '리스료에 포함')
          + ln('', '자동차세', M(C.totalTax), C.taxIncluded ? '리스료에 포함' : M(C.totalTax))
        : `<div class="mg"><div>${left.map(([a, b]) => `<div class="ln"><span>${a}</span><span>${b}</span></div>`).join('')}</div><div class="inc">월 렌트료에<br>모두 포함</div></div>`;
      card.querySelector('.sv-tbl').innerHTML = ln('th', '세부항목', '할부 구매', finName)
        + ln('', '선납금', won(p.prepaid) + '원', won(C.rentDeposit || 0) + '원')
        + ln('', k === 'ret' ? '월납금(이자 별도)' : '월납금(이자 별도)', '월 ' + (v.monthly / 10000).toFixed(1) + '만', '월 ' + (C.rentMonthly / 10000).toFixed(1) + '만')
        + body
        + ln('sell', k === 'ret' ? '차량매각' : '만기 인수금', sellA, sellB)
        + ln('tot', '월환산', '월 ' + (instTot / n / 10000).toFixed(1) + '만', '월 ' + (finTot / n / 10000).toFixed(1) + '만')
        + ln('tot', '총비용', M(instTot), M(finTot));
      const bt = card.querySelector('.bt'); const winName = win === 'a' ? '할부가' : (C.lease ? '리스가' : '장기렌트가');
      bt.innerHTML = `${winName} 총 <em class="${win}">${won(Math.abs(a - b))}만원</em> 가벼워요`;
      fitCC();
    };
    /* 앞면 요약 ↔ 뒷면 숫자표: 버튼·옆으로 밀기 (새 사이트 261211 코드 그대로) */
    const cc = card.querySelector('.cf4-cc'), F = cc.querySelector('.front'), B = cc.querySelector('.back');
    const dots = card.querySelector('.cf-cc-dots');
    function fitCC() { cc.style.height = (cc.classList.contains('on') ? B : F).scrollHeight + 'px'; }
    const turn = () => { cc.classList.toggle('on'); const on = cc.classList.contains('on'); dots.children[0].classList.toggle('on', !on); dots.children[1].classList.toggle('on', on); fitCC(); };
    cc.querySelectorAll('.turn').forEach((b) => b.addEventListener('click', (e) => { e.stopPropagation(); turn(); }));
    [...dots.children].forEach((d, i) => d.addEventListener('click', () => { if (cc.classList.contains('on') !== (i === 1)) turn(); }));
    let x0 = null, y0 = 0, dx = 0, drag = false;
    const W = () => cc.getBoundingClientRect().width + 12;
    const put = (d) => { const on = cc.classList.contains('on'); const base = on ? -W() : 0; let t = base + d; if (t > 0) t *= .3; if (t < -W()) t = -W() + (t + W()) * .3; F.style.transform = `translateX(${t}px)`; B.style.transform = `translateX(${t + W()}px)`; };
    const clear = () => { F.style.transform = B.style.transform = ''; cc.classList.remove('cf-drag'); };
    cc.addEventListener('touchstart', (e) => { cc.classList.remove('cf-nudge'); if (e.touches.length > 1) return; x0 = e.touches[0].clientX; y0 = e.touches[0].clientY; dx = 0; drag = false; }, { passive: true });
    cc.addEventListener('touchmove', (e) => {
      if (x0 === null) return; const t = e.touches[0]; dx = t.clientX - x0; const dy = t.clientY - y0;
      if (!drag) { if (Math.abs(dx) > 10 && Math.abs(dx) > Math.abs(dy) * 1.3) { drag = true; cc.classList.add('cf-drag'); } else if (Math.abs(dy) > 10) { x0 = null; return; } else return; }
      e.preventDefault(); put(dx);
    }, { passive: false });
    const end = () => { if (x0 === null) return; x0 = null; if (!drag) return; const on = cc.classList.contains('on'); clear(); if ((!on && dx < -50) || (on && dx > 50)) turn(); };
    cc.addEventListener('touchend', end); cc.addEventListener('touchcancel', end);
    addEventListener('resize', fitCC);
    try { new ResizeObserver(fitCC).observe(F); new ResizeObserver(fitCC).observe(B); } catch (_) {}
    if (!calm) {
      const io2 = new IntersectionObserver((es) => { if (!es[0].isIntersecting || cc.classList.contains('on')) return; io2.disconnect();
        setTimeout(() => { if (cc.classList.contains('on')) return; cc.classList.add('cf-nudge'); setTimeout(() => cc.classList.remove('cf-nudge'), 1100); }, 2200); }, { threshold: .6 });
      io2.observe(cc);
    }
    fitCC();
    card.querySelectorAll('.seg button').forEach((b) => { b.onclick = () => show(b.dataset.k); });
    bi.onchange = () => { window.CF_CALC && window.CF_CALC.setCorp(bi.checked); };
    document.addEventListener('cf-recalc', () => { if (shown) show(cur); });
    const go = () => { if (shown) return; if (!window.CF_CALC) { setTimeout(go, 120); return; } shown = true; show(cur); };
    if (calm) setTimeout(go, 0); else new IntersectionObserver((es, io) => es.forEach((e) => { if (e.isIntersecting) { io.disconnect(); go(); } }), { threshold: 0.2 }).observe(card);
    setTimeout(go, 1500);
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
})();
