#!/usr/bin/env python3
"""습관나무 3D 양모 펠트 나무 에셋 파이프라인 (v20261222-44 · 66일 한 그루 완성형).

입력(지선님 확정 3D 펠트 시안 파생 원본, /workspace/downloads/habit-tree-3d/):
  tree-raw.png    – 4~6일 큰 나무 (꽃·열매 없는 본체)
  sapling-raw.png – 2~3일 어린나무
  sprout-raw.png  – 1일 새싹
  seed-raw.png    – 0일 씨앗 (펠트 흙 위)
  flower-raw.png  – 크림 골드 펠트 꽃 (오버레이)
  fruit-raw.png   – 매트 산호빛 펠트 열매 (오버레이)

하는 일:
  1) 크림 배경(#FAF8F3 계열)을 다항식 배경 추정 + 색거리 소프트 매트로 투명하게 누끼.
     경계는 펠트 섬유처럼 부드럽게 페더링하고, 배경색 혼입(cream halo)을 제거(decontaminate).
  2) 모든 나무를 같은 860×860 캔버스(같은 지면선·같은 축척)로 잘라 단계별 크기 변화를 그대로 유지.
  3) 웹용 `tinyme/assets/trees/` 에 WebP(투명) 저장:
       seed.webp, sprout.webp, sapling.webp, tree.webp, flower.webp, fruit.webp
  4) 수관 위 꽃·열매 슬롯(1차 16 · 2차 8 · 3차 12 = 꽃 24 / 열매 36)을 계산해
     `tinyme/js/tree-growth.js` 에 넣을 좌표 상수를 출력하고, 66일 합성 결과를
     `downloads/habit-tree-3d/compose/` 미리보기로 저장해 눈으로 검수한다.
"""
import json
import math
import pathlib
import sys

import cv2
import numpy as np
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parents[1]     # /workspace/tinyme
WORKSPACE = ROOT.parent
RAW = WORKSPACE / "downloads" / "habit-tree-3d"
OUT_WEB = ROOT / "assets" / "trees"
OUT_PREVIEW = RAW / "compose"
CANVAS = 860                     # 최종 정사각 캔버스
GROUND_Y = 812                   # 캔버스 안 지면 접점
CENTER_X = 430                   # 캔버스 가로 중심
SRC_CENTER_X = 432               # 원본(864 폭) 가로 중심
SRC = 864
MAX_H = 320                      # 웹 표시(최대 ~96px @DPR2)에 충분한 해상도


# ------------------------------------------------------------------ matte
def fit_background(rgb):
    """배경(크림 단색 + 부드러운 비네팅)을 2차 다항식으로 추정한다."""
    h, w, _ = rgb.shape
    yy, xx = np.mgrid[0:h, 0:w]
    x = (xx - w / 2.0) / (w / 2.0)
    y = (yy - h / 2.0) / (h / 2.0)
    A = np.stack([np.ones_like(x), x, y, x * x, x * y, y * y], axis=-1).reshape(-1, 6)
    flat = rgb.reshape(-1, 3)
    mx = rgb.max(axis=2)
    mn = rgb.min(axis=2)
    sat = (mx - mn)
    # 1차 후보: 밝고 채도 낮은 픽셀
    mask = (mn > 205) & (sat < 24)
    bg = np.zeros_like(rgb)
    for _ in range(3):
        coef = np.linalg.lstsq(A[mask.reshape(-1)], flat[mask.reshape(-1)], rcond=None)[0]
        pred = (A @ coef).reshape(h, w, 3)
        dist = np.sqrt(((rgb - pred) ** 2).sum(axis=2))
        mask = (dist < 14) & (mn > 195) & (sat < 30)
    coef = np.linalg.lstsq(A[mask.reshape(-1)], flat[mask.reshape(-1)], rcond=None)[0]
    pred = (A @ coef).reshape(h, w, 3)
    return pred


def smoothstep(x, lo, hi):
    t = np.clip((x - lo) / (hi - lo), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def matte_cutout(path, t0=17.0, t1=46.0, keep_shadow=0.0):
    """크림 배경 → 투명 RGBA. t0 아래는 배경(+옅은 그림자), t1 위는 불투명."""
    rgb = np.array(Image.open(path).convert("RGB")).astype(np.float32)
    h, w, _ = rgb.shape
    bg = fit_background(rgb)
    dist = np.sqrt(((rgb - bg) ** 2).sum(axis=2))
    alpha = smoothstep(dist, t0, t1)
    # 옅은 바닥 그림자(색거리 8~20, 낮은 채도)는 기본적으로 제외한다.
    if keep_shadow > 0:
        sat = rgb.max(axis=2) - rgb.min(axis=2)
        shadow = smoothstep(dist, 6.0, 18.0) * (1.0 - smoothstep(sat, 16, 30)) * keep_shadow
        alpha = np.maximum(alpha, shadow * 0.35)

    # 작은 잡티 제거: 큰 덩어리만 남긴다(펠트 섬유 가닥은 큰 덩어리에 붙어 있으면 유지).
    hard = (alpha > 0.25).astype(np.uint8)
    n, lab, stats, _ = cv2.connectedComponentsWithStats(hard, 8)
    if n > 1:
        areas = stats[1:, cv2.CC_STAT_AREA]
        keep = 1 + int(np.argmax(areas))
        big = (lab == keep).astype(np.uint8)
        # 큰 덩어리에서 2px 이내의 부드러운 섬유 가장자리까지 허용
        near = cv2.dilate(big, np.ones((5, 5), np.uint8))
        alpha = np.where(near > 0, alpha, 0.0)
    # 내부 구멍(밝은 하이라이트 등)은 채운다.
    solid = (alpha > 0.35).astype(np.uint8)
    cnts, _ = cv2.findContours(solid, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    fill = np.zeros_like(solid)
    cv2.drawContours(fill, cnts, -1, 1, thickness=-1)
    fill = cv2.erode(fill, np.ones((3, 3), np.uint8))
    alpha = np.maximum(alpha, fill.astype(np.float32))

    # 살짝 부드럽게(펠트 가장자리)
    alpha = cv2.GaussianBlur(alpha, (0, 0), 0.7)
    alpha = np.clip(alpha, 0.0, 1.0)

    # 배경색 혼입 제거: 경계 픽셀에서 bg 를 빼서 순수 전경색으로 되돌린다.
    a3 = alpha[..., None]
    safe = np.maximum(a3, 0.08)
    fg = (rgb - (1.0 - a3) * bg) / safe
    fg = np.clip(fg, 0, 255)
    # 반투명 경계는 원래 색과 전경색을 절반쯤 섞어 과보정을 막는다.
    mix = np.clip((alpha - 0.35) / 0.5, 0, 1)[..., None]
    rgb_out = fg * (1 - mix) + rgb * mix
    rgb_out = np.where(a3 > 0.92, rgb, rgb_out)

    # 투명 픽셀 RGB 정리: 가장 가까운 불투명 픽셀 색을 복사해 리샘플링 시 크림 테두리 방지
    opaque = (alpha > 0.5).astype(np.uint8)
    if opaque.any():
        _, labels = cv2.distanceTransformWithLabels(
            1 - opaque, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
        ys, xs = np.where(opaque > 0)
        lut = np.zeros((labels.max() + 1, 3), np.float32)
        lut[labels[ys, xs]] = rgb_out[ys, xs]
        rgb_out = np.where(a3 > 0.02, rgb_out, lut[labels])

    out = np.dstack([np.clip(rgb_out, 0, 255), alpha * 255.0]).astype(np.uint8)
    return out


def box_crop_canvas(rgba, bottom_pad=0, extra_scale=1.0):
    """객체의 지면(하단)-중앙을 기준으로 860 정사각 캔버스에 같은 축척으로 배치한다."""
    h, w, _ = rgba.shape
    ys, xs = np.where(rgba[..., 3] > 24)
    top, bot = int(ys.min()), int(ys.max())
    obj_h = bot - top + 1
    # 원본 프레임 기준 가로 중심(SRC_CENTER_X)을 유지하고, 하단을 GROUND_Y 에 맞춘다.
    x0 = SRC_CENTER_X - CANVAS // 2
    y0 = (bot + 1) - GROUND_Y + bottom_pad
    canvas = np.zeros((CANVAS, CANVAS, 4), np.uint8)
    sx0, sx1 = max(0, x0), min(w, x0 + CANVAS)
    sy0, sy1 = max(0, y0), min(h, y0 + CANVAS)
    dx0, dy0 = sx0 - x0, sy0 - y0
    canvas[dy0:dy0 + (sy1 - sy0), dx0:dx0 + (sx1 - sx0)] = rgba[sy0:sy1, sx0:sx1]
    return canvas, obj_h


def trim_alpha(rgba, pad=6):
    ys, xs = np.where(rgba[..., 3] > 8)
    y0, y1 = max(0, ys.min() - pad), min(rgba.shape[0], ys.max() + 1 + pad)
    x0, x1 = max(0, xs.min() - pad), min(rgba.shape[1], xs.max() + 1 + pad)
    return rgba[y0:y1, x0:x1]


def resize_rgba(rgba, max_h):
    h, w = rgba.shape[:2]
    scale = min(1.0, max_h / float(max(h, w)))
    if scale >= 0.999:
        return rgba
    nw, nh = max(1, int(round(w * scale))), max(1, int(round(h * scale)))
    # 프리멀티플라이드 리샘플로 경계 번짐 방지
    a = rgba[..., 3:4].astype(np.float32) / 255.0
    pm = np.dstack([rgba[..., :3].astype(np.float32) * a, rgba[..., 3:4].astype(np.float32)])
    small = cv2.resize(pm, (nw, nh), interpolation=cv2.INTER_AREA)
    sa = small[..., 3:4]
    out_rgb = np.where(sa > 0.5, small[..., :3] / np.maximum(sa / 255.0, 1e-4), 0)
    out = np.dstack([np.clip(out_rgb, 0, 255), sa]).astype(np.uint8)
    # 투명 픽셀 RGB → 가장 가까운 불투명 색
    opaque = (out[..., 3] > 20).astype(np.uint8)
    if opaque.any():
        _, labels = cv2.distanceTransformWithLabels(1 - opaque, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
        ys, xs = np.where(opaque > 0)
        lut = np.zeros((labels.max() + 1, 3), np.float32)
        lut[labels[ys, xs]] = out[ys, xs, :3]
        out[..., :3] = np.where(out[..., 3:4] > 0, out[..., :3], lut[labels])
    return out


def save_webp(rgba, path, quality=86):
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(rgba, "RGBA").save(path, "WEBP", quality=quality, method=6, exact=False)
    return path.stat().st_size


# ------------------------------------------------------------------ growth curve (6 + 30 + 30 = 66)
# 0일 씨앗 · 1~6일 씨에서 나무까지(1 새싹 · 2~3 어린나무 · 4~6 큰 나무)
# · 7~36일 꽃나무 30일(flowerTotal = d - 6, 1→30송이 · 36일 꽃나무 완성!)
# · 37~66일 습관나무 30일(열매 = d - 36, 1→30알 · 꽃이 하나씩 열매로 · 66일 습관나무 완성!)
def stage_index(d):
    d = max(0, int(d))
    if d <= 0:
        return 0
    if d == 1:
        return 1
    if d <= 3:
        return 2
    if d <= 6:
        return 3
    if d <= 36:
        return 4
    return 5


def flower_count(d):
    d = max(0, int(d))
    if d < 7:
        return 0
    if d <= 36:
        return d - 6          # 7일 1송이 … 36일 30송이
    if d <= 66:
        return 66 - d         # 37일 29송이 … 66일 0송이 (하루에 하나씩 열매로)
    return 0


def fruit_count(d):
    d = max(0, int(d))
    return max(0, min(30, d - 36))   # 37일 1알 … 66일 30알


# ------------------------------------------------------------------ slots (canonical 860 canvas)
def build_slots():
    """수관 위 꽃·열매 자리 — 대칭 15슬롯 × 2겹 = 30자리.

    가운데 단독 1 + 좌우 7쌍 = 15슬롯. 슬롯마다 큰 꽃(1차)과 작은 곁꽃(2차)이 한 자리씩 있고,
    꽃 1~15송이는 1차 자리에, 16~30송이는 2차 자리에 피어 36일째 30송이로 만개합니다.
    37일부터는 같은 순서(1차 15자리 → 2차 15자리)로 열매가 되어 66일째 30알이 됩니다.
    """
    cx = CENTER_X
    main_pairs = [
        ((44, 118), 1.00), ((140, 162), 0.98), ((250, 235), 0.95), ((56, 232), 1.00),
        ((160, 292), 0.98), ((280, 338), 0.92), ((92, 372), 1.00),
    ]
    center_main = (0, 322, 1.00)
    # 슬롯별 곁꽃 오프셋(중심에서 바깥쪽으로 미러) — (ox 변화, y 변화)
    companions = {
        0: (20, 30), 1: (30, 20), 2: (-34, 24), 3: (-30, 30),
        4: (30, 22), 5: (-34, 22), 6: (28, 18),
    }
    center_comp_y = center_main[1] + 42
    center_comp = (0, center_comp_y, 0.86)

    main, comp = [], []
    for idx, ((ox, y), sc) in enumerate(main_pairs):
        ddx, ddy = companions[idx]
        main.append({"x": cx - ox, "y": y, "s": sc, "tier": 0})
        main.append({"x": cx + ox, "y": y, "s": sc, "tier": 0})
        comp.append({"x": cx - (ox + ddx), "y": y + ddy, "s": sc * 0.86, "tier": 1})
        comp.append({"x": cx + (ox + ddx), "y": y + ddy, "s": sc * 0.86, "tier": 1})
    # 마지막 15번째 1차 자리(가운데 아래) + 곁꽃
    main.append({"x": cx + center_main[0], "y": center_main[1], "s": center_main[2], "tier": 0})
    comp.append({"x": cx + center_comp[0], "y": center_comp[1], "s": center_comp[2], "tier": 1})
    return main + comp


def main():
    OUT_WEB.mkdir(parents=True, exist_ok=True)
    OUT_PREVIEW.mkdir(parents=True, exist_ok=True)

    thresholds = {"tree": (17, 44), "sapling": (17, 44), "sprout": (17, 42), "seed": (17, 42),
                  "flower": (15, 42), "fruit": (16, 44)}
    cut = {}
    for name in ("tree", "sapling", "sprout", "seed", "flower", "fruit"):
        lo, hi = thresholds[name]
        rgba = matte_cutout(RAW / f"{name}-raw.png", lo, hi)
        cut[name] = rgba
        Image.fromarray(rgba, "RGBA").save(RAW / f"{name}-cut.png")
        ys, xs = np.where(rgba[..., 3] > 24)
        print(name, "bbox", xs.min(), xs.max(), ys.min(), ys.max(), "size", xs.max() - xs.min() + 1, ys.max() - ys.min() + 1)

    # 나무 4단계: 같은 축척·같은 지면선 860 캔버스
    scaled = {}
    for name, pad in (("seed", 0), ("sprout", 0), ("sapling", 0), ("tree", 0)):
        canvas, oh = box_crop_canvas(cut[name], pad)
        scaled[name] = canvas
        print("canvas", name, "obj_h", oh, "alpha_bbox",
              np.where(canvas[..., 3] > 24)[1].min(), np.where(canvas[..., 3] > 24)[1].max(),
              np.where(canvas[..., 3] > 24)[0].min(), np.where(canvas[..., 3] > 24)[0].max())

    # 웹 저장: 나무 4종은 320px 높이(가로 비율 유지), 꽃·열매는 128px
    for name in ("seed", "sprout", "sapling", "tree"):
        small = resize_rgba(scaled[name], 360)
        size = save_webp(small, OUT_WEB / f"{name}.webp", quality=88)
        print("web", name, small.shape[1], "x", small.shape[0], size, "bytes")

    # 꽃·열매 오버레이: 알파 bbox 기준 정사각으로 잘라 132px
    sprites = {}
    for name, px in (("flower", 132), ("fruit", 132)):
        t = trim_alpha(cut[name], pad=4)
        h, w = t.shape[:2]
        side = max(h, w)
        sq = np.zeros((side, side, 4), np.uint8)
        sq[(side - h) // 2:(side - h) // 2 + h, (side - w) // 2:(side - w) // 2 + w] = t
        sprites[name] = resize_rgba(sq, px)
        size = save_webp(sprites[name], OUT_WEB / f"{name}.webp", quality=88)
        print("web", name, sprites[name].shape[1], "x", sprites[name].shape[0], size, "bytes")

    prim = build_slots()          # 30자리: 1차 15 + 2차(곁꽃) 15

    # ---------- 합성 도우미 ----------
    def comp_onto(base_rgba, sprite, cx, cy, diameter):
        """sprite(정사각 RGBA)를 base 위에 diameter 크기로 중심 (cx, cy)에 알파 합성."""
        sh, sw = sprite.shape[:2]
        dd = max(2, int(round(diameter)))
        sp = cv2.resize(sprite, (dd, dd), interpolation=cv2.INTER_AREA).astype(np.float32)
        x0 = int(round(cx - dd / 2.0)); y0 = int(round(cy - dd / 2.0))
        bh, bw = base_rgba.shape[:2]
        sx0, sy0 = max(0, -x0), max(0, -y0)
        dx0, dy0 = max(0, x0), max(0, y0)
        w = min(dd - sx0, bw - dx0); h = min(dd - sy0, bh - dy0)
        if w <= 0 or h <= 0:
            return base_rgba
        dst = base_rgba[dy0:dy0 + h, dx0:dx0 + w].astype(np.float32)
        src = sp[sy0:sy0 + h, sx0:sx0 + w]
        sa = src[..., 3:4] / 255.0
        da = dst[..., 3:4] / 255.0
        oa = sa + da * (1 - sa)
        rgb = (src[..., :3] * sa + dst[..., :3] * da * (1 - sa)) / np.maximum(oa, 1e-4)
        base_rgba[dy0:dy0 + h, dx0:dx0 + w] = np.dstack([np.clip(rgb, 0, 255), oa * 255.0]).astype(np.uint8)
        return base_rgba

    def tree_base_for(d):
        st = stage_index(d)
        return {0: "seed", 1: "sprout", 2: "sapling", 3: "tree", 4: "tree", 5: "tree"}[st]

    def compose(d, size=None):
        base = scaled[tree_base_for(d)].copy()
        fl = flower_count(d)
        fr = fruit_count(d)
        # 37일부터는 앞선 자리(1차 큰 꽃 15자리 → 2차 곁꽃 15자리)부터 같은 순서로 열매가 된다.
        for i in range(fr):
            sl = prim[i]
            base_d = (40 if sl["tier"] == 0 else 34) * sl["s"]
            comp_onto(base, sprites["fruit"], sl["x"], sl["y"], base_d)
        for i in range(fr, fr + fl):
            sl = prim[i]
            base_d = (62 if sl["tier"] == 0 else 46) * sl["s"]
            comp_onto(base, sprites["flower"], sl["x"], sl["y"], base_d)
        if size:
            base = resize_rgba(base, size)
        return base

    # 미리보기: 주요 날짜를 가로 시트로 (0·1·3·6·18·36·51·66 + 경계일)
    preview_days = [0, 1, 3, 6, 7, 18, 36, 37, 51, 66]
    for d in preview_days:
        im = compose(d, size=430)
        flat = Image.new("RGB", (im.shape[1], im.shape[0]), (250, 248, 243))
        src = Image.fromarray(im, "RGBA")
        flat.paste(src, (0, 0), src)
        flat.save(OUT_PREVIEW / f"day-{d:02d}.png")
    # 시트 (크림 배경 위)
    cols = 5
    cell = 250
    rows = math.ceil(len(preview_days) / cols)
    sheet = Image.new("RGB", (cols * cell, rows * cell), (250, 248, 243))
    for i, d in enumerate(preview_days):
        im = Image.fromarray(compose(d, size=cell), "RGBA")
        x, y = (i % cols) * cell, (i // cols) * cell
        sheet.paste(im, (x, y), im)
    sheet.save(RAW / "compose-sheet.png")
    print("preview ->", RAW / "compose-sheet.png")

    # 좌표를 JS 상수로 저장 (app.js 가 읽는 파일)
    meta = {"canvas": CANVAS, "slots": [[s["x"], s["y"], round(s["s"], 3), s["tier"]] for s in prim]}
    (ROOT / "tools" / "_tree_slots.json").write_text(json.dumps(meta, indent=1))
    print("slots json ->", ROOT / "tools" / "_tree_slots.json")


if __name__ == "__main__":
    main()
