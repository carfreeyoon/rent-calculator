"""스트림릿 영업자 화면을 그대로 떠 둔 스냅샷으로 버셀 영업자 화면(/editor)을 만든다.

입력: tools/editor_shell/snapshot/ (스트림릿 화면 DOM·CSS를 떠 둔 것)
출력: front/public/editor/ (index.html, st.css, img/, fonts/, sorter.html)

화면 모양은 스냅샷 그대로 두고, 값과 동작은 editor.js 가 붙인다.
"""
import base64
import hashlib
import re
import shutil
from pathlib import Path

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[2]
SNAP = Path(__file__).resolve().parent / "snapshot"
OUT = ROOT / "front" / "public" / "editor"

CHEVRON_RIGHT = ('<svg viewBox="0 0 24 24" width="1em" height="1em" fill="currentColor" aria-hidden="true">'
                 '<path d="M10 6 8.59 7.41 13.17 12l-4.58 4.59L10 18l6-6z"/></svg>')
DOUBLE_LEFT = ('<svg viewBox="0 0 24 24" width="1em" height="1em" fill="currentColor" aria-hidden="true">'
               '<path d="M17.59 18 19 16.59 14.42 12 19 7.41 17.59 6l-6 6z"/><path d="M11 18l1.41-1.41L7.83 12l4.58-4.59L11 6l-6 6z"/></svg>')
ICONS = {"keyboard_arrow_right": CHEVRON_RIGHT, "keyboard_double_arrow_left": DOUBLE_LEFT}

DATA_URI = re.compile(r"data:image/(png|jpeg|jpg|webp|svg\+xml|gif);base64,([A-Za-z0-9+/=]+)")


def extract_images(text, img_dir):
    def repl(m):
        kind, data = m.group(1), m.group(2)
        if len(data) < 3000:
            return m.group(0)
        ext = {"svg+xml": "svg", "jpeg": "jpg"}.get(kind, kind)
        raw = base64.b64decode(data)
        name = hashlib.sha1(raw).hexdigest()[:12] + "." + ext
        (img_dir / name).write_bytes(raw)
        return f"/editor/img/{name}"
    return DATA_URI.sub(repl, text)


def build_css():
    css = (SNAP / "head_all.css").read_text()
    # 폰트: Source Sans 만 쓴다(한글은 시스템 글꼴). 아이콘 글꼴·수식 글꼴은 빼고 SVG로 바꾼다.
    blocks = re.split(r"(?=@font-face)", css)
    keep = []
    for block in blocks:
        if block.startswith("@font-face"):
            end = block.index("}") + 1
            face, rest = block[:end], block[end:]
            if "SourceSansVF" in face:
                face = re.sub(r'url\("\.\./media/(SourceSansVF-[^"]+)"\)', r'url("/editor/fonts/\1")', face)
                keep.append(face)
            keep.append(rest)
        else:
            keep.append(block)
    css = "".join(keep)
    return css


def scrub(soup):
    """영업자·고객 값은 비운다. 값은 editor.js 가 채운다."""
    for sel in ["header[data-testid=stHeader]", "[data-testid=stToolbar]", "[data-testid=stDecoration]",
                "[data-testid=stStatusWidget]", "[data-testid=stAppDeployButton]", "a[href='#stMain']",
                ".st-key-ed-legacy-tables", "[data-testid=stAppIframeResizerAnchor]"]:
        for el in soup.select(sel):
            el.decompose()
    for el in soup.select("[data-testid=stIconMaterial]"):
        svg = ICONS.get(el.get_text(strip=True))
        if svg:
            el.clear()
            el.append(BeautifulSoup(svg, "html.parser"))
    for key in ["customer_name", "contact_name", "contact_phone", "catalog_url", "quick_rent_monthly_pay",
                "quick_rent_resale_pct", "quick_months", "quick_mileage", "quick_prepayment_value",
                "quick_installment_car_price", "quick_finance_car_price"]:
        for inp in soup.select(f".st-key-{key} input"):
            inp["value"] = ""
    for ta in soup.select("textarea"):
        ta.string = ""
        if ta.has_attr("value"):
            del ta["value"]
    for el in soup.select("[data-focused],[data-hovered],[data-focus-visible]"):
        for a in ("data-focused", "data-hovered", "data-focus-visible"):
            if el.has_attr(a):
                del el[a]
    for el in soup.select("[aria-describedby]"):
        del el["aria-describedby"]


def place_frames(soup):
    for f in soup.select(".snap-iframe"):
        title = f.get("data-title")
        if title == "app.section_sorter":
            frame = soup.new_tag("iframe", id="sorter", src="/editor/sorter.html", title="고객 화면 구성",
                                 attrs={"class": "stIFrame", "height": "569", "scrolling": "no"})
            frame["style"] = "color-scheme:normal;width:100%;border:0;display:block;height:569px"
            f.replace_with(frame)
        elif f.find_parent(class_="st-key-customer-preview"):
            frame = soup.new_tag("iframe", id="pv", title="고객 모바일 미리보기", attrs={"class": "stIFrame", "height": "850"})
            frame["style"] = "color-scheme:normal;width:100%;border:0;display:block;height:850px"
            f.replace_with(frame)
        else:
            # 높이 0짜리 스크립트 칸(테마·크롬 정리) → 칸째로 뺀다
            box = f.find_parent(attrs={"data-testid": "stElementContainer"})
            (box or f).decompose()


def fragment(name, sel=None):
    soup = BeautifulSoup((SNAP / f"{name}.html").read_text(), "html.parser")
    scrub(soup)
    el = soup.select_one(sel) if sel else soup
    return str(el)


def main():
    if OUT.exists():
        for p in ["fonts"]:
            shutil.rmtree(OUT / p, ignore_errors=True)
    (OUT / "img").mkdir(parents=True, exist_ok=True)
    (OUT / "fonts").mkdir(parents=True, exist_ok=True)
    for font in SNAP.glob("SourceSansVF-*.woff2"):
        shutil.copy(font, OUT / "fonts" / font.name)

    css = extract_images(build_css(), OUT / "img")
    (OUT / "st.css").write_text(css)

    body = BeautifulSoup((SNAP / "body_quote.html").read_text(), "html.parser")
    scrub(body)
    place_frames(body)
    inner = extract_images(body.body.decode_contents() if body.body else str(body), OUT / "img")
    body_tag = body.body
    body_attrs = " ".join(f'{k}="{" ".join(v) if isinstance(v, list) else v}"' for k, v in (body_tag.attrs if body_tag else {}).items())

    templates = {
        "t-corp-on": fragment("corp_on", "[data-testid=stCheckbox]"),
        "t-lease-tax": fragment("cond_lease", ".st-key-lease_tax_included"),
        "t-side-saved": fragment("side_saved", ".st-key-ed-send-side"),
        "t-side-pdf": fragment("side_pdf", ".st-key-ed-send-side"),
        "t-dlg-guide": fragment("dlg_guide"),
        "t-dlg-pdf": fragment("dlg_pdf"),
        "t-dlg-img": fragment("dlg_img"),
        "t-expander-open": fragment("expander_open"),
        "t-select-pop": fragment("select_popover"),
        "t-tooltip": fragment("tooltip"),
    }
    tpl_html = "".join(f'<template id="{k}">{extract_images(v, OUT / "img")}</template>' for k, v in templates.items())

    page = f"""<!doctype html>
<html lang="ko"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, shrink-to-fit=no">
<title>카프리오 비교 계산기</title>
<link rel="icon" href="/editor/favicon-compare.png">
<script>try{{if(localStorage.getItem('caprioTheme')==='dark'){{document.documentElement.classList.add('caprio-dark')}}else{{document.documentElement.classList.add('caprio-light')}}}}catch(e){{}}</script>
<link rel="stylesheet" href="/editor/st.css">
<link rel="stylesheet" href="/editor/editor.css">
</head>
<body {body_attrs}>
{inner}
{tpl_html}
<script src="/editor/editor.js" defer></script>
</body></html>
"""
    (OUT / "index.html").write_text(page)
    shutil.copy(ROOT / "section_sorter" / "index.html", OUT / "sorter.html")
    print("index.html", len(page), "st.css", len(css), "imgs", len(list((OUT / "img").iterdir())))


if __name__ == "__main__":
    main()
