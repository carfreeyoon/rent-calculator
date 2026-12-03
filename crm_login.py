"""CRM에서 넘어온 1분짜리 확인증으로 영업자 로그인, 영업자별 화면 설정 저장.

확인증 형식(CRM /api/rent-handoff): base64url(JSON) + "." + HMAC-SHA256(RENT_HANDOFF_SECRET) base64url
JSON: {v:1, aud:"rent", staffId, name, position, team, phone, exp(ms), nonce}
비밀값이 없으면 이 기능은 꺼진 상태로 동작하고, 기존 비밀번호 입장은 그대로 남는다.
"""
import base64
import hashlib
import hmac
import json
import re
import threading
import time

import streamlit as st

_SETTING_KEYS = ("section_order", "visible_sections", "contact_name", "contact_phone")


def _b64decode(text):
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


@st.cache_resource
def _used_nonces():
    return {"lock": threading.Lock(), "seen": {}}


def verify_ticket(ticket, secret, now_ms=None):
    """맞으면 직원 정보 dict, 아니면 None."""
    if not secret or len(secret) < 32 or not isinstance(ticket, str) or ticket.count(".") != 1 or len(ticket) > 2000:
        return None
    body, sig = ticket.split(".")
    try:
        expected = hmac.new(secret.encode(), body.encode(), hashlib.sha256).digest()
        if not hmac.compare_digest(expected, _b64decode(sig)):
            return None
        data = json.loads(_b64decode(body).decode("utf-8"))
    except Exception:
        return None
    now_ms = now_ms if now_ms is not None else time.time() * 1000
    if (not isinstance(data, dict) or data.get("v") != 1 or data.get("aud") != "rent"
            or not isinstance(data.get("exp"), (int, float)) or data["exp"] < now_ms or data["exp"] > now_ms + 120_000
            or not re.fullmatch(r"[A-Za-z0-9_\-:.]{1,80}", str(data.get("staffId", "")))
            or not re.fullmatch(r"[A-Za-z0-9_\-]{8,40}", str(data.get("nonce", "")))):
        return None
    store = _used_nonces()
    with store["lock"]:
        seen = store["seen"]
        for key, exp in list(seen.items()):
            if exp < now_ms:
                del seen[key]
        if data["nonce"] in seen:
            return None
        seen[data["nonce"]] = data["exp"]
    clean = lambda v, n: str(v or "").strip()[:n]
    return {"staffId": str(data["staffId"]), "name": clean(data.get("name"), 30), "position": clean(data.get("position"), 20),
            "team": clean(data.get("team"), 30), "phone": clean(data.get("phone"), 20)}


def handle_login(secrets):
    """주소에 ticket이 있으면 검사해서 로그인 처리. 성공하면 True."""
    ticket = st.query_params.get("ticket")
    if not ticket:
        return False
    try:
        del st.query_params["ticket"]
    except Exception:
        pass
    staff = verify_ticket(ticket, str(secrets.get("RENT_HANDOFF_SECRET", "")))
    if not staff:
        st.session_state["crm_login_error"] = "CRM 확인증이 맞지 않거나 1분이 지났어요. CRM에서 다시 눌러 주세요."
        return False
    st.session_state.auth_ok = True
    st.session_state.crm_staff = staff
    st.session_state.contact_name = " ".join(x for x in (staff["name"], staff["position"]) if x)
    if staff["phone"]:
        from customer_v2 import format_phone
        st.session_state.contact_phone = format_phone(staff["phone"])
    saved = load_settings(secrets, staff["staffId"])
    if saved.get("section_order"):
        st.session_state.section_order = saved["section_order"]
    if isinstance(saved.get("visible_sections"), dict):
        st.session_state.pending_visible_sections = saved["visible_sections"]
    # 영업자가 직접 고친 담당자 표기(예: 관리자 → 팀장)·번호는 CRM 값보다 우선
    for key in ("contact_name", "contact_phone"):
        if isinstance(saved.get(key), str) and saved[key].strip():
            st.session_state[key] = saved[key]
    if st.session_state.get("contact_phone"):
        from customer_v2 import format_phone
        st.session_state.contact_phone = format_phone(st.session_state.contact_phone)
    st.session_state.crm_saved_settings = saved
    return True


def _connect(secrets):
    url = str(secrets.get("STAFF_DATABASE_URL", "") or secrets.get("NEON_DATABASE_URL", "") or "")
    if not url:
        return None
    from share_store import connect_database
    return connect_database(url)


def _ensure_table(conn):
    # 앱 계정(quote_app)은 표를 만들 권한이 없을 수 있어서, 없을 때만 만든다. 표는 관리자 계정으로 미리 만들어 둔다.
    if conn.execute("SELECT to_regclass('public.staff_settings')").fetchone()[0] is None:
        conn.execute("CREATE TABLE IF NOT EXISTS public.staff_settings (staff_id text PRIMARY KEY, payload jsonb NOT NULL, "
                     "updated_at timestamptz NOT NULL DEFAULT now())")


def load_settings(secrets, staff_id):
    try:
        conn = _connect(secrets)
        if conn is None:
            return {}
        with conn:
            _ensure_table(conn)
            row = conn.execute("SELECT payload FROM public.staff_settings WHERE staff_id = %s", (staff_id,)).fetchone()
        return row[0] if row and isinstance(row[0], dict) else {}
    except Exception:
        return {}


def save_settings(secrets, staff_id, payload):
    payload = {k: payload[k] for k in _SETTING_KEYS if k in payload}
    try:
        conn = _connect(secrets)
        if conn is None:
            return False
        with conn:
            _ensure_table(conn)
            conn.execute("INSERT INTO public.staff_settings (staff_id, payload, updated_at) VALUES (%s, %s::jsonb, now()) "
                         "ON CONFLICT (staff_id) DO UPDATE SET payload = EXCLUDED.payload, updated_at = now()",
                         (staff_id, json.dumps(payload, ensure_ascii=False)))
        return True
    except Exception:
        return False


def remember_layout(secrets, section_order, visible_sections):
    """로그인한 영업자의 순서·켜고 끈 항목·담당자 표기가 바뀌었을 때만 저장."""
    staff = st.session_state.get("crm_staff")
    if not staff:
        return
    payload = {"section_order": list(section_order or []), "visible_sections": dict(visible_sections or {}),
               "contact_name": str(st.session_state.get("contact_name") or ""),
               "contact_phone": str(st.session_state.get("contact_phone") or "")}
    if st.session_state.get("crm_saved_settings") == payload:
        return
    if save_settings(secrets, staff["staffId"], payload):
        st.session_state.crm_saved_settings = payload
