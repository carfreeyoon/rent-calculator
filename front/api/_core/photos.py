"""견적서 프로그램의 대표 사진 (/api/rent-photos). 못 찾으면 None."""
import json, os, time, urllib.parse, urllib.request

_cache = {}


def vehicle_photo(car_name):
    key = os.environ.get("RENT_PHOTO_KEY", "")
    name = str(car_name or "").strip()
    if len(key) < 32 or not name:
        return None
    hit = _cache.get(name)
    if hit and hit[0] > time.time():
        return hit[1]
    base = os.environ.get("PROPOSAL_BASE_URL", "https://carfreeoh-proposal.vercel.app").rstrip("/")
    url = base + "/api/rent-photos?" + urllib.parse.urlencode({"model": name, "trim": ""})
    req = urllib.request.Request(url, headers={"x-rent-key": key, "accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=8) as res:
            data = json.loads(res.read().decode("utf-8"))
    except Exception:
        return None
    hero = data.get("hero")
    if not (isinstance(hero, str) and hero.startswith("data:image/")):
        return None
    _cache[name] = (time.time() + 3600, hero)
    return hero
