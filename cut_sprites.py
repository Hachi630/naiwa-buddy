"""把 assets/src 里的原图处理成桌宠用的透明背景图。

- three_view.jpg -> front / side / back / side_right.png（三视图切开 + 抠白底）
- cross_arms.png、kungfu.png -> 同名 PNG（本来就透明，只裁边、统一大小）
- laugh.gif -> laugh_sheet.png（大笑动画，所有帧横向拼成一张，抠掉灰底）

用法：python cut_sprites.py
换三视图时，调整 CROPS 坐标即可。
"""
import json
import math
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
    ("cross_arms.png", "cross_arms", 265),  # 原图是半身像，接上腿后的总高度
    ("kungfu.png", "kungfu", 250),
    ("look.jpg", "look", 265),  # 侧身捧肚子看着你（白底，会自动抠图）
]
MIRROR = {"look"}  # 这些姿势再镜像一张 xxx_right.png（原图朝左看）
GRAFT_LEGS = {"cross_arms"}  # 这些姿势原图没有腿，从正面图接一双
LAUGH_LEG_EXT = 36  # 大笑 gif 的腿在小腿处截断，往下接多长（小腿 + 脚）
# 统一颜色：其他图都调成这几张的皮肤和肚皮颜色。设成 [] 就不调
COLOUR_REF = ["front", "side", "back"]


def remove_bg(img: Image.Image, min_light: int = 175, max_sat: int = 30, holes: bool = False) -> Image.Image:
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

    is_bg = np.asarray(mask) == 128
    if holes:
        # 被身体围住的大块纯白（比如两腿之间、脚碰在一起时），边缘填充够不到，单独找出来
        from scipy import ndimage
        white = (mn > 200) & ((mx - mn) < 25) & ~is_bg
        labels, n = ndimage.label(white)
        if n:
            sizes = ndimage.sum(white, labels, range(1, n + 1))
            big = np.nonzero(sizes > white.size * 0.0002)[0] + 1   # 太小的是眼睛高光，留着
            is_bg |= np.isin(labels, big)
    alpha = Image.fromarray(np.where(is_bg, 0, 255).astype(np.uint8))
    alpha = alpha.filter(ImageFilter.MinFilter(3))       # 收一下白边
    alpha = alpha.filter(ImageFilter.GaussianBlur(0.8))  # 边缘柔化
    rgba = img.convert("RGBA")
    rgba.putalpha(alpha)
    return rgba


# ---------- 统一颜色 ----------
# 不同来源的图颜色不一样（三视图很黄，其他偏淡偏灰）。
# 把"黄色皮肤"和"奶白肚皮"分别调成参考图的颜色，手脚、眼睛、嘴巴不动。

def _hsv(a: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    rgb = a[..., :3] / 255.0
    mx, mn = rgb.max(-1), rgb.min(-1)
    d = np.maximum(mx - mn, 1e-6)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    h = np.where(mx == r, (g - b) / d % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) * 60
    s = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0)
    return h, s, mx


def _smooth(x: np.ndarray, lo: float, hi: float) -> np.ndarray:
    t = np.clip((x - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def _otsu(x: np.ndarray) -> float:
    hist, edges = np.histogram(x, bins=64, range=(0, 1))
    mids = (edges[:-1] + edges[1:]) / 2
    best, thr = -1.0, 0.3
    for i in range(1, 64):
        w0, w1 = hist[:i].sum(), hist[i:].sum()
        if w0 == 0 or w1 == 0:
            continue
        m0, m1 = (hist[:i] * mids[:i]).sum() / w0, (hist[i:] * mids[i:]).sum() / w1
        score = w0 * w1 * (m0 - m1) ** 2
        if score > best:
            best, thr = score, edges[i]
    return thr


def colour_weights(a: np.ndarray, thr: float | None = None) -> tuple[np.ndarray, np.ndarray, float]:
    """每个像素属于"皮肤"和"肚皮"的程度（0~1）。thr：皮肤/肚皮的饱和度分界，不给就自动算。"""
    h, s, v = _hsv(a)
    opaque = a[..., 3] > 30
    yellowish = _smooth(h, 15, 25) * (1 - _smooth(h, 62, 75)) * _smooth(v, 0.45, 0.55) * opaque
    if thr is None:
        thr = _otsu(s[(yellowish > 0.5) & (s > 0.06)])
    skin = yellowish * _smooth(s, thr - 0.03, thr + 0.03)
    belly = yellowish * (1 - _smooth(s, thr - 0.03, thr + 0.03)) * _smooth(s, 0.05, 0.09)  # 太白的（牙齿、高光）不动
    return skin, belly, thr


def _wstats(px: np.ndarray, w: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    w = w.reshape(-1)
    px = px.reshape(-1, 3)
    tot = max(w.sum(), 1e-6)
    mu = (px * w[:, None]).sum(0) / tot
    sd = np.sqrt(((px - mu) ** 2 * w[:, None]).sum(0) / tot)
    return mu, sd


def colour_stats(imgs: list[Image.Image]) -> dict:
    """一组图里皮肤和肚皮的颜色均值、标准差。"""
    arr = np.concatenate([np.asarray(i.convert("RGBA")).astype(float).reshape(-1, 1, 4) for i in imgs])
    skin, belly, thr = colour_weights(arr)
    return {"skin": _wstats(arr[..., :3], skin), "belly": _wstats(arr[..., :3], belly), "thr": thr}


def match_colours(imgs: list[Image.Image], ref: dict) -> list[Image.Image]:
    """把 imgs（当作一组，用同一套变换）的皮肤、肚皮颜色调成 ref。"""
    src = colour_stats(imgs)
    out = []
    for img in imgs:
        a = np.asarray(img.convert("RGBA")).astype(float)
        skin, belly, _ = colour_weights(a, src["thr"])
        rgb = a[..., :3]
        new = rgb.copy()
        for part, w in (("skin", skin), ("belly", belly)):
            (mu_s, sd_s), (mu_t, sd_t) = src[part], ref[part]
            scale = np.clip(sd_t / np.maximum(sd_s, 1e-3), 0.6, 1.5)   # 保留明暗，但不夸张
            mapped = (rgb - mu_s) * scale + mu_t
            new += w[..., None] * (mapped - rgb)
        a[..., :3] = np.clip(new, 0, 255)
        out.append(Image.fromarray(a.astype(np.uint8), "RGBA"))
    return out


def reference_colours() -> dict:
    return colour_stats([Image.open(OUT / f"{n}.png") for n in COLOUR_REF])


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


def front_full() -> Image.Image:
    """三视图里的正面，抠好背景、不缩放（接腿用）。"""
    _, l, t, r, b = next(c for c in CROPS if c[0] == "front")
    f = remove_bg(Image.open(SRC / "three_view.jpg").crop((l, t, r, b)))
    return f.crop(f.getbbox())


def yellow_mean(img: Image.Image, box: tuple[int, int, int, int], strict: bool = True) -> np.ndarray:
    """皮肤的平均颜色。strict：只取亮黄色（排除肚皮和手）；否则取所有不透明像素（有阴影时用）。"""
    a = np.asarray(img.crop(box).convert("RGBA")).astype(float)
    r, b, al = a[..., 0], a[..., 2], a[..., 3]
    m = (al > 200) & (r > 150) & (b < r - 60) if strict else (al > 200)
    if not m.any():
        m = al > 128
    return a[m][:, :3].mean(axis=0)


def recolour_skin(img: Image.Image, gain: np.ndarray) -> Image.Image:
    """只调黄色皮肤，棕色的脚保持原样（按"有多黄"逐像素混合）。"""
    la = np.asarray(img).astype(float)
    r, b = la[..., 0], la[..., 2]
    w = np.clip((r - b - 60) / 60, 0, 1) * np.clip((r - 140) / 50, 0, 1)
    la[..., :3] = la[..., :3] * (1 - w[..., None]) + np.clip(la[..., :3] * gain, 0, 255) * w[..., None]
    return Image.fromarray(la.astype(np.uint8), "RGBA")


def alpha_runs(row: np.ndarray, min_len: int = 3) -> list[tuple[int, int]]:
    xs = np.nonzero(row > 128)[0]
    if not len(xs):
        return []
    parts = np.split(xs, np.nonzero(np.diff(xs) > 1)[0] + 1)
    return [(int(p.min()), int(p.max())) for p in parts if len(p) >= min_len]


def lower_leg_pieces(ext: int, stub_w: float) -> list[tuple[Image.Image, float]]:
    """从正面图剪下左右两段"小腿 + 脚"，缩放到截面宽 stub_w、总高约 ext。

    返回 [(图, 顶端中心 x)]，左腿在前。
    """
    front = front_full()
    fa = np.asarray(front)[..., 3]
    fh = front.height
    split_y = next(y for y in range(int(fh * 0.6), fh) if len(alpha_runs(fa[y])) == 2)  # 两腿分开处
    # 往下找一行，让"截面宽 -> stub_w"缩放后，剩下的长度正好约等于 ext
    best = None
    for y in range(split_y, int(fh * 0.92)):
        runs = alpha_runs(fa[y])
        if len(runs) != 2:
            continue
        w = np.mean([r[1] - r[0] for r in runs])
        h_scaled = (fh - y) * stub_w / w
        if best is None or abs(h_scaled - ext) < abs(best[1] - ext):
            best = (y, h_scaled, runs, w)
    y, _, runs, w = best
    k = stub_w / w
    mid = (runs[0][1] + runs[1][0]) // 2
    pieces = []
    for x0, x1 in ((0, mid), (mid, front.width)):
        piece = front.crop((x0, y, x1, fh))
        bbox = piece.getbbox()
        top = alpha_runs(np.asarray(piece)[0, :, 3])[0]
        top_cx = (top[0] + top[1]) / 2 - bbox[0]
        piece = piece.crop(bbox)
        # 宽度按截面对齐；高度压到 ext（gif 里是屈膝的，小腿本来就显得短一些）
        piece = piece.resize((max(1, round(piece.width * k)), ext), Image.LANCZOS)
        pieces.append((piece, top_cx * k))
    return pieces


def extend_legs(frames: list[Image.Image], ext: int) -> list[Image.Image]:
    """gif 的腿在小腿处被截断：每帧沿着腿的方向接上小腿和脚，画布往下加高 ext。"""
    # 原帧最底下几行抠图时被柔化成半透明，会在接缝处留一条浅色带，先裁掉
    trim = 4
    frames = [f.crop((0, 0, f.width, f.height - trim)) for f in frames]
    w, h = frames[0].size
    stub_ws = []
    for f in frames:
        runs = alpha_runs(np.asarray(f)[h - 2, :, 3])
        stub_ws += [r[1] - r[0] for r in runs[:2]]
    overlap = 6  # 腿片顶端藏在原帧后面几行，盖住接缝
    pieces = lower_leg_pieces(ext + overlap, float(np.median(stub_ws)))

    out = []
    for f in frames:
        a = np.asarray(f)[..., 3]
        bottom = sorted(alpha_runs(a[h - 2]), key=lambda r: r[1] - r[0], reverse=True)[:2]
        bottom.sort()
        above = alpha_runs(a[h - 14])
        pad = ext  # 脚会往外撇，左右留点地方
        canvas = Image.new("RGBA", (w + 2 * pad, h + ext))
        for (x0, x1), (piece, top_cx) in zip(bottom, pieces):
            cx = (x0 + x1) / 2
            # 同一条腿在上面 12 行处的中心 -> 算出腿的倾斜
            near = min(above, key=lambda r: abs((r[0] + r[1]) / 2 - cx), default=(x0, x1))
            slope = (cx - (near[0] + near[1]) / 2) / 12
            # 颜色对齐这条腿的截面
            stub = f.crop((x0, h - 8, x1 + 1, h))
            gain = yellow_mean(stub, (0, 0, stub.width, stub.height), strict=False) / \
                yellow_mean(piece, (0, 0, piece.width, max(2, piece.height // 4)))
            p = recolour_skin(piece, gain)
            # 沿腿的方向斜切：往下每一行横向挪 slope 像素
            # PIL 仿射是"输出坐标 -> 输入坐标"：in_x = out_x - slope*y - shift
            extra = abs(slope) * p.height
            shift = extra if slope < 0 else 0.0   # 往左斜时，顶端要往右让出位置
            sheared = p.transform((round(p.width + extra), p.height), Image.AFFINE,
                                  (1, -slope, -shift, 0, 1, 0), Image.BICUBIC)
            canvas.alpha_composite(sheared, (round(pad + cx - top_cx - shift), h - overlap))
        canvas.alpha_composite(f, (pad, 0))
        out.append(canvas)
    return out


def common_crop(frames: list[Image.Image]) -> list[Image.Image]:
    """所有帧用同一个裁剪框，动画才不会跳。"""
    boxes = [f.getbbox() for f in frames]
    box = (min(b[0] for b in boxes), min(b[1] for b in boxes),
           max(b[2] for b in boxes), max(b[3] for b in boxes))
    return [f.crop(box) for f in frames]


def graft_legs(bust: Image.Image, hip_ratio: float = 0.7, round_h: int = 260) -> Image.Image:
    """半身像底下没有腿：从正面图剪下胯部和腿，调成同样的颜色接上去。

    hip_ratio：胯宽 / 半身像底部宽；round_h：把肚子底部修圆的高度（半身像像素）。
    """
    bust = bust.crop(bust.getbbox())
    ba = np.asarray(bust)[..., 3]
    H, W = ba.shape
    # 半身像底部的身体范围
    xs = np.nonzero(ba[H - 10] > 128)[0]
    bottom_l, bottom_r = xs.min(), xs.max()

    # 正面图：从胯部开始往下（两只手已经在这之上了）
    front = front_full()
    fa = np.asarray(front)[..., 3]
    fh = front.height
    hip_y = next(y for y in range(int(fh * 0.6), fh)            # 两侧的手消失、只剩一整块身体的那一行
                 if len(np.split(np.nonzero(fa[y] > 128)[0],
                                 np.nonzero(np.diff(np.nonzero(fa[y] > 128)[0]) > 1)[0] + 1)) == 1)
    hx = np.nonzero(fa[hip_y] > 128)[0]
    legs = front.crop((0, hip_y, front.width, fh))
    legs_bbox = legs.getbbox()
    legs = legs.crop(legs_bbox)
    hip_w = hx.max() - hx.min()
    hip_cx = (hx.min() + hx.max()) / 2 - legs_bbox[0]   # 胯部中心在腿图里的 x

    # 缩放：胯宽对齐半身像底部
    k = (bottom_r - bottom_l) * hip_ratio / hip_w
    legs = legs.resize((round(legs.width * k), round(legs.height * k)), Image.LANCZOS)
    hip_cx *= k

    # 调色：让腿的黄色和半身像一致
    src_c = yellow_mean(legs, (0, 0, legs.width, legs.height // 3))
    dst_c = yellow_mean(bust, (bottom_l, H - 200, bottom_l + 80, H - 20))
    legs = recolour_skin(legs, dst_c / src_c)

    # 把半身像的底部修成椭圆弧：从修圆起点那一行的实际宽度，收到胯部宽度
    y0 = H - round_h
    xs0 = np.nonzero(ba[y0] > 128)[0]
    cx = (xs0.min() + xs0.max()) / 2
    base_half = (xs0.max() - xs0.min()) / 2
    hip_half = hip_w * k / 2
    shrink = 1 - (hip_half / base_half) ** 2
    bb = np.asarray(bust).astype(float)
    dist = np.abs(np.arange(W) - cx)
    for i, y in enumerate(range(y0, H)):
        t = (i + 1) / round_h
        allowed = base_half * math.sqrt(max(0.0, 1 - shrink * t * t))
        bb[y, :, 3] *= np.clip((allowed - dist) / 4, 0, 1)   # 4 像素柔边
    bust = Image.fromarray(bb.astype(np.uint8), "RGBA")

    # 拼接：胯部顶端和肚子底边对齐，稍微重叠一点盖住接缝
    top = H - 25
    canvas = Image.new("RGBA", (W, top + legs.height))
    canvas.alpha_composite(legs, (round(cx - hip_cx), top))
    canvas.alpha_composite(bust, (0, 0))
    return canvas.crop(canvas.getbbox())


def poses() -> None:
    for file, name, h in POSES:
        img = Image.open(SRC / file)
        # 没有透明背景的先抠白底（门槛放低一点，把脚下偏灰的地面阴影也去掉）
        img = remove_bg(img, min_light=150, max_sat=50, holes=True) if img.mode != "RGBA" else img
        img = img.crop(img.getbbox())
        if name in GRAFT_LEGS:
            img = graft_legs(img)
        img = fit_height(img, h)
        if COLOUR_REF:
            img = match_colours([img], reference_colours())[0]
        img.save(OUT / f"{name}.png")
        print(f"{name}.png  {img.size}")
        if name in MIRROR:
            img.transpose(Image.FLIP_LEFT_RIGHT).save(OUT / f"{name}_right.png")
            print(f"{name}_right.png")


def laugh_gif() -> None:
    gif = Image.open(SRC / "laugh.gif")
    durations = []
    frames = []
    for f in ImageSequence.Iterator(gif):
        durations.append(f.info.get("duration", 50))
        rgb = f.convert("RGB")
        rgb = rgb.crop((0, 0, rgb.width - 2, rgb.height - 2))  # 去掉右边和底下的黑线、彩线
        frames.append(remove_bg(rgb, min_light=150, max_sat=25))

    frames = [fit_height(f, TARGET_H) for f in common_crop(frames)]
    frames = common_crop(extend_legs(frames, LAUGH_LEG_EXT))  # gif 里腿被截断了，接上小腿和脚
    if COLOUR_REF:
        frames = match_colours(frames, reference_colours())   # 所有帧一起算，颜色不会闪

    w, h = frames[0].size
    sheet = Image.new("RGBA", (w * len(frames), h))
    for i, f in enumerate(frames):
        sheet.paste(f, (i * w, 0))
    sheet.save(OUT / "laugh_sheet.png")
    (OUT / "laugh_sheet.json").write_text(
        json.dumps({"frame_w": w, "frame_h": h, "frames": len(frames), "durations_ms": durations}), "utf-8")
    print(f"laugh_sheet.png  {len(frames)} 帧，每帧 {w}x{h}")


def make_icon() -> None:
    """用正面图的头部做一个图标（右键菜单用）。"""
    front = Image.open(OUT / "front.png")
    w = front.width
    s = round(w * 0.6)                 # 头部：顶部居中的正方形，小尺寸下也认得出眼睛
    head = front.crop(((w - s) // 2, 0, (w + s) // 2, s))
    head.save(OUT / "naiwa.ico", sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128)])
    print("naiwa.ico")


HD_SCALE = 3          # 高清版是普通版的几倍大（普通版用来算位置，高清版用来画）
HD_DIR = OUT / "hd"
NO_HD = {"kungfu"}    # 原图太小（200 像素），放大也不会更清楚，就不做高清版


def hd_sprites() -> None:
    """同样的抠图流程，但缩到 3 倍高度，存到 assets/hd/。原图分辨率不够的跳过。"""
    HD_DIR.mkdir(exist_ok=True)
    src = Image.open(SRC / "three_view.jpg")
    for name, l, t, r, b in CROPS:
        sprite = remove_bg(src.crop((l, t, r, b)))
        sprite = fit_height(sprite.crop(sprite.getbbox()), TARGET_H * HD_SCALE)
        sprite.save(HD_DIR / f"{name}.png")
        print(f"hd/{name}.png  {sprite.size}")
    Image.open(HD_DIR / "side.png").transpose(Image.FLIP_LEFT_RIGHT).save(HD_DIR / "side_right.png")
    ref = reference_colours()
    for file, name, h in POSES:
        if name in NO_HD:
            continue
        img = Image.open(SRC / file)
        img = remove_bg(img, min_light=150, max_sat=50, holes=True) if img.mode != "RGBA" else img
        img = img.crop(img.getbbox())
        if name in GRAFT_LEGS:
            img = graft_legs(img)
        img = fit_height(img, h * HD_SCALE)
        if COLOUR_REF:
            img = match_colours([img], ref)[0]
        img.save(HD_DIR / f"{name}.png")
        print(f"hd/{name}.png  {img.size}")
        if name in MIRROR:
            img.transpose(Image.FLIP_LEFT_RIGHT).save(HD_DIR / f"{name}_right.png")


if __name__ == "__main__":
    import sys
    if "--hd" in sys.argv:          # 只重新生成高清版
        hd_sprites()
    else:
        three_view()
        poses()
        laugh_gif()
        make_icon()
        hd_sprites()
