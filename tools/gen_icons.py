import pathlib
from playwright.sync_api import sync_playwright
from PIL import Image

root = pathlib.Path(__file__).resolve().parents[1]
icons = root / "icons"

def render(svg_path, out_path, size=512):
    svg = svg_path.read_text()
    html = f"""<!doctype html><html><head><style>
    html,body{{margin:0;padding:0;background:#FAF8F3}} svg{{display:block;width:{size}px;height:{size}px}}
    </style></head><body>{svg}</body></html>"""
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox"])
        pg = b.new_page(viewport={"width": size, "height": size}, device_scale_factor=1)
        pg.set_content(html, wait_until="load")
        pg.wait_for_timeout(150)
        pg.screenshot(path=str(out_path), clip={"x": 0, "y": 0, "width": size, "height": size})
        b.close()
    print("wrote", out_path)

render(icons / "icon.svg", icons / "icon-512.png", 512)
render(icons / "icon-maskable.svg", icons / "icon-maskable-512.png", 512)
Image.open(icons / "icon-512.png").resize((192, 192), Image.LANCZOS).save(icons / "icon-192.png")
Image.open(icons / "icon-512.png").resize((180, 180), Image.LANCZOS).save(icons / "apple-touch-icon.png")
print("done")
