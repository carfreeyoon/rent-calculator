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


def render_preview(payload, with_basis=False):
    """스트림릿 영업자 화면과 같은 폰 모양 미리보기(preview=True)."""
    import customer_v2
    from photos import vehicle_photo
    values = quote_core.compute(payload)
    values.update(customer_v2.presentation_settings(payload))
    hero = vehicle_photo(values["car_name"])
    html = customer_v2.build_customer_html(preview=True, car_image=hero, **values)
    if not with_basis:
        return html
    return html, basis_tables(html, values, hero)


def basis_tables(html, values, hero):
    """영업자 화면 옆에 늘 펼쳐 둘 '계산에 사용한 기준' 세 표. 고객 화면과 같은 표, 같은 초록 표시."""
    import customer_v2
    from bs4 import BeautifulSoup
    rates = BeautifulSoup(html, "html.parser").select_one("#rates")
    if rates is None or "pv-off" in (rates.get("class") or []):
        shown = dict(values)
        shown["visible_sections"] = {**(values.get("visible_sections") or {}), "rate_table": True}
        full = customer_v2.build_customer_html(preview=True, car_image=hero, **shown)
        rates = BeautifulSoup(full, "html.parser").select_one("#rates")
    if rates is None:
        return ""
    blocks = []
    for i, d in enumerate([x for x in rates.select("details") if "sv-rates" not in (x.get("class") or [])]):
        kind = "can" if i < 2 else "fixed"
        if i == 0:
            blocks.append('<div class="cf-basis-group can"><b>바꿀 수 있는 기준</b><small>왼쪽 할부 조건에서 바꿔요</small></div>')
        if i == 2:
            blocks.append('<div class="cf-basis-group fixed"><b>정해진 기준</b><small>차량에 따라 정해져 못 바꿔요</small></div>')
        summary = d.select_one("summary")
        sub = summary.select_one("span")
        sub_text = sub.get_text(strip=True) if sub else ""
        if sub:
            sub.extract()
        title = summary.get_text(strip=True)
        summary.extract()
        blocks.append(f'<div class="cf-basis-card {kind}"><div class="cf-basis-h"><b>{title}</b>'
                      + (f'<small>{sub_text}</small>' if sub_text else "") + f'</div>{d.decode_contents()}</div>')
    return "".join(blocks)


# 스트림릿 고객 화면(app.py IS_CLIENT_VIEW)이 링크에 값이 없을 때 쓰는 기본값과 똑같이
CLIENT_DEFAULTS = {
    "car_name": "기아 카니발 가솔린 1.6 터보 하이브리드 2WD 7인승 노블레스", "car_option": "-", "car_price": 47810000,
    "months": 60, "mileage": "2만Km", "rent_monthly_pay": 600930, "rent_deposit": 0, "cc_text": "1600CC이하",
    "cc_raw_text": "1598cc", "fuel_text": "휘발유/전기", "passenger_count": 7, "car_shape": "하이브리드",
    "installment_resale_pct": 50, "rent_resale_pct": 58, "installment_rate": 5.0, "insurance_annual": 1000000,
    "installment_prepaid": 0, "prepaid_incl_tax": False, "is_corporate": False, "finance_mode": "rent", "lease_tax_included": False,
}


def render_client(shared):
    """고객 링크 화면. 스트림릿 고객 화면과 같은 값으로 같은 HTML을 만든다(전화 버튼만 이 문서 안에 띄움)."""
    import customer_v2
    from photos import vehicle_photo
    q = {**CLIENT_DEFAULTS, **{k: v for k, v in (shared or {}).items() if v is not None}}
    q["car_price"] = int(q["car_price"])
    q.setdefault("installment_car_price", q["car_price"])
    q.setdefault("finance_car_price", q["car_price"])
    q["installment_resale_pct"] = round(float(q["installment_resale_pct"]), 1)  # 소수점 한 자리까지
    q["rent_resale_pct"] = float(q["rent_resale_pct"])
    q["customer_name"] = str((shared or {}).get("customer_name", "") or "").strip()
    values = quote_core.compute(q)
    values.update(customer_v2.presentation_settings(shared or {}))
    html = customer_v2.build_customer_html(preview=False, car_image=vehicle_photo(values["car_name"]), **values)
    return (html.replace("const pdoc = window.parent.document;", "const pdoc = document;", 1)
                .replace("const pw = window.parent;", "const pw = window;", 1)
                .replace("window.frameElement.getBoundingClientRect()", "({top: 0, left: 0})", 1)
                # 스트림릿용 '프레임 높이를 내용만큼 늘리기'를 끈다. 앞문(page.html)의 프레임은 화면 크기로 고정이고
                # 안에서 스크롤해야 하는데, 늘어나면 바깥이 스크롤을 막고 있어서 02 아래가 잘려 보인다.
                .replace("const frame = window.frameElement;\n          const height", "const frame = null;\n          const height", 1))


def guide_data(ctx):
    """개념·고객 질문: 카드 목록과 이 견적 기준 답변."""
    import sales_guide as sg
    ctx = {"rate": float(ctx.get("rate") or 5.8), "prepaid": int(ctx.get("prepaid") or 0), "ins": int(ctx.get("ins") or 0),
           "resale": float(ctx.get("resale") or 50), "corp": bool(ctx.get("corp"))}
    cards = []
    for c in sg.CARDS:
        hay = sg._norm(" ".join(str(c.get(k) or "") for k in ("title", "alias", "keys", "one", "easy", "say", "cat")))
        cards.append({"id": c["id"], "tab": c["tab"], "cat": c["cat"], "title": c["title"], "rel": c.get("rel", []), "hay": hay})
    return {"concept_cats": sg.CONCEPT_CATS, "question_cats": sg.QUESTION_CATS, "cards": cards,
            "answers": {c["id"]: sg._answer_html(c, ctx) for c in sg.CARDS}}


def render_customer(payload):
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
                .replace("window.frameElement.getBoundingClientRect()", "({top: 0, left: 0})", 1)
                # 스트림릿용 '프레임 높이를 내용만큼 늘리기'를 끈다. 앞문(page.html)의 프레임은 화면 크기로 고정이고
                # 안에서 스크롤해야 하는데, 늘어나면 바깥이 스크롤을 막고 있어서 02 아래가 잘려 보인다.
                .replace("const frame = window.frameElement;\n          const height", "const frame = null;\n          const height", 1))


def render_pdf(payload, for_image, link, staff):
    """총비용 비교서 PDF (스트림릿과 같은 pdf_sheet). 장마다 PNG도 같이 준다."""
    import base64
    try:
        from pdf_sheet import build_sheet_html
        from customer_v2 import format_phone
        values = quote_core.compute(payload)
        import customer_v2
        values.update(customer_v2.presentation_settings(payload))
        from photos import vehicle_photos_all
        photos = vehicle_photos_all(values["car_name"])
        html = build_sheet_html(values, photos=photos or {}, link="" if for_image else (link or ""), for_image=for_image,
                                staff_name=values.get("contact_name", ""), staff_phone=format_phone(values.get("contact_phone", "")))
        try:
            from weasyprint import HTML
            from pdf_sheet import ROOT
            pdf = HTML(string=html, base_url=str(ROOT)).write_pdf()
        except (ImportError, OSError):
            # 버셀에는 WeasyPrint가 쓰는 글꼴 엔진이 없다 → 같은 HTML을 /api/pdf(크롬)로 찍는다
            return 200, {"html": html}
    except Exception as exc:  # 서버에 PDF 엔진이 없을 때
        return 503, {"error": "PDF를 만들지 못했어요. 잠시 후 다시 눌러 주세요.", "detail": type(exc).__name__ + ": " + str(exc)[:200]}
    if not pdf:
        return 503, {"error": "PDF를 만들지 못했어요."}
    pages = []
    try:
        import io
        import pypdfium2 as pdfium
        for page in pdfium.PdfDocument(pdf):
            buf = io.BytesIO()
            page.render(scale=2.4 if for_image else 1.6).to_pil().save(buf, format="PNG")
            pages.append(base64.b64encode(buf.getvalue()).decode())
    except Exception:
        pages = []
    return 200, {"pdf": base64.b64encode(pdf).decode(), "pages": pages}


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
        if op == "client":
            # 고객 링크 화면 (로그인 없음). 못 찾거나 못 읽으면 스트림릿 고객 화면으로 넘긴다
            qs = parse_qs(urlparse(self.path).query)
            value = (qs.get("q", [""])[0] or "").strip()
            fallback = os.environ.get("STREAMLIT_BASE", "https://carfreeoh-rentcalculator.streamlit.app").rstrip("/")
            try:
                from share_store import ShareStore, decode_share
                shared = decode_share(value, ShareStore(os.environ.get("NEON_DATABASE_URL", "")))
                html = render_client(shared)
            except Exception:
                from urllib.parse import quote
                self.send_response(302)
                self.send_header("Location", f"{fallback}/?view=client&q={quote(value)}&embed=true")
                self.end_headers()
                return
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(html.encode("utf-8"))
            return
        if op == "health":
            info = {}
            try:
                import weasyprint  # noqa: F401
                info["pdf"] = "ok"
            except Exception as exc:
                info["pdf"] = type(exc).__name__ + ": " + str(exc)[:160]
            return self._send(200, info)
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
                return self._send(422, {"error": "견적을 읽지 못했어요. 카트너나 업퍼센트 견적 전체를 그대로 붙여넣어 주세요."})
            import customer_v2
            ins, pct = customer_v2.default_insurance(fields["installment_car_price"], fields["car_name"])
            return self._send(200, {"fields": fields, "insurance_default": ins, "insurance_pct": pct})

        if op == "preview":
            started = time.time()
            html, basis = render_preview(data.get("payload") or {}, with_basis=True)
            return self._send(200, {"html": html, "basis": basis, "ms": int((time.time() - started) * 1000)})

        if op == "guide":
            return self._send(200, guide_data(data.get("ctx") or {}))

        if op == "pdf":
            return self._send(*render_pdf(data.get("payload") or {}, bool(data.get("image")), str(data.get("link") or ""), staff))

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
