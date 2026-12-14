"""CRM 확인증 검증 + 영업자 세션 쿠키 + 영업자 설정 저장 (Vercel용, streamlit 없음)."""
import base64, hashlib, hmac, json, os, re, time

SETTING_KEYS = ("section_order", "visible_sections", "contact_name", "contact_phone", "view_mode", "show_return", "show_takeover", "layouts")
_seen = {}


def _b64d(text):
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def _b64e(raw):
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def secret():
    return os.environ.get("RENT_HANDOFF_SECRET", "")


def verify_ticket(ticket, now_ms=None):
    key = secret()
    if len(key) < 32 or not isinstance(ticket, str) or ticket.count(".") != 1 or len(ticket) > 2000:
        return None
    body, sig = ticket.split(".")
    try:
        if not hmac.compare_digest(hmac.new(key.encode(), body.encode(), hashlib.sha256).digest(), _b64d(sig)):
            return None
        data = json.loads(_b64d(body).decode("utf-8"))
    except Exception:
        return None
    now_ms = now_ms if now_ms is not None else time.time() * 1000
    if (not isinstance(data, dict) or data.get("v") != 1 or data.get("aud") != "rent"
            or not isinstance(data.get("exp"), (int, float)) or data["exp"] < now_ms or data["exp"] > now_ms + 120_000
            or not re.fullmatch(r"[A-Za-z0-9_\-:.]{1,80}", str(data.get("staffId", "")))
            or not re.fullmatch(r"[A-Za-z0-9_\-]{8,40}", str(data.get("nonce", "")))):
        return None
    for k, exp in list(_seen.items()):
        if exp < now_ms:
            del _seen[k]
    if data["nonce"] in _seen:
        return None
    _seen[data["nonce"]] = data["exp"]
    clean = lambda v, n: str(v or "").strip()[:n]
    return {"staffId": str(data["staffId"]), "name": clean(data.get("name"), 30), "position": clean(data.get("position"), 20),
            "team": clean(data.get("team"), 30), "phone": clean(data.get("phone"), 20)}


SESSION_HOURS = 12


def make_session(staff):
    body = _b64e(json.dumps({**staff, "exp": int(time.time()) + SESSION_HOURS * 3600}, ensure_ascii=False).encode())
    sig = _b64e(hmac.new(("session:" + secret()).encode(), body.encode(), hashlib.sha256).digest())
    return body + "." + sig


def read_session(cookie_value):
    key = secret()
    if len(key) < 32 or not cookie_value or cookie_value.count(".") != 1:
        return None
    body, sig = cookie_value.split(".")
    expected = _b64e(hmac.new(("session:" + key).encode(), body.encode(), hashlib.sha256).digest())
    if not hmac.compare_digest(expected, sig):
        return None
    try:
        data = json.loads(_b64d(body).decode("utf-8"))
    except Exception:
        return None
    return data if data.get("exp", 0) > time.time() else None


def _connect():
    url = os.environ.get("STAFF_DATABASE_URL") or os.environ.get("NEON_DATABASE_URL") or ""
    if not url:
        return None
    from share_store import connect_database
    return connect_database(url)


def load_settings(staff_id):
    try:
        conn = _connect()
        if conn is None:
            return {}
        with conn:
            row = conn.execute("SELECT payload FROM public.staff_settings WHERE staff_id = %s", (staff_id,)).fetchone()
        return row[0] if row and isinstance(row[0], dict) else {}
    except Exception:
        return {}


def save_settings(staff_id, payload):
    payload = {k: payload[k] for k in SETTING_KEYS if k in payload}
    try:
        conn = _connect()
        if conn is None:
            return False
        with conn:
            conn.execute("INSERT INTO public.staff_settings (staff_id, payload, updated_at) VALUES (%s, %s::jsonb, now()) "
                         "ON CONFLICT (staff_id) DO UPDATE SET payload = public.staff_settings.payload || EXCLUDED.payload, updated_at = now()",
                         (staff_id, json.dumps(payload, ensure_ascii=False)))
        return True
    except Exception:
        return False
