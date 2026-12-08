// 총비용 비교서 PDF·사진 (버셀용). 서버에 WeasyPrint가 없어서, 같은 비교서 HTML을 크롬으로 찍는다.
// 영업자 로그인(cf_staff 쿠키)이 있어야 하고, 페이지 밖 주소는 하나도 불러오지 않는다.
const crypto = require('crypto');
const path = require('path');

const b64url = (buf) => Buffer.from(buf).toString('base64').replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
function staffFromCookie(header) {
  const m = /(?:^|;\s*)cf_staff=([^;]+)/.exec(header || '');
  const key = process.env.RENT_HANDOFF_SECRET || '';
  if (!m || key.length < 32) return null;
  const [body, sig] = decodeURIComponent(m[1]).split('.');
  if (!body || !sig) return null;
  const expected = b64url(crypto.createHmac('sha256', 'session:' + key).update(body).digest());
  if (expected.length !== sig.length || !crypto.timingSafeEqual(Buffer.from(expected), Buffer.from(sig))) return null;
  try {
    const data = JSON.parse(Buffer.from(body.replace(/-/g, '+').replace(/_/g, '/'), 'base64').toString('utf8'));
    return data.exp > Date.now() / 1000 ? data : null;
  } catch (_) { return null; }
}

async function readBody(req) {
  if (req.body && typeof req.body === 'object') return req.body;
  const chunks = []; for await (const c of req) chunks.push(c);
  try { return JSON.parse(Buffer.concat(chunks).toString('utf8') || '{}'); } catch (_) { return {}; }
}

let browserPromise = null;
async function browser() {
  if (!browserPromise) {
    browserPromise = (async () => {
      // 둘 다 ES 모듈이라 import()로 불러온다
      const chromium = (await import('@sparticuz/chromium')).default;
      const puppeteer = (await import('puppeteer-core')).default;
      const executablePath = await chromium.executablePath();
      // 한글 글꼴(Pretendard)을 크롬 글꼴 폴더에 넣는다
      const fs = require('fs');
      const fontDir = process.env.FONTCONFIG_PATH || path.join(require('os').tmpdir(), 'fonts');
      fs.mkdirSync(fontDir, { recursive: true });
      const target = path.join(fontDir, 'PretendardVariable.ttf');
      if (!fs.existsSync(target)) fs.copyFileSync(path.join(__dirname, '_fonts', 'PretendardVariable.ttf'), target);
      return puppeteer.launch({ args: chromium.args, executablePath, headless: true,
        defaultViewport: { width: 794, height: 1123, deviceScaleFactor: 1 } });
    })().catch((e) => { browserPromise = null; throw e; });
  }
  return browserPromise;
}

module.exports = async (req, res) => {
  const send = (status, obj) => { res.statusCode = status; res.setHeader('Content-Type', 'application/json; charset=utf-8'); res.setHeader('Cache-Control', 'no-store'); res.end(JSON.stringify(obj)); };
  if (req.method !== 'POST') return send(405, { error: 'POST' });
  if (!staffFromCookie(req.headers.cookie)) return send(401, { error: 'login' });
  const { html, image } = await readBody(req);
  if (typeof html !== 'string' || html.length > 15000000) return send(400, { error: 'html' });
  let page;
  try {
    const b = await browser();
    page = await b.newPage();
    await page.setJavaScriptEnabled(false);
    await page.setRequestInterception(true);
    page.on('request', (r) => (r.url().startsWith('data:') ? r.continue() : r.abort()));
    await page.setContent(html, { waitUntil: 'load', timeout: 20000 });
    await page.evaluate(() => document.fonts && document.fonts.ready);
    const pdf = await page.pdf({ printBackground: true, preferCSSPageSize: true });
    // 장마다 사진: 미리보기는 1.6배, 사진 받기는 2.4배 (스트림릿과 같은 배율, 96dpi 기준을 72pt로 맞춤)
    const scale = (image ? 2.4 : 1.6) * 72 / 96;
    await page.setViewport({ width: 794, height: 1123, deviceScaleFactor: scale });
    const pages = [];
    for (const el of await page.$$('.page')) pages.push(Buffer.from(await el.screenshot({ type: 'png' })).toString('base64'));
    send(200, { pdf: Buffer.from(pdf).toString('base64'), pages });
  } catch (e) {
    send(503, { error: 'PDF를 만들지 못했어요. 잠시 후 다시 눌러 주세요.', detail: String(e && e.message || e).slice(0, 200) });
  } finally { if (page) page.close().catch(() => {}); }
};
