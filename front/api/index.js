// 고객 링크 앞문: 카톡 미리보기(제목·썸네일) + 진입 화면 → 뒤에서 미리 불러온 비교표(Streamlit)로 이어짐
const fs = require('fs');
const path = require('path');
const TEMPLATE = fs.readFileSync(path.join(__dirname, 'page.html'), 'utf8');
const APP = (process.env.STREAMLIT_BASE || 'https://carfreeoh-rentcalculator.streamlit.app').replace(/\/$/, '');

async function linkInfo(q) {
  // 긴 값은 링크 안에 견적이 들어 있는 형식(base64 JSON), 짧은 값은 DB 코드
  // mode: rent/lease, site: 사이트 보기로 만든 링크(자체 오프닝이 있어 앞문 인트로를 건너뜀)
  const pick = (m, v) => ({ mode: m === 'lease' ? 'lease' : 'rent', site: v === 'site' });
  try {
    if (q.length > 24) {
      const json = JSON.parse(Buffer.from(q.replace(/-/g, '+').replace(/_/g, '/'), 'base64').toString('utf8'));
      return pick(json.finance_mode, json.view_mode);
    }
    if (!process.env.NEON_DATABASE_URL || !/^[A-Z0-9]{4,12}$/.test(q)) return pick();
    const { neon } = require('@neondatabase/serverless');
    const sql = neon(process.env.NEON_DATABASE_URL);
    const rows = await sql`SELECT payload->>'finance_mode' AS m, payload->>'view_mode' AS v FROM public.share_links WHERE code = ${q} LIMIT 1`;
    return rows[0] ? pick(rows[0].m, rows[0].v) : pick();
  } catch (e) {
    return pick();
  }
}

const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');

module.exports = async (req, res) => {
  const url = new URL(req.url, `https://${req.headers.host}`);
  const q = url.searchParams.get('q') || '';
  const isClient = url.searchParams.get('view') === 'client' && q;
  const beta = url.searchParams.get('beta');
  if (beta === 'on' || beta === 'off') {
    // 영업자 화면: 기본은 새 화면(버셀). ?beta=off 를 연 브라우저만 기존 스트림릿 화면으로 돌아간다
    res.setHeader('Set-Cookie', beta === 'off' ? 'cf_beta=0; Path=/; Max-Age=2592000; Secure; SameSite=Lax' : 'cf_beta=; Path=/; Max-Age=0; Secure; SameSite=Lax');
    res.setHeader('Content-Type', 'text/html; charset=utf-8');
    return res.end(`<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><body style="font-family:-apple-system,sans-serif;display:grid;place-items:center;min-height:90vh;margin:0;color:#0b1f4a"><div style="text-align:center"><h2>${beta === 'off' ? '기존 영업자 화면으로 돌아왔어요' : '새 영업자 화면을 써요'}</h2><p style="color:#5b6b8c">이 브라우저에서만 적용돼요. CRM에서 견적 비교 버튼을 다시 눌러 주세요.</p></div></body>`);
  }
  if (!isClient) {
    const oldScreen = /(?:^|;\s*)cf_beta=0/.test(req.headers.cookie || '');
    res.statusCode = 302;
    res.setHeader('Location', oldScreen ? APP + url.search : '/editor' + url.search);
    return res.end();
  }
  const { mode, site } = await linkInfo(q);
  const fin = mode === 'lease' ? '리스' : '렌트';
  const origin = `https://${req.headers.host}`;
  // 비교표는 버셀이 바로 그린다(스트림릿을 거치지 않음). 버셀이 못 그리면 그 주소가 스트림릿으로 넘긴다
  const appSrc = `/api/editor?op=client&q=${encodeURIComponent(q)}`;
  const html = TEMPLATE
    .split('@@TITLE@@').join(esc(`할부·${fin} 총비용 비교 | 카프리오`))
    .split('@@DESC@@').join(esc(`할부일까, ${fin}일까? 총비용으로 나란히 비교했어요.`))
    .split('@@IMG@@').join(`${origin}/og-${site ? 'site-' : ''}${mode}${site ? '-v2' : ''}.jpg`)
    .split('@@URL@@').join(esc(origin + url.pathname + url.search))
    .split('@@APPORIGIN@@').join(origin)
    .split('@@APPSRC@@').join(esc(appSrc))
    .split('@@FIN@@').join(`${fin}일까?`)
    // 사이트 보기 링크: 비교표 안에 새 오프닝(두 장 카드)이 있어서 앞문 인트로(아이폰)는 띄우지 않는다
    .replace('</head>', site ? '<style>#view{display:none!important}</style></head>' : '</head>');
  res.setHeader('Content-Type', 'text/html; charset=utf-8');
  res.setHeader('Cache-Control', 'public, max-age=0, s-maxage=300');
  res.end(html);
};
