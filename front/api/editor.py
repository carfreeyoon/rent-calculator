"""영업자 화면 API (Vercel Python). /api/editor?op=...

login   POST {ticket}         CRM 확인증 → 세션 쿠키 + 영업자 설정
me      GET                   세션 확인
parse   POST {raw}            카트너 견적 원문 → 견적 필드
preview POST {payload}        고객 화면 HTML
save    POST {payload}        짧은 링크 저장 → 주소·카톡 문구
settings POST {...}           영업자 화면 설정 저장
"""
import json
import os
import sys
import time
from http.server import BaseHTTPRequestHandler
from http.cookies import SimpleCookie
from urllib.parse import urlparse, parse_qs

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "_core"))

import crm_core  # noqa: E402
import quote_core  # noqa: E402

COOKIE = "cf_staff"
APP_BASE = os.environ.get("APP_BASE_URL", "https://compare-carfreeoh.com").rstrip("/")


def kakao_message(url, customer_name, finance_mode):
    name = str(customer_name or "").strip()
    display = (name if name.endswith("님") else name + "님") if name else "고객님"
    compare = "할부·리스" if finance_mode == "lease" else "할부·렌트"
    return (f"🚗{display},\n요청하신 [{compare}] 비교 계산이 완료되었습니다. ✨\n\n"
            "어떤 방식이 유리한지 확인해 보세요.\n할부 조건도 링크에서 바로 바꿔 볼 수 있어요. 👇\n\n"
            f"카라이프에 자유를 더하다, 카프리오!\n\n{url}")


def render_preview(payload):
    import customer_v2
    from photos import vehicle_photo
    values = quote_core.compute(payload)
    values.update(customer_v2.presentation_settings(payload))
    hero = vehicle_photo(values["car_name"])
    html = customer_v2.build_customer_html(preview=False, car_image=hero, **values)
    # 미리보기에는 고객용 오프닝 화면을 빼고 바로 보이게
    html = html.replace('id="comparisonOpening"', 'id="comparisonOpening" style="display:none"', 1).replace(
        "document.getElementById('comparisonOpening')", "null", 1)
    # 떠 있는 전화 버튼을 영업자 화면이 아니라 미리보기 폰 화면 안에 띄운다
    return (html.replace("const pdoc = window.parent.document;", "const pdoc = document;", 1)
                .replace("const pw = window.parent;", "const pw = window;", 1)
                .replace("window.frameElement.getBoundingClientRect()", "({top: 0, left: 0})", 1))


class handler(BaseHTTPRequestHandler):
    def _send(self, status, body, cookie=None, ctype="application/json; charset=utf-8"):
        raw = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "no-store")
        if cookie is not None:
            self.send_header("Set-Cookie", cookie)
        self.end_headers()
        self.wfile.write(raw)

    def _staff(self):
        jar = SimpleCookie(self.headers.get("Cookie", ""))
        return crm_core.read_session(jar[COOKIE].value) if COOKIE in jar else None

    def _body(self):
        length = int(self.headers.get("Content-Length") or 0)
        if length > 2_000_000:
            return {}
        try:
            return json.loads(self.rfile.read(length).decode("utf-8") or "{}")
        except Exception:
            return {}

    def do_GET(self):
        op = parse_qs(urlparse(self.path).query).get("op", [""])[0]
        if op == "me":
            staff = self._staff()
            if not staff:
                return self._send(401, {"error": "login"})
            return self._send(200, {"staff": staff, "settings": crm_core.load_settings(staff["staffId"])})
        return self._send(404, {"error": "unknown"})

    def do_POST(self):
        op = parse_qs(urlparse(self.path).query).get("op", [""])[0]
        data = self._body()
        if op == "login":
            staff = crm_core.verify_ticket(str(data.get("ticket") or ""))
            if not staff:
                return self._send(401, {"error": "CRM 확인증이 맞지 않거나 1분이 지났어요. CRM에서 다시 눌러 주세요."})
            cookie = f"{COOKIE}={crm_core.make_session(staff)}; Path=/; Max-Age={crm_core.SESSION_HOURS * 3600}; HttpOnly; Secure; SameSite=Lax"
            return self._send(200, {"staff": staff, "settings": crm_core.load_settings(staff["staffId"])}, cookie=cookie)

        staff = self._staff()
        if not staff:
            return self._send(401, {"error": "login"})

        if op == "parse":
            fields = quote_core.parse_quote(str(data.get("raw") or ""))
            if not fields:
                return self._send(422, {"error": "견적을 읽지 못했어요. 카트너 견적 전체를 그대로 붙여넣어 주세요."})
            import customer_v2
            ins, pct = customer_v2.default_insurance(fields["installment_car_price"], fields["car_name"])
            return self._send(200, {"fields": fields, "insurance_default": ins, "insurance_pct": pct})

        if op == "preview":
            started = time.time()
            html = render_preview(data.get("payload") or {})
            return self._send(200, {"html": html, "ms": int((time.time() - started) * 1000)})

        if op == "save":
            payload = quote_core.share_payload(data.get("payload") or {})
            if not payload.get("car_name") or not payload.get("rent_monthly_pay"):
                return self._send(422, {"error": "견적을 먼저 넣어 주세요."})
            from share_store import ShareStore
            try:
                code = ShareStore(os.environ.get("NEON_DATABASE_URL", "")).save(payload)
            except Exception:
                return self._send(503, {"error": "저장이 잠시 안 돼요. 다시 눌러 주세요."})
            url = f"{APP_BASE}/?view=client&q={code}"
            crm_core.save_settings(staff["staffId"], data.get("settings") or {})
            return self._send(200, {"code": code, "url": url,
                                    "message": kakao_message(url, payload.get("customer_name"), payload.get("finance_mode"))})

        if op == "load":
            from urllib.parse import urlparse as _u, parse_qs as _q
            raw = str(data.get("q") or "").strip()
            value = _q(_u(raw).query).get("q", [raw])[0] if "q=" in raw else raw
            from share_store import ShareStore, decode_share
            try:
                payload = decode_share(value, ShareStore(os.environ.get("NEON_DATABASE_URL", "")))
            except Exception:
                return self._send(404, {"error": "링크를 찾지 못했어요. 주소를 다시 확인해 주세요."})
            return self._send(200, {"payload": payload})

        if op == "settings":
            ok = crm_core.save_settings(staff["staffId"], data)
            return self._send(200 if ok else 503, {"ok": ok})

        return self._send(404, {"error": "unknown"})
