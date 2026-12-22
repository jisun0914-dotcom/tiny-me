#!/usr/bin/env python3
"""습관나무 브랜드 이미지 생성 (v20261222-44).

지선님 확정 공식 대표 이미지 `/workspace/downloads/habit-tree-3d-sample.png`
(세이지 양모 펠트 나무 + 크림 골드 펠트 꽃 + 산호빛 펠트 열매) 하나로:
  - icons/icon-512.png · icon-192.png · apple-touch-icon.png
  - icons/icon-maskable-512.png (안전 영역 80% 안에 나무)
  - icons/icon.svg · icon-maskable.svg (PNG 임베드 — 파비콘 호환)
  - assets/trees/logo.webp (상단 미니 로고, 투명 배경)
  - og-image.png (1200×630 링크 미리보기 카드)
를 만든다.

실행: python3 tools/gen_icons.py
"""
import base64
import io
import math
import pathlib

from PIL import Image, ImageDraw, ImageFont
import numpy as np

from gen_trees import matte_cutout, trim_alpha, resize_rgba

ROOT = pathlib.Path(__file__).resolve().parents[1]
WORKSPACE = ROOT.parent
RAW = WORKSPACE / "downloads" / "habit-tree-3d"
SAMPLE = WORKSPACE / "downloads" / "habit-tree-3d-sample.png"
ICONS = ROOT / "icons"
TREES = ROOT / "assets" / "trees"
SANS = "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf"
SERIF = "/usr/share/fonts/pickle-hwp/NotoSerifCJKkr-Regular.ttf"
CREAM_TOP = (253, 251, 246)
CREAM_BOTTOM = (243, 239, 228)


def cream_bg(w, h):
    """아이보리 크림 세로 그라데이션 + 가운데 위쪽 은은한 빛."""
    y = np.linspace(0, 1, h)[:, None]
    top = np.array(CREAM_TOP, np.float32)
    bot = np.array(CREAM_BOTTOM, np.float32)
    col = top * (1 - y) + bot * y                       # (h,3)
    img = np.repeat(col[:, None, :], w, axis=1)         # (h,w,3)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.sqrt(((xx - w * 0.5) / (w * 0.62)) ** 2 + ((yy - h * 0.30) / (h * 0.62)) ** 2)
    glow = np.clip(1 - d, 0, 1)[..., None] ** 1.6
    img = img + glow * np.array([5.0, 5.0, 5.0], np.float32)
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGB").convert("RGBA")


def place_center(canvas, rgba, cx, cy, height):
    """rgba 를 height 높이로 비율 유지 리샘플해서 (cx, cy) 중심에 알파 합성."""
    h, w = rgba.shape[:2]
    nh = int(round(height))
    nw = max(1, int(round(w * nh / float(h))))
    sp = Image.fromarray(rgba, "RGBA").resize((nw, nh), Image.LANCZOS)
    canvas.alpha_composite(sp, (int(round(cx - nw / 2)), int(round(cy - nh / 2))))


def png_b64(img, size):
    buf = io.BytesIO()
    img.resize((size, size), Image.LANCZOS).save(buf, "PNG", optimize=True)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def main():
    ICONS.mkdir(parents=True, exist_ok=True)
    TREES.mkdir(parents=True, exist_ok=True)

    # 1) 공식 대표 이미지 누끼
    official = matte_cutout(SAMPLE, 15, 44)
    Image.fromarray(official, "RGBA").save(RAW / "sample-cut.png")
    official_trim = trim_alpha(official, pad=6)
    oh, ow = official_trim.shape[:2]
    print("official", ow, "x", oh)

    # 2) 상단 미니 로고 (투명 WebP)
    logo = resize_rgba(official_trim, 120)
    Image.fromarray(logo, "RGBA").save(TREES / "logo.webp", "WEBP", quality=90, method=6)
    print("logo.webp", logo.shape[1], "x", logo.shape[0], (TREES / "logo.webp").stat().st_size, "bytes")

    # 3) 앱 아이콘 512 (크림 배경 + 공식 3D 펠트 나무)
    icon = cream_bg(512, 512)
    place_center(icon, official_trim, 256, 268, 420)
    icon_rgb = icon.convert("RGB")
    icon_rgb.save(ICONS / "icon-512.png", optimize=True)
    icon_rgb.resize((192, 192), Image.LANCZOS).save(ICONS / "icon-192.png", optimize=True)
    icon_rgb.resize((180, 180), Image.LANCZOS).save(ICONS / "apple-touch-icon.png", optimize=True)
    # 파비콘용 32px 도 추가(작은 탭에서도 나무 실루엣이 또렷하도록)
    icon_rgb.resize((64, 64), Image.LANCZOS).save(ICONS / "favicon-64.png", optimize=True)

    # 4) 마스커블 512 (안전 영역 80% 원 안에 나무가 들어오게)
    maskable = cream_bg(512, 512)
    place_center(maskable, official_trim, 256, 256, 330)
    maskable_rgb = maskable.convert("RGB")
    maskable_rgb.save(ICONS / "icon-maskable-512.png", optimize=True)

    # 5) SVG 래퍼 (192 PNG 임베드 — 예전 경로/sw 캐시 호환)
    b64 = png_b64(icon_rgb, 192)
    (ICONS / "icon.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" role="img" aria-label="습관나무">'
        '<image width="512" height="512" href="data:image/png;base64,%s"/></svg>' % b64)
    b64m = png_b64(maskable_rgb, 192)
    (ICONS / "icon-maskable.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" role="img" aria-label="습관나무">'
        '<image width="512" height="512" href="data:image/png;base64,%s"/></svg>' % b64m)
    print("icons ->", ICONS)

    # 6) OG 이미지 1200×630
    W, H = 1200, 630
    og = cream_bg(W, H)
    draw = ImageDraw.Draw(og)
    # 오른쪽 공식 3D 펠트 나무
    place_center(og, official_trim, 920, 318, 540)
    # 왼쪽 타이포그래피
    f_title = ImageFont.truetype(SERIF, 104)
    f_sub = ImageFont.truetype(SANS, 38)
    f_tag = ImageFont.truetype(SANS, 23)
    draw.text((88, 168), "습관나무", font=f_title, fill=(40, 72, 45))
    draw.text((92, 318), "66일간 습관나무 키우기", font=f_sub, fill=(62, 107, 69))
    # 얇은 구분선 + 과정 안내 한 줄
    draw.rounded_rectangle((94, 392, 190, 396), radius=2, fill=(228, 206, 142))
    draw.text((92, 424), "씨에서 나무까지 6일 · 꽃나무 30일 · 습관나무 30일", font=f_tag, fill=(127, 134, 120))
    og.convert("RGB").save(ROOT / "og-image.png", optimize=True)
    print("og-image ->", ROOT / "og-image.png")


if __name__ == "__main__":
    main()
