"""装扮系统：帽子、眼镜、围巾、腮红。

配件都是用代码画的（不需要图片），戴在奶蛙身上会跟着动作走：
每张姿势图（包括大笑动画的每一帧）都会自动找出"头顶""眼睛""脖子"的位置（锚点）。
"""
import math
import random

import numpy as np
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QImage, QPainter, QPainterPath, QPen, QPolygonF

HATS = {"none": "不戴", "party": "派对帽", "crown": "小皇冠", "bow": "蝴蝶结", "beret": "贝雷帽", "witch": "魔法帽"}
GLASSES = {"none": "不戴", "sun": "墨镜", "round": "圆框眼镜", "heart": "爱心眼镜"}
SCARVES = {"none": "不戴", "red": "红围巾", "blue": "蓝围巾", "stripe": "条纹围巾"}
DEFAULT_OUTFIT = {"hat": "none", "glasses": "none", "scarf": "none", "blush": False}


# ---------- 锚点 ----------
def _qimage_rgba(img: QImage) -> np.ndarray:
    img = img.convertToFormat(QImage.Format_RGBA8888)
    w, h = img.width(), img.height()
    buf = np.frombuffer(img.constBits(), dtype=np.uint8, count=img.bytesPerLine() * h)
    return buf.reshape(h, img.bytesPerLine())[:, : w * 4].reshape(h, w, 4).astype(int)


def _span(row: np.ndarray, near_x: float) -> tuple[int, int] | None:
    """这一行里包含 near_x（或离它最近）的那一段不透明像素。"""
    xs = np.nonzero(row > 128)[0]
    if not len(xs):
        return None
    parts = np.split(xs, np.nonzero(np.diff(xs) > 1)[0] + 1)
    best = min(parts, key=lambda p: 0 if p[0] <= near_x <= p[-1] else min(abs(p[0] - near_x), abs(p[-1] - near_x)))
    return int(best[0]), int(best[-1])


def anchors(img: QImage, neck_ratio: float = 0.19) -> dict:
    """找出一张图的头顶、头宽、眼睛、脖子位置（原图像素坐标）。

    neck_ratio：找不到眼睛（背面、闭眼大笑）时，脖子在头顶往下多少（占图高的比例）。
    """
    a = _qimage_rgba(img)
    al = a[..., 3]
    h, w = al.shape
    rows = np.nonzero((al > 128).sum(axis=1) >= 3)[0]
    y0 = int(rows[0]) if len(rows) else 0
    band = al[y0: y0 + max(2, int(h * 0.04))] > 128
    xs = np.nonzero(band.any(axis=0))[0]
    top_x = float(xs.mean()) if len(xs) else w / 2

    # 眼睛：头部范围里的绿色
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    green = (al > 200) & (g > r + 20) & (g > b + 20)
    green[int(y0 + h * 0.3):] = False
    eyes = []
    ex = np.nonzero(green.any(axis=0))[0]
    if len(ex) >= 3:
        for part in np.split(ex, np.nonzero(np.diff(ex) > 2)[0] + 1):
            if len(part) < 3:
                continue
            ey = np.nonzero(green[:, part[0]: part[-1] + 1].any(axis=1))[0]
            eyes.append((float(part[0]), float(ey[0]), float(part[-1] - part[0] + 1), float(ey[-1] - ey[0] + 1)))
    eyes = sorted(eyes, key=lambda e: -e[2] * e[3])[:2]
    eyes.sort(key=lambda e: e[0])

    head_span = _span(al[min(h - 1, y0 + int(h * 0.07))], top_x) or (top_x - 10, top_x + 10)
    head_w = float(head_span[1] - head_span[0])
    if eyes:
        eye_bottom = max(e[1] + e[3] for e in eyes)
        neck_y = eye_bottom + max(e[3] for e in eyes) * 1.6
    else:
        neck_y = y0 + h * neck_ratio
    neck_y = min(neck_y, h * 0.5)
    neck_span = _span(al[int(neck_y)], top_x) or head_span
    # 围巾不超过头宽的 1.35 倍（弯腰时那一行可能是肩膀，太宽了）
    max_w = head_w * 1.35
    if neck_span[1] - neck_span[0] > max_w:
        c = min(max(top_x, neck_span[0] + max_w / 2), neck_span[1] - max_w / 2)
        neck_span = (c - max_w / 2, c + max_w / 2)
    return {"top": (top_x, float(y0)), "head_w": head_w, "eyes": eyes,
            "neck_y": float(neck_y), "neck": (float(neck_span[0]), float(neck_span[1]))}


# ---------- 画 ----------
def draw(p: QPainter, origin: QPointF, an: dict, s: float, outfit: dict, facing: int = 0, t: float = 0.0) -> None:
    """在已经变换好的坐标系里画配件。origin = 图片左上角，s = 图片缩放，facing：-1 朝左 / 1 朝右 / 0 正面。"""
    def P(x: float, y: float) -> QPointF:
        return QPointF(origin.x() + x * s, origin.y() + y * s)

    p.save()
    p.setRenderHint(QPainter.Antialiasing)
    if outfit.get("scarf", "none") != "none":
        _scarf(p, P, an, s, outfit["scarf"], facing, t)
    if outfit.get("blush") and an["eyes"]:
        _blush(p, P, an, s)
    if outfit.get("glasses", "none") != "none" and an["eyes"]:
        _glasses(p, P, an, s, outfit["glasses"], facing)
    if outfit.get("hat", "none") != "none":
        _hat(p, P, an, s, outfit["hat"], facing, t)
    p.restore()


def _scarf(p, P, an, s, kind, facing, t) -> None:
    l, r = an["neck"]
    y = an["neck_y"]
    pad = (r - l) * 0.04
    thick = max(6.0, (r - l) * 0.16)
    colours = {"red": (QColor(220, 60, 60), QColor(170, 35, 40)),
               "blue": (QColor(70, 120, 220), QColor(45, 80, 170)),
               "stripe": (QColor(245, 245, 245), QColor(80, 160, 110))}
    main, dark = colours[kind]
    band = QPainterPath()
    band.addRoundedRect(QRectF(P(l - pad, y - thick / 2), P(r + pad, y + thick / 2)), thick * s / 2, thick * s / 2)
    p.setPen(QPen(dark, 1.2))
    p.setBrush(main)
    p.drawPath(band)
    if kind == "stripe":
        p.save()
        p.setClipPath(band)
        p.setPen(QPen(QColor(220, 70, 70), max(1.5, thick * s * 0.28)))
        x = l - pad
        while x < r + pad:
            p.drawLine(P(x, y + thick), P(x + thick, y - thick))
            x += thick * 0.9
        p.restore()
    # 垂下来的一截，朝身后飘（正面就垂在一边）
    side = -facing if facing else 1
    hx = (r - (r - l) * 0.18) if side > 0 else (l + (r - l) * 0.18)
    sway = math.sin(t * 3) * thick * 0.15
    tail = QPainterPath()
    tail.moveTo(P(hx - thick * 0.45, y))
    tail.lineTo(P(hx + thick * 0.45, y))
    tail.lineTo(P(hx + thick * 0.4 + side * thick * 0.5 + sway, y + thick * 2.6))
    tail.lineTo(P(hx - thick * 0.5 + side * thick * 0.5 + sway, y + thick * 2.5))
    tail.closeSubpath()
    p.setBrush(main)
    p.drawPath(tail)


def _blush(p, P, an, s) -> None:
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(255, 120, 140, 110))
    for (ex, ey, ew, eh) in an["eyes"]:
        c = P(ex + ew / 2, ey + eh * 1.55)
        p.drawEllipse(c, ew * s * 0.55, eh * s * 0.3)


def _glasses(p, P, an, s, kind, facing) -> None:
    eyes = an["eyes"]
    lenses = []
    for (ex, ey, ew, eh) in eyes:
        cx, cy = ex + ew / 2, ey + eh / 2
        rad = max(ew, eh) * 0.78
        lenses.append((P(cx, cy), rad * s))
    frame = QColor(40, 35, 30)
    if kind == "sun":
        p.setPen(QPen(frame, max(1.2, 1.6 * s / 0.6)))
        p.setBrush(QColor(25, 25, 35, 235))
        for c, rad in lenses:
            p.drawRoundedRect(QRectF(c.x() - rad * 1.1, c.y() - rad * 0.8, rad * 2.2, rad * 1.6), rad * 0.5, rad * 0.5)
        p.setPen(QPen(QColor(255, 255, 255, 140), max(1.0, rad * 0.18)))
        for c, rad in lenses:   # 反光
            p.drawLine(QPointF(c.x() - rad * 0.6, c.y() - rad * 0.3), QPointF(c.x() - rad * 0.2, c.y() - rad * 0.55))
    elif kind == "round":
        p.setPen(QPen(QColor(120, 80, 40), max(1.2, 1.8 * s / 0.6)))
        p.setBrush(QColor(200, 230, 255, 50))
        for c, rad in lenses:
            p.drawEllipse(c, rad, rad)
    else:  # heart
        p.setPen(QPen(QColor(200, 30, 80), max(1.2, 1.4 * s / 0.6)))
        p.setBrush(QColor(255, 60, 120, 200))
        for c, rad in lenses:
            p.drawPath(_heart(c, rad * 1.15))
    # 鼻梁 / 镜腿
    p.setPen(QPen(frame if kind != "heart" else QColor(200, 30, 80), max(1.2, 1.6 * s / 0.6)))
    if len(lenses) == 2:
        (c1, r1), (c2, r2) = lenses
        p.drawLine(QPointF(c1.x() + r1 * 0.9, c1.y() - r1 * 0.2), QPointF(c2.x() - r2 * 0.9, c2.y() - r2 * 0.2))
    elif lenses and facing:
        c, rad = lenses[0]
        p.drawLine(QPointF(c.x() - facing * rad, c.y()), QPointF(c.x() - facing * rad * 3.2, c.y() + rad * 0.2))


def _heart(c: QPointF, r: float) -> QPainterPath:
    path = QPainterPath()
    path.moveTo(c.x(), c.y() + r * 0.9)
    path.cubicTo(c.x() - r * 1.5, c.y() - r * 0.1, c.x() - r * 0.7, c.y() - r * 1.2, c.x(), c.y() - r * 0.45)
    path.cubicTo(c.x() + r * 0.7, c.y() - r * 1.2, c.x() + r * 1.5, c.y() - r * 0.1, c.x(), c.y() + r * 0.9)
    return path


def _hat(p, P, an, s, kind, facing, t) -> None:
    tx, ty = an["top"]
    hw = an["head_w"]
    base = P(tx, ty + hw * 0.1)          # 帽子底边稍微压进头里
    W = hw * s
    tilt = -10 * facing if facing else -8
    p.save()
    p.translate(base)
    p.rotate(tilt)
    if kind == "party":
        h = W * 0.95
        cone = QPainterPath()
        cone.moveTo(-W * 0.32, 0)
        cone.lineTo(W * 0.32, 0)
        cone.lineTo(0, -h)
        cone.closeSubpath()
        p.setPen(QPen(QColor(150, 60, 160), 1.2))
        p.setBrush(QColor(170, 110, 230))
        p.drawPath(cone)
        p.save()
        p.setClipPath(cone)
        p.setPen(QPen(QColor(255, 220, 90), max(2.0, W * 0.1)))
        for k in range(1, 4):
            y = -h * k / 4
            p.drawLine(QPointF(-W, y + W * 0.15), QPointF(W, y - W * 0.15))
        p.restore()
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(255, 90, 120))
        p.drawEllipse(QPointF(0, -h), W * 0.11, W * 0.11)
    elif kind == "crown":
        w2, h = W * 0.3, W * 0.38
        crown = QPolygonF([QPointF(-w2, 0), QPointF(-w2, -h * 0.75), QPointF(-w2 * 0.5, -h * 0.35),
                           QPointF(0, -h), QPointF(w2 * 0.5, -h * 0.35), QPointF(w2, -h * 0.75), QPointF(w2, 0)])
        p.setPen(QPen(QColor(180, 130, 20), 1.3))
        p.setBrush(QColor(255, 205, 60))
        p.drawPolygon(crown)
        p.setPen(Qt.NoPen)
        for gx, gc in ((-w2 * 0.55, QColor(80, 160, 255)), (0, QColor(240, 60, 90)), (w2 * 0.55, QColor(80, 200, 120))):
            p.setBrush(gc)
            p.drawEllipse(QPointF(gx, -h * 0.2), W * 0.045, W * 0.045)
    elif kind == "bow":
        # 戴在头顶一侧
        p.translate(W * 0.22, W * 0.05)
        wing = W * 0.22
        p.setPen(QPen(QColor(200, 60, 110), 1.2))
        p.setBrush(QColor(255, 120, 170))
        for sgn in (-1, 1):
            path = QPainterPath()
            path.moveTo(0, 0)
            path.cubicTo(sgn * wing * 1.2, -wing * 0.9, sgn * wing * 1.4, wing * 0.9, 0, 0)
            p.drawPath(path)
        p.setBrush(QColor(230, 80, 140))
        p.drawEllipse(QPointF(0, 0), wing * 0.25, wing * 0.25)
    elif kind == "beret":
        p.setPen(QPen(QColor(110, 20, 30), 1.2))
        p.setBrush(QColor(170, 35, 50))
        p.drawEllipse(QPointF(W * 0.05, -W * 0.08), W * 0.42, W * 0.2)
        p.drawLine(QPointF(W * 0.05, -W * 0.27), QPointF(W * 0.1, -W * 0.37))
    elif kind == "witch":
        h = W * 1.05
        brim = QRectF(-W * 0.6, -W * 0.16, W * 1.2, W * 0.17)   # 帽檐高一点，别挡眼睛
        cone = QPainterPath()
        cone.moveTo(-W * 0.3, 0)
        cone.lineTo(W * 0.3, 0)
        cone.cubicTo(W * 0.15, -h * 0.5, W * 0.25, -h * 0.8, -W * 0.15 + math.sin(t * 2) * W * 0.03, -h)
        cone.closeSubpath()
        p.setPen(QPen(QColor(30, 20, 50), 1.2))
        p.setBrush(QColor(70, 50, 120))
        p.drawPath(cone)
        p.drawEllipse(brim)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(255, 210, 80))
        p.drawRect(QRectF(-W * 0.3, -W * 0.14, W * 0.6, W * 0.09))
    p.restore()


def random_outfit() -> dict:
    return {"hat": random.choice(list(HATS)), "glasses": random.choice(list(GLASSES)),
            "scarf": random.choice(list(SCARVES)), "blush": random.random() < 0.5}
