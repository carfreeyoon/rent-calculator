"""견적 해석·계산 공용 모듈 (Streamlit·Vercel 공용, streamlit 의존 없음).

app.py 의 auto_convert_quote / [BACKEND] 연산 로직 / make_share_url 과 같은 결과를 내야 한다.
"""
import re

DEFAULT_VISIBLE_SECTIONS = {
    "intro": True, "conditions": True, "common": True, "installment_condition": True,
    "summary": True, "summary_return": True, "summary_takeover": True, "rate_table": True,
    "compare": True, "compare_installment": True, "compare_rent": True, "compare_lease": False,
    "guide": True, "guide_installment": True, "guide_rent": True, "guide_lease": False, "outro": True,
}

DEFAULTS = {
    "car_name": "", "car_option": "-", "car_price": 0, "months": 60, "mileage": "2만Km",
    "rent_monthly_pay": 0, "rent_deposit": 0, "cc_text": "", "cc_raw_text": "", "fuel_text": "",
    "passenger_count": 0, "car_shape": "일반", "installment_resale_pct": 50, "rent_resale_pct": 58.0,
    "finance_mode": "rent", "lease_tax_included": False, "is_corporate": False,
    "installment_prepaid": 0, "installment_rate": 5.8, "insurance_annual": 1000000,
    "customer_name": "", "prepaid_incl_tax": False,
}


def _int(value, default=0):
    try:
        text = str(value if value is not None else "").replace(",", "").strip()
        return int(float(text)) if text else int(default)
    except Exception:
        return int(default)


def _float(value, default=0.0):
    try:
        text = str(value if value is not None else "").replace(",", "").replace("%", "").strip()
        return float(text) if text else float(default)
    except Exception:
        return float(default)


def norm_mileage(value):
    v = str(value or "").replace(" ", "")
    return re.sub(r"(?i)km$", "km", v) if v else v


def _clean_car_name(car_name):
    car_name = re.sub(r"\b20\d{2}년형\b", "", car_name)
    car_name = re.sub(r"디 올-뉴|디 올 뉴|더 뉴|올 뉴", "", car_name)
    car_name = re.sub(r"\([^)]*개별소비세[^)]*\)", "", car_name)
    car_name = re.sub(r"\([A-Z0-9 ]*(?:F/L|FL)[A-Z0-9 /]*\)", "", car_name)
    return re.sub(r"\s+", " ", car_name).strip()


def _cc_bucket(cc_num, fuel):
    if fuel in ["전기", "수소"]:
        return "전기차"
    for limit, name in [(1000, "1000CC이하"), (1600, "1600CC이하"), (2000, "2000CC이하"), (2500, "2500CC이하"), (3000, "3000CC이하")]:
        if cc_num and cc_num <= limit:
            return name
    return "3000CC초과" if cc_num else ""


def _car_shape(cc_num, fuel, car_name):
    if fuel in ["전기", "수소"]:
        return fuel
    if 0 < cc_num <= 1000:
        return "경차"
    if "하이브리드" in car_name or fuel == "휘발유/전기":
        return "하이브리드"
    return "일반"


def is_upercent_quote(text):
    t = re.sub(r"\s+", "", str(text or ""))
    return "선택금융사견적" in t and "총차량가" in t and "월납입금" in t


def parse_upercent_quote(raw_text):
    """업퍼센트 견적서 화면 텍스트(복사) → 견적 필드. 카트너와 같은 칸에 붙여넣어도 알아서 구분한다.
    한 장에 조건 하나(견적1, 견적2 …). 배기량은 적혀 있지 않아 차명의 '1.6' 같은 숫자로 채운다."""
    text = str(raw_text or "").replace("\r\n", "\n").replace("\r", "\n")
    lines = [l.strip() for l in text.split("\n") if l.strip()]

    def after(label):
        key = re.sub(r"\s+", "", label)
        for i, l in enumerate(lines):
            if re.sub(r"\s+", "", l) == key and i + 1 < len(lines):
                return lines[i + 1]
        return ""

    def money(v):
        m = re.search(r"([0-9][0-9,]*)\s*원", v or "")
        return _int(m.group(1)) if m else 0

    # 차명: '차량 이미지는…' 다음 줄부터 '외장 / 내장' 앞까지 (모델 줄 + 연식·트림 줄)
    start = next((i + 1 for i, l in enumerate(lines) if l.startswith("차량 이미지")), None)
    end = next((i for i, l in enumerate(lines) if re.sub(r"\s+", "", l) == "외장/내장"), None)
    if start is None and end is not None:
        start = max(0, end - 2)
    name_lines = lines[start:end] if start is not None and end is not None else []
    raw_name = " ".join(name_lines)
    car_name = _clean_car_name(raw_name)

    # 선택 품목 표가 있으면 옵션별 금액까지, 없으면 '선택 옵션' 줄
    options = []
    for l in lines:
        m = re.match(r"(.+?)\s*[—–-]+\s*([0-9][0-9,]*)원$", l)
        if m and not l.startswith("구분"):
            options.append(f"{m.group(1).strip()}({m.group(2)})")
    if not options:
        ov = after("선택 옵션")
        if ov and "없음" not in ov:
            options = [ov]

    finance_line = after("선택 금융사 견적")  # 예) NH농협캐피탈 · 장기렌트
    fparts = [p.strip() for p in finance_line.split("·")]
    company = fparts[0] if fparts else ""
    product = fparts[1] if len(fparts) > 1 else ""
    head = lines[0] if lines else ""
    is_lease = "리스" in product or ("리스" in head and "렌트" not in head)

    months = _int(re.sub(r"[^0-9]", "", after("계약기간")), 60)
    km = _int(re.sub(r"[^0-9]", "", after("약정거리")), 20000)
    man = km / 10000
    mileage = (f"{man:g}만Km") if km else "2만Km"
    prepaid = money(after("선납금 (차량가 기준)"))
    rm = re.search(r"([0-9.]+)\s*%", after("잔존가치 (인수)"))
    resale = _float(rm.group(1), 58.0) if rm else 58.0
    monthly = money(after("월 납입금"))
    price = money(after("총 차량가")) or money(after("기본 차량가"))
    tax_line = after("자동차세")
    lease_tax_included = ("포함" in tax_line and "미포함" not in tax_line and "불포함" not in tax_line) if tax_line else False

    trim = raw_name
    if re.search(r"전기|\bEV\b|일렉트릭", trim):
        fuel = "전기"
    elif "수소" in trim:
        fuel = "수소"
    elif "하이브리드" in trim:
        fuel = "휘발유/전기"
    elif re.search(r"디젤|경유", trim):
        fuel = "경유"
    elif "LPG" in trim.upper() or "LPi" in trim:
        fuel = "LPG"
    else:
        fuel = "휘발유"
    cm = re.search(r"(?<![0-9.])([1-6]\.[0-9])(?![0-9])", trim)
    cc_num = 0 if fuel in ["전기", "수소"] else (int(round(float(cm.group(1)) * 1000)) - 2 if cm else 0)
    pm = re.search(r"([0-9]+)\s*인승", raw_name)

    return {
        "car_name": car_name, "car_option": " / ".join(options) or "-", "car_price": price,
        "installment_car_price": price, "finance_car_price": price,
        "months": months, "mileage": mileage, "rent_monthly_pay": monthly, "rent_deposit": prepaid,
        "rent_resale_pct": resale, "cc_text": _cc_bucket(cc_num, fuel), "cc_raw_text": f"{cc_num}cc" if cc_num else "",
        "fuel_text": fuel, "passenger_count": int(pm.group(1)) if pm else 0, "car_shape": _car_shape(cc_num, fuel, car_name),
        "finance_mode": "lease" if is_lease else "rent", "lease_tax_included": bool(is_lease and lease_tax_included),
        "finance_company": company, "quote_source": "upercent",
    }


def parse_quote(raw_text):
    """카트너 견적 원문 → 견적 필드. 못 읽으면 None. 업퍼센트 견적서 텍스트면 업퍼센트 규칙으로 읽는다."""
    if not raw_text:
        return None
    if is_upercent_quote(raw_text):
        return parse_upercent_quote(raw_text)
    text = str(raw_text).replace("\r\n", "\n").replace("\r", "\n")
    compact_text = re.sub(r"\s+", "", text)
    if not any(key in compact_text for key in ["최종차량가격", "총차량가격", "차량가격"]):
        return None
    lines_clean = [line.strip() for line in text.split("\n") if line.strip()]

    def only_num(v):
        return "".join(re.findall(r"\d+", str(v or "")))

    def money_after_labels(labels):
        for label in labels:
            m = re.search(re.escape(label) + r"\s*([0-9][0-9,]*)\s*원", text)
            if m:
                return only_num(m.group(1))
        return ""

    def percent_after_labels(labels):
        for label in labels:
            m = re.search(re.escape(label) + r"\s*([0-9.]+)\s*%", text)
            if m:
                return m.group(1)
        return ""

    def money_after_percent_label(labels):
        for label in labels:
            m = re.search(re.escape(label) + r"\s*[0-9.]+\s*%\s*([0-9][0-9,]*)\s*원", text)
            if m:
                return only_num(m.group(1))
            m = re.search(re.escape(label) + r"\s*([0-9][0-9,]*)\s*원", text)
            if m:
                return only_num(m.group(1))
        return "0"

    def find_value_after_exact_label(label):
        for i, line in enumerate(lines_clean):
            if line == label and i + 1 < len(lines_clean):
                return lines_clean[i + 1].strip()
            if line.startswith(label) and line != label:
                value = line.replace(label, "", 1).strip()
                if value:
                    return value
        return ""

    car_name = find_value_after_exact_label("차종")
    if not car_name:
        for i, line in enumerate(lines_clean):
            if "차종" == line.replace("\t", "").strip() and i + 1 < len(lines_clean):
                car_name = lines_clean[i + 1].strip()
                break
    car_name = re.sub(r"\b20\d{2}년형\b", "", car_name)
    car_name = re.sub(r"디 올-뉴|디 올 뉴|더 뉴|올 뉴", "", car_name)
    car_name = re.sub(r"\([^)]*개별소비세[^)]*\)", "", car_name)
    car_name = re.sub(r"\([A-Z0-9 ]*(?:F/L|FL)[A-Z0-9 /]*\)", "", car_name)
    car_name = re.sub(r"\s+", " ", car_name).strip()

    option_val = ""
    if "옵션가격0원" not in compact_text:
        option_lines, in_option = [], False
        stops = {"색상", "외장", "내장", "총차량가격", "최종차량가격", "차량가격", "기간"}
        for line in lines_clean:
            if line == "옵션":
                in_option = True
                continue
            if in_option:
                if line.startswith("옵션가격") or line in stops or any(line.startswith(s) for s in ["총차량가격", "최종차량가격", "차량가격"]):
                    break
                cleaned = re.sub(r"\(([0-9,]+)원\)", r"(\1)", line).strip()
                if cleaned and cleaned not in ["없음", "-", "0원"]:
                    option_lines.append(cleaned)
        option_val = " / ".join(v for v in option_lines if v)

    car_price = money_after_labels(["최종차량가격", "총차량가격", "차량가격"])
    m = re.search(r"기간\s*([0-9]+)\s*개월", text)
    months = only_num(m.group(1)) if m else ""
    mm = re.search(r"약정거리\s*([0-9.]+\s*만)\s*km", text, re.IGNORECASE)
    mileage = mm.group(1).replace(" ", "") + "Km" if mm else ""
    monthly = money_after_labels(["월 납입금", "월납입금", "월납입", "월 렌트료", "월리스료", "월 리스료"])
    prepaid = money_after_percent_label(["선수금", "선납금"])
    resale = percent_after_labels(["잔존가치(인수)", "잔존가치", "잔존(렌트)", "잔존"])

    fuel_line = next((line for line in lines_clean if "출시" in line and "·" in line), "")
    parts = [p.strip() for p in fuel_line.split("·")]
    fuel = parts[1].strip() if len(parts) >= 2 else ""
    ccm = re.search(r"([0-9,]+)\s*cc", fuel_line, re.IGNORECASE)
    cc_num = int(only_num(ccm.group(1))) if ccm else 0
    cc_raw = ccm.group(1).replace(",", "") + "cc" if ccm else ""
    pm = re.search(r"([0-9]+)\s*인승", car_name)
    passenger = int(pm.group(1)) if pm else 0

    if fuel in ["전기", "수소"]:
        cc_text = "전기차"
    elif cc_num and cc_num <= 1000:
        cc_text = "1000CC이하"
    elif cc_num and cc_num <= 1600:
        cc_text = "1600CC이하"
    elif cc_num and cc_num <= 2000:
        cc_text = "2000CC이하"
    elif cc_num and cc_num <= 2500:
        cc_text = "2500CC이하"
    elif cc_num and cc_num <= 3000:
        cc_text = "3000CC이하"
    elif cc_num:
        cc_text = "3000CC초과"
    else:
        cc_text = ""

    if fuel == "전기":
        shape = "전기"
    elif fuel == "수소":
        shape = "수소"
    elif 0 < cc_num <= 1000:
        shape = "경차"
    elif "하이브리드" in car_name or fuel == "휘발유/전기":
        shape = "하이브리드"
    else:
        shape = "일반"

    price = _int(car_price)
    return {
        "car_name": car_name, "car_option": option_val or "-", "car_price": price,
        "installment_car_price": price, "finance_car_price": price,
        "months": _int(months, 60), "mileage": mileage.replace(" ", "") or "2만Km",
        "rent_monthly_pay": _int(monthly), "rent_deposit": _int(prepaid),
        "rent_resale_pct": _float(resale, 58.0), "cc_text": cc_text.replace(" ", ""),
        "cc_raw_text": cc_raw.replace(" ", ""), "fuel_text": fuel.replace(" ", ""),
        "passenger_count": passenger, "car_shape": shape,
    }


def normalize_visible_sections(data=None, keep_intro=False):
    sections = DEFAULT_VISIBLE_SECTIONS.copy()
    if isinstance(data, dict):
        for key in sections:
            if key in data:
                sections[key] = bool(data.get(key))
    if not sections.get("conditions", True):
        sections["common"] = sections["installment_condition"] = False
    if not sections.get("summary", True):
        sections["summary_return"] = sections["summary_takeover"] = False
    if not sections.get("compare", True):
        sections["compare_installment"] = sections["compare_rent"] = sections["compare_lease"] = False
    elif len([k for k in ["compare_installment", "compare_rent", "compare_lease"] if sections.get(k)]) < 2:
        sections["compare_installment"] = sections["compare_rent"] = True
        sections["compare_lease"] = False
    if not sections.get("guide", True):
        sections["guide_installment"] = sections["guide_rent"] = sections["guide_lease"] = False
    if not keep_intro:
        sections["intro"] = True
    sections["outro"] = True
    return sections


def registration_tax(price, passenger_count, car_shape):
    van = passenger_count >= 9
    light = "경차" in car_shape
    green = "전기" in car_shape or "수소" in car_shape
    if van and green:
        raw = price * 0.05 - 1400000
    elif van:
        raw = price * 0.05
    elif light:
        raw = price * 0.04 - 750000
    elif green:
        raw = price * 0.07 - 1400000
    else:
        raw = price * 0.07
    return max(0, int(raw))


def annual_car_tax(cc_text, cc_raw="", fuel=""):
    """연 자동차세(교육세 포함). 배기량 숫자가 있으면 숫자로, 없으면 구간 이름으로 찾는다.
    예전엔 '1598'처럼 숫자만 오면 어느 구간에도 안 걸려 전기차 세액(13만)으로 잡혔다."""
    fuel = str(fuel or "")
    ev_only = any(k in fuel for k in ("전기", "수소")) and not any(g in fuel for g in ("휘발유", "가솔린", "경유", "디젤", "LPG", "LPi", "하이브리드"))
    if "전기차" in str(cc_text or "") or ev_only:
        return 130000
    num = 0
    for src in (cc_raw, cc_text):
        m = re.search(r"([0-9][0-9,]{2,})", str(src or ""))
        if m:
            n = int(m.group(1).replace(",", ""))
            if 500 <= n <= 9000 and not re.search(r"CC(이하|초과)", str(src), re.IGNORECASE):
                num = n
                break
    if num:
        for limit, tax in ((1000, 104000), (1600, 291200), (2000, 520000), (2500, 650000), (3000, 780000)):
            if num <= limit:
                return tax
        return num * 260
    text = str(cc_text or "")
    if "초과" in text:
        return 780000
    for key, value in (("1000", 104000), ("1600", 291200), ("2000", 520000), ("2500", 650000), ("3000", 780000)):
        if key in text:
            return value
    return 130000


def compute(payload):
    """저장 payload(=공유 데이터) → 고객 화면 값. app.py 연산 로직과 같은 식."""
    q = {**DEFAULTS, **(payload or {})}
    car_price = _int(q["car_price"])
    installment_car_price = _int(q.get("installment_car_price") or car_price) or car_price
    finance_car_price = _int(q.get("finance_car_price") or car_price) or car_price
    months = max(1, _int(q["months"], 60))
    passenger = _int(q["passenger_count"])
    shape = str(q["car_shape"] or "일반")
    prepaid = _int(q["installment_prepaid"])
    rate = _float(q["installment_rate"], 5.8)
    insurance = _int(q["insurance_annual"], 1000000)
    resale = _float(q["installment_resale_pct"], 50)
    rent_resale = _float(q["rent_resale_pct"], 58)

    reg_tax = registration_tax(installment_car_price, passenger, shape)
    tax_annual = annual_car_tax(str(q["cc_text"] or ""), q.get("cc_raw_text") or "", q.get("fuel_text") or "")
    # 영업자가 '취등록세 포함해서 입력'을 켜면, 입력한 선납금에서 취등록세를 뺀 금액만 차값에 들어간다
    prepaid_input = prepaid
    prepaid_incl_tax = bool(q.get("prepaid_incl_tax"))
    if prepaid_incl_tax:
        prepaid = max(0, prepaid - reg_tax)
    loan = installment_car_price - prepaid
    r = rate / 100 / 12
    inst_monthly_pay = int(loan / months)
    equal_pay = loan * (r * (1 + r) ** months) / ((1 + r) ** months - 1) if r > 0 else loan / months
    installment_interest = int(equal_pay * months - loan)
    total_ins = int(insurance / 12 * months)
    total_tax = int(tax_annual / 12 * months)
    corp = 0.9 if (q["is_corporate"] and shape != "경차" and passenger < 9) else 1.0
    car_sell_value = int(installment_car_price * (resale / 100) * corp)
    rent_takeover_price = int(finance_car_price * (rent_resale / 100))
    rent_takeover_tax = registration_tax(rent_takeover_price, passenger, shape)

    return {
        "is_corporate": bool(q["is_corporate"]), "insurance_annual": insurance,
        "fuel_text": q["fuel_text"], "cc_raw_text": q["cc_raw_text"],
        "customer_name": str(q.get("customer_name") or "").strip(),
        "car_name": q["car_name"], "car_option": q["car_option"],
        "car_price": car_price, "installment_car_price": installment_car_price,
        "finance_car_price": finance_car_price, "months": months, "mileage": q["mileage"],
        "rent_monthly_pay": _int(q["rent_monthly_pay"]), "rent_deposit": _int(q["rent_deposit"]),
        "finance_mode": q["finance_mode"] if q["finance_mode"] in ("rent", "lease") else "rent",
        "lease_tax_included": bool(q["lease_tax_included"]),
        "installment_prepaid": prepaid, "prepaid_input": prepaid_input, "prepaid_incl_tax": prepaid_incl_tax,
        "inst_monthly_pay": inst_monthly_pay,
        "installment_interest": installment_interest, "reg_tax": reg_tax,
        "total_tax": total_tax, "total_ins": total_ins, "car_sell_value": car_sell_value,
        "rent_takeover_price": rent_takeover_price, "rent_takeover_tax": rent_takeover_tax,
        "installment_rate": rate, "installment_resale_pct": resale, "rent_resale_pct": rent_resale,
        "passenger_count": passenger, "car_shape": shape,
        "visible_sections": normalize_visible_sections(q.get("visible_sections"), keep_intro=True),
    }


SHARE_KEYS = ["section_order", "contact_name", "contact_phone", "catalog_url", "customer_name", "finance_mode",
              "lease_tax_included", "car_name", "car_option", "car_price", "installment_car_price", "finance_car_price",
              "months", "mileage", "rent_monthly_pay", "rent_deposit", "cc_text", "cc_raw_text", "fuel_text",
              "passenger_count", "car_shape", "installment_resale_pct", "insurance_annual", "installment_rate",
              "installment_prepaid", "prepaid_incl_tax", "is_corporate", "rent_resale_pct", "visible_sections", "view_mode"]


def share_payload(payload):
    """공유 링크에 저장할 값만 골라 정리 (app.py make_share_url 과 같은 키 + view_mode)."""
    q = {**DEFAULTS, **(payload or {})}
    out = {k: q[k] for k in SHARE_KEYS if k in q}
    out["visible_sections"] = normalize_visible_sections(q.get("visible_sections"), keep_intro=True)
    return out


def default_insurance(price, car_name):
    """customer_v2.default_insurance 와 같은 기준 (국산 1.5%, 수입 2.3%)."""
    from customer_v2 import default_insurance as _di
    return _di(price, car_name)
