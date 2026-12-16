// 카탈로그 PDF 중계: 고객 화면 안 뷰어(PDF.js)가 필요한 부분만 쪼개서 받아 간다.
// 카트너 카탈로그 주소(carestimate.kr)만 받고, 한 번에 최대 2MB. 같은 조각은 버셀 캐시에 하루 보관.
const ALLOW = /^https:\/\/carestimate\.kr\/assets\/pdf\/catalog\/[A-Za-z0-9_-]+\.pdf$/;
const MAX = 2 * 1024 * 1024;

module.exports = async (req, res) => {
  const q = req.query || {};
  const url = String(q.u || '');
  if (!ALLOW.test(url)) { res.status(400).json({ error: 'not allowed' }); return; }
  try {
    if (q.len === '1') {
      const r = await fetch(url, { method: 'HEAD' });
      const len = Number(r.headers.get('content-length') || 0);
      if (!r.ok || !len) { res.status(502).json({ error: 'upstream' }); return; }
      res.setHeader('Cache-Control', 'public, s-maxage=86400, stale-while-revalidate=604800');
      res.status(200).json({ length: len });
      return;
    }
    const s = Math.max(0, parseInt(q.s, 10) || 0);
    const e = parseInt(q.e, 10);
    if (!(e >= s) || e - s + 1 > MAX) { res.status(400).json({ error: 'bad range' }); return; }
    const r = await fetch(url, { headers: { Range: `bytes=${s}-${e}` } });
    if (r.status !== 206 && r.status !== 200) { res.status(502).json({ error: 'upstream' }); return; }
    let buf = Buffer.from(await r.arrayBuffer());
    if (r.status === 200) buf = buf.subarray(s, e + 1);   // 범위를 무시한 서버 대비
    res.setHeader('Content-Type', 'application/octet-stream');
    res.setHeader('Cache-Control', 'public, s-maxage=86400, stale-while-revalidate=604800');
    res.status(200).send(buf);
  } catch (err) {
    res.status(502).json({ error: 'upstream' });
  }
};
