"""Render each shop product drawing as a PNG (assets/img/products/<id>.png) for Google product data
and link previews. Run locally after changing the catalogue: python3 _src/render_products.py (needs Playwright)."""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
from shop_art import art
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src = open(os.path.join(ROOT, "assets/js/catalog.js"), encoding="utf-8").read()
prods = json.loads(re.search(r"window\.CHD_PRODUCTS=(\[.*?\]);\n", src, re.S).group(1))
out = os.path.join(ROOT, "assets/img/products"); os.makedirs(out, exist_ok=True)
CSS = """body{margin:0;background:#F2F2F2}.box{width:800px;height:800px;display:flex;align-items:center;justify-content:center}
svg{width:640px;height:640px}.part .f{fill:var(--pc);stroke:#0A0A0A;stroke-width:2.4;stroke-linejoin:round}
.part .d{fill:none;stroke:var(--pd);stroke-width:2;stroke-linecap:round;stroke-linejoin:round}.part .d.thick{stroke:#0A0A0A;stroke-width:5}
.part .belt{fill:#0A0A0A}.part .hole{fill:#F2F2F2;stroke:#0A0A0A;stroke-width:2.4}"""
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={"width": 800, "height": 800})
    for pr in prods:
        pg.set_content(f'<html><head><style>{CSS}</style></head><body><div class="box">{art(pr["drawing"], pr["colours"][0])}</div></body></html>')
        pg.screenshot(path=os.path.join(out, pr["id"] + ".png"))
    b.close()
print(len(prods), "product images in", out)
