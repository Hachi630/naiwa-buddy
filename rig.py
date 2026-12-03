"""把正面的奶蛙拆成能单独动的部件：身体、左右手臂、左右腿，再找出嘴巴和眼皮的位置。

拆法（用高清正面图 assets/hd/front.png）：
- 手臂：从上往下找"一行里有三段"的地方 = 两只手臂和身体分开了。分开处身体的内边往上延伸到肩膀，
  外面那一块就是手臂；转动的支点在肩膀。
- 腿：两条腿分开的那一行（裆部）以下，按中线切成左右两条；支点在大腿根。
- 身体：去掉手臂和腿剩下的部分。
所有坐标都用普通版（260 像素高）的像素，和其他代码一致；图层本身是高清的。
"""
from dataclasses import dataclass, field

import numpy as np
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QImage, QPainter, QPixmap


def _np(img: QImage) -> np.ndarray:
    img = img.convertToFormat(QImage.Format_RGBA8888)
    w, h = img.width(), img.height()
    buf = np.frombuffer(img.constBits(), dtype=np.uint8, count=img.bytesPerLine() * h)
    return buf.reshape(h, img.bytesPerLine())[:, : w * 4].reshape(h, w, 4).copy()


def _qimage(a: np.ndarray) -> QImage:
    a = np.ascontiguousarray(a)
    h, w = a.shape[:2]
    return QImage(a.data, w, h, w * 4, QImage.Format_RGBA8888).copy()


def _spans(row: np.ndarray, min_len: int) -> list[tuple[int, int]]:
    xs = np.nonzero(row)[0]
    if not len(xs):
        return []
    parts = np.split(xs, np.nonzero(np.diff(xs) > 1)[0] + 1)
    return [(int(p[0]), int(p[-1])) for p in parts if len(p) >= min_len]


@dataclass
class Rig:
    scale: float                         # 高清图是普通版的几倍
    size: tuple[float, float]            # 普通版宽高
    layers: dict = field(default_factory=dict)   # 名字 -> QImage（高清，整张大小，别的地方透明）
    pivots: dict = field(default_factory=dict)   # 名字 -> (x, y) 普通版坐标
    mouth: tuple = (0, 0, 0, 0)          # 嘴线：x, y, 宽, 高（普通版坐标）
    lid: QColor = field(default_factory=lambda: QColor(240, 200, 60))   # 眼皮颜色
    order = ("leg_l", "leg_r", "body", "arm_l", "arm_r")


def build(raw: QImage, hd: QImage) -> Rig | None:
    a = _np(hd)
    al = a[..., 3] > 128
    H, W = al.shape
    k = hd.height() / raw.height()
    minl = max(3, int(2 * k))

    # ---- 裆部（两条腿分开的地方）----
    crotch = None
    seen_two = False
    for y in range(H - int(12 * k), int(H * 0.5), -1):
        n = len(_spans(al[y], minl))
        if n >= 2:
            seen_two = True
        elif n == 1 and seen_two:
            crotch = y
            break
    if crotch is None:
        return None
    # ---- 手臂 ----
    sep = None
    for y in range(int(H * 0.4), int(H * 0.8)):
        sp = _spans(al[y], minl)
        if len(sp) >= 3:
            sep = y
            break
    if sep is None:
        return None
    sp = _spans(al[sep + int(3 * k)], minl)
    mid = max(sp, key=lambda s: s[1] - s[0])        # 最宽的那段是身体
    torso_l, torso_r = mid
    arm_w = max(torso_l - sp[0][0], sp[-1][1] - torso_r)
    shoulder_y = int(sep - H * 0.19)                 # 肩膀：分开处往上
    arm_bottom = sep
    for y in range(sep, int(H * 0.85)):
        sp_y = _spans(al[y], 1)
        if len(sp_y) <= 1:
            break
        arm_bottom = y
    rows = np.arange(H)[:, None]
    cols = np.arange(W)[None, :]
    # 手臂：肩膀到分开处，按身体内边切；分开以后，一行里不是身体那一段的都算手臂（连手指一起）
    arm_l = np.zeros_like(al)
    arm_r = np.zeros_like(al)
    upper = (rows >= shoulder_y) & (rows < sep)
    arm_l |= al & upper & (cols < torso_l)
    arm_r |= al & upper & (cols > torso_r)
    body_cx = (torso_l + torso_r) / 2
    for y in range(sep, crotch):          # 到裆部为止，再往下是腿
        for x0, x1 in _spans(al[y], 1):
            if x0 <= body_cx <= x1:
                continue                     # 身体那一段
            (arm_l if x1 < body_cx else arm_r)[y, x0:x1 + 1] = al[y, x0:x1 + 1]

    # ---- 腿 ----
    hip = _spans(al[crotch - 2], minl)
    hip = max(hip, key=lambda s: s[1] - s[0])
    cx = (hip[0] + hip[1]) / 2
    leg_top = crotch - int(4 * k)                    # 腿往上多留一点，抬腿时不会露缝
    in_legs = rows >= leg_top
    leg_l = al & in_legs & (cols < cx) & ~arm_l
    leg_r = al & in_legs & (cols >= cx) & ~arm_r

    # 身体：去掉手臂（肩膀处多留几行，和手臂叠一点，看不到接缝）和腿
    overlap = int(4 * k)
    arm_cut_l = arm_l & (rows >= shoulder_y + overlap)
    arm_cut_r = arm_r & (rows >= shoulder_y + overlap)
    body_m = al & ~arm_cut_l & ~arm_cut_r & ~(rows >= crotch + int(2 * k))
    body = a.copy()
    body[..., 3] = np.where(body_m, a[..., 3], 0)
    # 手臂后面的身体本来被挡着：补一块圆弧形的身体，颜色从切口那一列往外延伸。
    # 手臂抬起来时露出来的就是这块，不会是一条直直的切口
    for side, edge, arm_m in ((-1, torso_l, arm_l), (1, torso_r, arm_r)):
        xs_sh = np.nonzero(al[shoulder_y])[0]
        e0 = xs_sh.min() if side < 0 else xs_sh.max()            # 肩膀那一行身体的外边
        span = max(1, sep - shoulder_y)
        for y in range(shoulder_y + overlap, sep + 1):            # 肩膀叠住的那几行保持原样
            t = (y - shoulder_y) / span
            reach = abs(edge - e0) * np.sqrt(max(0.0, 1 - t * t))  # 四分之一椭圆
            x_out = int(edge + side * reach)
            sx = int(edge + side * 3 * k)                          # 用手臂内侧的黄色（身体侧面的颜色）
            src = a[y, sx] if 0 <= sx < W and arm_m[y, sx] else a[y, edge - side * int(2 * k)]
            lo, hi = (x_out, edge) if side < 0 else (edge, x_out)
            fill = slice(max(0, lo), min(W, hi + 1))
            body[y, fill, :3] = src[:3]
            body[y, fill, 3] = 255
    body[..., 3] = np.where(rows >= crotch + int(2 * k), 0, body[..., 3])

    rig = Rig(scale=k, size=(raw.width(), raw.height()))
    rig.layers["body"] = _qimage(body)
    feather = np.clip((rows - shoulder_y) / overlap, 0, 1)        # 手臂顶端淡入，盖在身体上
    for name, m, fade in (("arm_l", arm_l, True), ("arm_r", arm_r, True), ("leg_l", leg_l, False),
                          ("leg_r", leg_r, False)):
        layer = a.copy()
        alpha = np.where(m, a[..., 3], 0).astype(float)
        if fade:
            alpha *= feather
        layer[..., 3] = alpha.astype(np.uint8)
        rig.layers[name] = _qimage(layer)
    rig.pivots = {
        "arm_l": ((torso_l - arm_w * 0.35) / k, (shoulder_y + arm_w * 0.45) / k),
        "arm_r": ((torso_r + arm_w * 0.35) / k, (shoulder_y + arm_w * 0.45) / k),
        "leg_l": ((hip[0] + cx) / 2 / k, crotch / k),
        "leg_r": ((cx + hip[1]) / 2 / k, crotch / k),
    }

    # ---- 嘴：眼睛下面那条深色的线 ----
    r, g, b = a[..., 0].astype(int), a[..., 1].astype(int), a[..., 2].astype(int)
    green = al & (g > r + 20) & (g > b + 20)
    green[int(H * 0.3):] = False
    ey = np.nonzero(green.any(axis=1))[0]
    if len(ey):
        top, bot = int(ey[-1]) + int(2 * k), int(ey[-1] + H * 0.08)
        dark = al & (r + g + b < 330)
        dark[:top] = False
        dark[bot:] = False
        dark[:, : int(W * 0.3)] = False
        dark[:, int(W * 0.7):] = False
        ys, xs = np.nonzero(dark)
        if len(xs):
            rig.mouth = (xs.min() / k, ys.min() / k, (xs.max() - xs.min()) / k, (ys.max() - ys.min() + 1) / k)
        # 眼皮颜色：眼睛正上方的皮肤
        ex = np.nonzero(green.any(axis=0))[0]
        sy = max(0, int(ey[0]) - int(4 * k))
        sx = int(ex.min() + (ex.max() - ex.min()) * 0.2)
        c = a[sy, sx]
        rig.lid = QColor(int(c[0]), int(c[1]), int(c[2]))
    return rig


def sharp_layers(rig: Rig, s: float, dpr: float) -> dict:
    """按显示大小和屏幕像素密度准备好每个图层。"""
    w, h = rig.size
    out = {}
    for name, img in rig.layers.items():
        pm = QPixmap.fromImage(img.scaled(round(w * s * dpr), round(h * s * dpr),
                                          Qt.IgnoreAspectRatio, Qt.SmoothTransformation))
        pm.setDevicePixelRatio(dpr)
        out[name] = pm
    return out


def draw_part(p: QPainter, origin: QPointF, s: float, rig: Rig, pix: QPixmap, name: str,
              angle: float = 0.0, dy: float = 0.0) -> None:
    """画一个部件：绕自己的支点转 angle 度，再往下挪 dy（普通版像素）。"""
    w, h = rig.size
    p.save()
    if name in rig.pivots and (angle or dy):
        px, py = rig.pivots[name]
        p.translate(origin.x() + px * s, origin.y() + (py + dy) * s)
        p.rotate(angle)
        p.translate(-px * s, -py * s)
        p.drawPixmap(QRectF(0, 0, w * s, h * s), pix, QRectF(pix.rect()))
    else:
        p.drawPixmap(QRectF(origin.x(), origin.y(), w * s, h * s), pix, QRectF(pix.rect()))
    p.restore()
