"""把三视图切成三张透明背景的 PNG（side / front / back）。

用法：python cut_sprites.py [源图路径]
换成别的图时，调整下面的 CROPS 坐标即可。
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = Path(__file__).parent
SRC = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "assets" / "source.jpg"
OUT = HERE / "assets"
TARGET_H = 260  # 桌宠高度（像素）

# (名字, 左, 上, 右, 下) - 图上标注写反了：左边其实是侧面，中间才是正面
CROPS = [
    ("side", 60, 110, 440, 1010),
    ("front", 430, 110, 925, 1010),
    ("back", 915, 110, 1440, 1010),
]


def cut(img: Image.Image) -> Image.Image:
    a = np.asarray(img.convert("RGB")).astype(int)
    mx, mn = a.max(axis=2), a.min(axis=2)
    # 背景 = 偏白、灰（含地面阴影），且饱和度低
    bg_like = (mn > 175) & ((mx - mn) < 30)

    # .copy()：fromarray 出来的图是只读的，floodfill 会写不进去
    mask = Image.fromarray(np.where(bg_like, 255, 0).astype(np.uint8)).copy()
    w, h = mask.size
    # 只把和边缘连通的背景去掉，避免误伤肚子上的浅色部分
    for x in range(0, w, 8):
        for y in (0, h - 1):
            if mask.getpixel((x, y)) == 255:
                ImageDraw.floodfill(mask, (x, y), 128)
    for y in range(0, h, 8):
        for x in (0, w - 1):
            if mask.getpixel((x, y)) == 255:
                ImageDraw.floodfill(mask, (x, y), 128)

    alpha = Image.fromarray(np.where(np.asarray(mask) == 128, 0, 255).astype(np.uint8))
    alpha = alpha.filter(ImageFilter.MinFilter(3))       # 收一下白边
    alpha = alpha.filter(ImageFilter.GaussianBlur(0.8))  # 边缘柔化

    rgba = img.convert("RGBA")
    rgba.putalpha(alpha)
    return rgba.crop(rgba.getbbox())


def main() -> None:
    src = Image.open(SRC)
    for name, l, t, r, b in CROPS:
        sprite = cut(src.crop((l, t, r, b)))
        scale = TARGET_H / sprite.height
        sprite = sprite.resize((round(sprite.width * scale), TARGET_H), Image.LANCZOS)
        sprite.save(OUT / f"{name}.png")
        print(f"{name}.png  {sprite.size}")
    # 侧面图朝左，镜像一张朝右的
    Image.open(OUT / "side.png").transpose(Image.FLIP_LEFT_RIGHT).save(OUT / "side_right.png")
    print("side_right.png")


if __name__ == "__main__":
    main()
