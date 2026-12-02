"""把 assets/src 里的原图处理成桌宠用的透明背景图。

- three_view.jpg -> front / side / back / side_right.png（三视图切开 + 抠白底）
- cross_arms.png、kungfu.png -> 同名 PNG（本来就透明，只裁边、统一大小）
- laugh.gif -> laugh_sheet.png（大笑动画，所有帧横向拼成一张，抠掉灰底）

用法：python cut_sprites.py
换三视图时，调整 CROPS 坐标即可。
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageSequence

HERE = Path(__file__).parent
SRC = HERE / "assets" / "src"
OUT = HERE / "assets"
TARGET_H = 260  # 站立姿势的高度（像素）

# (名字, 左, 上, 右, 下) - 三视图上的标注写反了：左边其实是侧面，中间才是正面
CROPS = [
    ("side", 60, 110, 440, 1010),
    ("front", 430, 110, 925, 1010),
    ("back", 915, 110, 1440, 1010),
]
# 已经透明的单张姿势图：(源文件, 输出名, 目标高度)
POSES = [
    ("cross_arms.png", "cross_arms", 230),  # 半身像，矮一点免得头太大
    ("kungfu.png", "kungfu", 250),
]


def remove_bg(img: Image.Image, min_light: int = 175, max_sat: int = 30) -> Image.Image:
    """去掉和边缘连通的浅色、低饱和背景（白底、灰底、地面阴影）。"""
    a = np.asarray(img.convert("RGB")).astype(int)
    mx, mn = a.max(axis=2), a.min(axis=2)
    bg_like = (mn > min_light) & ((mx - mn) < max_sat)

    # .copy()：fromarray 出来的图是只读的，floodfill 会写不进去
    mask = Image.fromarray(np.where(bg_like, 255, 0).astype(np.uint8)).copy()
    w, h = mask.size
    seeds = [(x, y) for x in range(0, w, 4) for y in (0, h - 1)] + \
            [(x, y) for y in range(0, h, 4) for x in (0, w - 1)]
    for s in seeds:
        if mask.getpixel(s) == 255:
            ImageDraw.floodfill(mask, s, 128)

    alpha = Image.fromarray(np.where(np.asarray(mask) == 128, 0, 255).astype(np.uint8))
    alpha = alpha.filter(ImageFilter.MinFilter(3))       # 收一下白边
    alpha = alpha.filter(ImageFilter.GaussianBlur(0.8))  # 边缘柔化
    rgba = img.convert("RGBA")
    rgba.putalpha(alpha)
    return rgba


def fit_height(img: Image.Image, h: int) -> Image.Image:
    return img.resize((round(img.width * h / img.height), h), Image.LANCZOS)


def three_view() -> None:
    src = Image.open(SRC / "three_view.jpg")
    for name, l, t, r, b in CROPS:
        sprite = remove_bg(src.crop((l, t, r, b)))
        sprite = fit_height(sprite.crop(sprite.getbbox()), TARGET_H)
        sprite.save(OUT / f"{name}.png")
        print(f"{name}.png  {sprite.size}")
    Image.open(OUT / "side.png").transpose(Image.FLIP_LEFT_RIGHT).save(OUT / "side_right.png")
    print("side_right.png")


def poses() -> None:
    for file, name, h in POSES:
        img = Image.open(SRC / file).convert("RGBA")
        img = fit_height(img.crop(img.getbbox()), h)
        img.save(OUT / f"{name}.png")
        print(f"{name}.png  {img.size}")


def laugh_gif() -> None:
    gif = Image.open(SRC / "laugh.gif")
    durations = []
    frames = []
    for f in ImageSequence.Iterator(gif):
        durations.append(f.info.get("duration", 50))
        rgb = f.convert("RGB")
        rgb = rgb.crop((0, 0, rgb.width - 2, rgb.height - 2))  # 去掉右边和底下的黑线、彩线
        frames.append(remove_bg(rgb, min_light=150, max_sat=25))

    # 所有帧用同一个裁剪框，动画才不会跳
    boxes = [f.getbbox() for f in frames]
    box = (min(b[0] for b in boxes), min(b[1] for b in boxes),
           max(b[2] for b in boxes), max(b[3] for b in boxes))
    frames = [fit_height(f.crop(box), TARGET_H) for f in frames]

    w, h = frames[0].size
    sheet = Image.new("RGBA", (w * len(frames), h))
    for i, f in enumerate(frames):
        sheet.paste(f, (i * w, 0))
    sheet.save(OUT / "laugh_sheet.png")
    (OUT / "laugh_sheet.json").write_text(
        json.dumps({"frame_w": w, "frame_h": h, "frames": len(frames), "durations_ms": durations}), "utf-8")
    print(f"laugh_sheet.png  {len(frames)} 帧，每帧 {w}x{h}")


if __name__ == "__main__":
    three_view()
    poses()
    laugh_gif()
