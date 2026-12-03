"""견적서 프로그램(carfreeoh-proposal)이 검수해 둔 차량 사진을 가져온다.

- 서버끼리만 쓰는 키(RENT_PHOTO_KEY)로 /api/rent-photos 를 부른다.
- 못 찾거나 키가 없으면 None. 사진 없이도 화면·PDF가 그대로 나오게 하는 게 기본이다.
"""
import json
import urllib.parse
import urllib.request

import streamlit as st

DEFAULT_BASE = "https://carfreeoh-proposal.vercel.app"


def _secret(name, default=""):
    try:
        return str(st.secrets.get(name, default) or default)
    except Exception:
        return default


class _Miss(Exception):
    pass


# 찾은 사진만 기억한다(못 찾은 결과는 기억하지 않아 사진이 새로 생기면 바로 반영)
@st.cache_data(ttl=3600, show_spinner=False)
def _fetch(base, key, model, trim):
    url = f"{base.rstrip('/')}/api/rent-photos?" + urllib.parse.urlencode({"model": model, "trim": trim})
    req = urllib.request.Request(url, headers={"x-rent-key": key, "accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=6) as res:
            if res.status != 200:
                raise _Miss()
            data = json.loads(res.read().decode("utf-8"))
    except Exception:
        raise _Miss()
    hero = data.get("hero")
    if not (isinstance(hero, str) and hero.startswith("data:image/")):
        hero = None
    gallery = [g for g in (data.get("gallery") or []) if isinstance(g, str) and g.startswith("data:image/")][:3]
    if not hero and not gallery:
        raise _Miss()
    return {"hero": hero, "gallery": gallery, "model": data.get("model") or {}}


def vehicle_photos(car_name, trim=""):
    """{'hero': data-uri|None, 'gallery': [data-uri...], 'model': {...}} 또는 None"""
    key = _secret("RENT_PHOTO_KEY")
    name = str(car_name or "").strip()
    if len(key) < 32 or not name:
        return None
    try:
        return _fetch(_secret("PROPOSAL_BASE_URL", DEFAULT_BASE), key, name, str(trim or ""))
    except _Miss:
        return None
