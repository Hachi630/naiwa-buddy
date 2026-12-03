"""装扮系统：帽子、眼镜、围巾、腮红。

配件都是用代码画的（不需要图片），戴在奶蛙身上会跟着动作走：
每张姿势图（包括大笑动画的每一帧）都会自动找出"头顶""眼睛""脖子"的位置（锚点）。
"""
import math
import random

import numpy as np

import clothes
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QImage, QPainter, QPainterPath, QPen, QPolygonF

HATS = {"none": "不戴", "party": "派对帽", "crown": "小皇冠", "bow": "蝴蝶结", "beret": "贝雷帽", "witch": "魔法帽",
        "chef": "厨师帽", "tophat": "绅士礼帽", "cat": "猫耳朵", "bunny": "兔耳朵", "santa": "圣诞帽",
        "flowers": "花环", "halo": "天使光环", "straw": "草帽", "sprout": "头顶小草", "ponytail": "高马尾",
        "g_tiara": "水晶头冠（素材）"}
# 素材帽子：(文件名, 染色, 宽度是头宽的几倍, 往头里压多少（占图高）)
IMAGE_HATS = {"g_tiara": ("glitch_tiara", None, 1.05, 0.12)}
GLASSES = {"none": "不戴", "sun": "墨镜", "round": "圆框眼镜", "heart": "爱心眼镜", "star": "星星眼镜",
           "monocle": "单片眼镜", "pixel": "像素墨镜"}
SCARVES = {"none": "不戴", "red": "红围巾", "blue": "蓝围巾", "stripe": "条纹围巾", "bowtie": "小领结",
           "bell": "铃铛项圈", "pearls": "珍珠项链", "cape": "超人披风"}
DRESSES = clothes.DRESSES
FACES = {"none": "没有", "mustache": "小胡子", "whiskers": "猫胡须", "bandaid": "创可贴", "sparkle": "星星贴纸"}
DEFAULT_OUTFIT = {"dress": "none", "hat": "none", "glasses": "none", "scarf": "none", "face": "none",
                  "blush": False}

# 整套搭配
PRESETS = {
    "魔法少女": {"dress": "magical", "hat": "witch", "glasses": "star", "scarf": "none", "face": "sparkle",
             "blush": True},
    "女仆": {"dress": "maid", "hat": "bow", "glasses": "none", "scarf": "none", "face": "none", "blush": True},
    "水手服": {"dress": "sailor", "hat": "none", "glasses": "none", "scarf": "none", "face": "none", "blush": True},
    "巫女": {"dress": "miko", "hat": "flowers", "glasses": "none", "scarf": "none", "face": "none", "blush": True},
    "哥特萝莉": {"dress": "gothic", "hat": "bow", "glasses": "none", "scarf": "none", "face": "none",
             "blush": False},
    "芭蕾": {"dress": "tutu", "hat": "crown", "glasses": "none", "scarf": "pearls", "face": "none", "blush": True},
    "绅士": {"hat": "tophat", "glasses": "monocle", "scarf": "bowtie", "face": "mustache", "blush": False},
    "大厨": {"hat": "chef", "glasses": "none", "scarf": "red", "face": "mustache", "blush": False},
    "猫猫": {"hat": "cat", "glasses": "none", "scarf": "bell", "face": "whiskers", "blush": True},
    "圣诞": {"hat": "santa", "glasses": "round", "scarf": "stripe", "face": "none", "blush": True},
    "度假": {"dress": "floral", "hat": "straw", "glasses": "sun", "scarf": "none", "face": "none", "blush": False},
    "天使": {"hat": "halo", "glasses": "none", "scarf": "pearls", "face": "none", "blush": True},
    "超级英雄": {"hat": "none", "glasses": "pixel", "scarf": "cape", "face": "bandaid", "blush": False},
    "不知火舞": {"dress": "kunoichi", "hat": "ponytail", "glasses": "none", "scarf": "none", "face": "none",
             "blush": True},
    "公主（素材）": {"dress": "g_gown", "hat": "g_tiara", "glasses": "none", "scarf": "pearls", "face": "none",
               "blush": True},
    "派对": {"hat": "party", "glasses": "heart", "scarf": "none", "face": "sparkle", "blush": True},
}

CATEGORIES = (("dress", "衣服", DRESSES), ("hat", "帽子", HATS), ("glasses", "眼镜", GLASSES), ("scarf", "颈饰", SCARVES), ("face", "脸上", FACES))


def is_bare(o: dict) -> bool:
    return all(o.get(k, "none") in ("none", False) for k in DEFAULT_OUTFIT)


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


def anchors(img: QImage, neck_ratio: float = 0.19, hd: QImage | None = None) -> dict:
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
    body = clothes.body_anchors(al, top_x, neck_y)
    # 伸出去的手（练功姿势）：上半身最靠右/左、明显超出头的那个点，用来拿扇子
    hand = None
    upper = al[: int(h * 0.3)] > 128      # 只看肩膀以上：举起来的手
    cols = np.nonzero(upper.any(axis=0))[0]
    if len(cols):
        for xe in (int(cols[-1]), int(cols[0])):
            if abs(xe - top_x) > head_w * 1.8:
                ys = np.nonzero(upper[:, xe])[0]
                hand = (float(xe), float(ys.mean()), 1.0 if xe > top_x else -1.0)
                break
    return {"top": (top_x, float(y0)), "head_w": head_w, "eyes": eyes,
            "neck_y": float(neck_y), "neck": (float(neck_span[0]), float(neck_span[1])), **body,
            "mask": clothes.silhouette(hd if hd is not None else img),
            "mask_scale": (img.width() / hd.width()) if hd is not None else 1.0, "hand": hand}


# ---------- 画 ----------
def draw(p: QPainter, origin: QPointF, an: dict, s: float, outfit: dict, facing: int = 0, t: float = 0.0,
         back: bool = False, only: str | None = None) -> None:
    """在已经变换好的坐标系里画配件。origin = 图片左上角，s = 图片缩放，facing：-1 朝左 / 1 朝右 / 0 正面。

    back：背对着你（领结、铃铛这些挂在胸前的东西就看不到了）。
    only："dress" 只画衣服，"acc" 只画衣服以外的配件（拆成部件时，手臂要夹在两者中间画）。
    """
    def P(x: float, y: float) -> QPointF:
        return QPointF(origin.x() + x * s, origin.y() + y * s)

    p.save()
    p.setRenderHint(QPainter.Antialiasing)
    if outfit.get("dress", "none") != "none" and "crotch_y" in an and only != "acc":
        clothes.draw(p, origin, an, s, outfit["dress"], facing, t, back)
    if only == "dress":
        p.restore()
        return
    neck = outfit.get("scarf", "none")
    if neck in ("red", "blue", "stripe"):
        _scarf(p, P, an, s, neck, facing, t)
    elif neck != "none" and neck in SCARVES:
        _neckwear(p, P, an, s, neck, facing, t, back)
    if outfit.get("blush") and an["eyes"]:
        _blush(p, P, an, s)
    if outfit.get("face", "none") != "none" and an["eyes"]:
        _face(p, P, an, s, outfit["face"], facing)
    if outfit.get("glasses", "none") != "none" and an["eyes"]:
        _glasses(p, P, an, s, outfit["glasses"], facing)
    if outfit.get("hat", "none") not in ("none", "ponytail"):
        _hat(p, P, an, s, outfit["hat"], facing, t)
    if outfit.get("dress") == "kunoichi" and an.get("hand"):
        _fan(p, P, an, s, t)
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
    elif kind == "heart":
        p.setPen(QPen(QColor(200, 30, 80), max(1.2, 1.4 * s / 0.6)))
        p.setBrush(QColor(255, 60, 120, 200))
        for c, rad in lenses:
            p.drawPath(_heart(c, rad * 1.15))
    elif kind == "star":
        p.setPen(QPen(QColor(210, 150, 20), max(1.2, 1.4 * s / 0.6)))
        p.setBrush(QColor(255, 215, 70, 215))
        for c, rad in lenses:
            p.drawPolygon(_star(c, rad * 1.35, rad * 0.62))
        frame = QColor(210, 150, 20)
    elif kind == "monocle":
        c, rad = lenses[-1]           # 只戴一边
        gold = QColor(200, 160, 60)
        p.setPen(QPen(gold, max(1.4, 2.0 * s / 0.6)))
        p.setBrush(QColor(220, 240, 255, 60))
        p.drawEllipse(c, rad, rad)
        chain = QPainterPath()
        chain.moveTo(c.x() + rad * 0.7, c.y() + rad * 0.7)
        chain.cubicTo(c.x() + rad * 1.4, c.y() + rad * 2.5, c.x() + rad * 0.4, c.y() + rad * 3.2,
                      c.x() + rad * 1.2, c.y() + rad * 4.2)
        p.setPen(QPen(gold, max(1.0, 1.1 * s / 0.6), Qt.DotLine))
        p.setBrush(Qt.NoBrush)
        p.drawPath(chain)
        return
    else:  # pixel：像素风墨镜
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(15, 15, 15))
        for c, rad in lenses:
            u = rad * 0.42
            x0, y0 = c.x() - u * 2.5, c.y() - u * 1.2
            for row, cells in enumerate(((0, 5), (0, 5), (1, 4))):
                p.drawRect(QRectF(x0 + cells[0] * u, y0 + row * u, (cells[1] - cells[0]) * u, u))
            p.setBrush(QColor(255, 255, 255))
            p.drawRect(QRectF(x0 + u, y0, u, u))
            p.drawRect(QRectF(x0 + u * 2, y0 + u, u, u))
            p.setBrush(QColor(15, 15, 15))
        frame = QColor(15, 15, 15)
    # 鼻梁 / 镜腿
    p.setPen(QPen(frame if kind != "heart" else QColor(200, 30, 80),
                  max(2.0, 2.6 * s / 0.6) if kind == "pixel" else max(1.2, 1.6 * s / 0.6)))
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


def _star(c: QPointF, r_out: float, r_in: float, n: int = 5, rot: float = -90) -> QPolygonF:
    pts = []
    for i in range(n * 2):
        a = math.radians(rot + i * 180 / n)
        r = r_out if i % 2 == 0 else r_in
        pts.append(QPointF(c.x() + r * math.cos(a), c.y() + r * math.sin(a)))
    return QPolygonF(pts)


def _face_point(an) -> tuple[float, float, float, float]:
    """嘴巴上方（人中）的位置、眼睛平均宽高（原图像素）。"""
    eyes = an["eyes"]
    cx = sum(e[0] + e[2] / 2 for e in eyes) / len(eyes)
    ew = sum(e[2] for e in eyes) / len(eyes)
    eh = sum(e[3] for e in eyes) / len(eyes)
    bottom = max(e[1] + e[3] for e in eyes)
    return cx, bottom, ew, eh


def _face(p, P, an, s, kind, facing) -> None:
    cx, bottom, ew, eh = _face_point(an)
    if len(an["eyes"]) == 1 and facing:
        cx += facing * ew * 0.7         # 侧面：脸朝前挪一点
    if kind == "mustache":
        c = P(cx, bottom + eh * 0.85)
        w = ew * s * (1.1 if len(an["eyes"]) == 2 else 0.8)
        path = QPainterPath()
        for sgn in (-1, 1):
            path.moveTo(c)
            path.cubicTo(c.x() + sgn * w * 0.5, c.y() - w * 0.35, c.x() + sgn * w * 1.0, c.y() + w * 0.1,
                         c.x() + sgn * w * 1.15, c.y() - w * 0.2)
            path.cubicTo(c.x() + sgn * w * 0.95, c.y() + w * 0.35, c.x() + sgn * w * 0.35, c.y() + w * 0.25,
                         c.x(), c.y())
        p.setPen(QPen(QColor(40, 25, 15), 1.0))
        p.setBrush(QColor(70, 45, 25))
        p.drawPath(path)
    elif kind == "whiskers":
        p.setPen(QPen(QColor(60, 50, 45), max(1.0, 1.3 * s / 0.6)))
        for (ex, ey, ew_, eh_) in an["eyes"]:
            ox = ex + ew_ / 2
            sgn = -1 if ox < cx or (len(an["eyes"]) == 1 and facing > 0) else 1
            base = P(ox + sgn * ew_ * 0.5, ey + eh_ * 1.7)
            L = ew_ * s * 1.3
            for k in (-1, 0, 1):
                p.drawLine(base, QPointF(base.x() + sgn * L, base.y() + k * L * 0.25))
    elif kind == "bandaid":
        ex, ey, ew_, eh_ = an["eyes"][0]
        c = P(ex + ew_ * 0.2, ey + eh_ * 1.7)
        p.save()
        p.translate(c)
        p.rotate(-25)
        w, h = ew_ * s * 1.3, ew_ * s * 0.45
        p.setPen(QPen(QColor(190, 140, 100), 1.0))
        p.setBrush(QColor(245, 200, 160))
        p.drawRoundedRect(QRectF(-w / 2, -h / 2, w, h), h / 2, h / 2)
        p.setBrush(QColor(230, 175, 135))
        p.drawRect(QRectF(-w * 0.17, -h / 2, w * 0.34, h))
        p.restore()
    elif kind == "sparkle":
        ex, ey, ew_, eh_ = an["eyes"][-1]
        c = P(ex + ew_ * 0.9, ey + eh_ * 1.75)
        p.setPen(QPen(QColor(230, 160, 20), 1.0))
        p.setBrush(QColor(255, 215, 60))
        p.drawPolygon(_star(c, ew_ * s * 0.75, ew_ * s * 0.32))


def _neckwear(p, P, an, s, kind, facing, t, back=False) -> None:
    l, r = an["neck"]
    y = an["neck_y"]
    mid = (l + r) / 2 + (r - l) * 0.18 * facing
    W = (r - l) * s
    c = P(mid, y)
    if kind == "bowtie":
        if back:
            return
        w, h = W * 0.2, W * 0.12
        p.setPen(QPen(QColor(120, 10, 30), 1.1))
        p.setBrush(QColor(200, 30, 60))
        for sgn in (-1, 1):
            p.drawPolygon(QPolygonF([c, QPointF(c.x() + sgn * w, c.y() - h), QPointF(c.x() + sgn * w, c.y() + h)]))
        p.drawEllipse(c, h * 0.45, h * 0.45)
    elif kind == "bell":
        band = QPainterPath()
        th = max(3.0, (r - l) * 0.06) * s
        band.addRoundedRect(QRectF(P(l, y - (r - l) * 0.03), P(r, y + (r - l) * 0.03)), th / 2, th / 2)
        p.setPen(QPen(QColor(150, 20, 30), 1.0))
        p.setBrush(QColor(220, 50, 60))
        p.drawPath(band)
        if back:
            return
        sw = math.sin(t * 4) * W * 0.01
        b = QPointF(c.x() + sw, c.y() + W * 0.08)
        p.setPen(QPen(QColor(170, 120, 20), 1.1))
        p.setBrush(QColor(255, 205, 50))
        p.drawEllipse(b, W * 0.075, W * 0.075)
        p.drawLine(QPointF(b.x() - W * 0.06, b.y()), QPointF(b.x() + W * 0.06, b.y()))
        p.setBrush(QColor(90, 60, 10))
        p.drawEllipse(QPointF(b.x(), b.y() + W * 0.035), W * 0.015, W * 0.015)
    elif kind == "pearls":
        n = 11
        p.setPen(QPen(QColor(200, 195, 190), 0.8))
        for i in range(n):
            k = i / (n - 1)
            x = l + (r - l) * (0.08 + 0.84 * k)
            dy = math.sin(k * math.pi) * (r - l) * 0.12
            q = P(x, y - (r - l) * 0.02 + dy)
            p.setBrush(QColor(252, 250, 245))
            p.drawEllipse(q, W * 0.032, W * 0.032)
            p.setBrush(QColor(255, 255, 255, 220))
            p.drawEllipse(QPointF(q.x() - W * 0.01, q.y() - W * 0.01), W * 0.01, W * 0.01)
    elif kind == "cape":       # 披风本体画在身后（draw_back），这里只画领口和扣子
        p.setPen(QPen(QColor(130, 10, 20), 1.1))
        p.setBrush(QColor(210, 30, 40))
        p.drawRoundedRect(QRectF(P(l, y - (r - l) * 0.04), P(r, y + (r - l) * 0.04)), 3, 3)
        if not back:
            p.setPen(QPen(QColor(170, 120, 20), 1.0))
            p.setBrush(QColor(255, 205, 50))
            p.drawEllipse(c, W * 0.05, W * 0.05)


def draw_back(p: QPainter, origin: QPointF, an: dict, s: float, outfit: dict, facing: int = 0, t: float = 0.0,
              size: tuple[float, float] = (0, 0)) -> None:
    """画在奶蛙身后的东西（披风、马尾）。在画奶蛙之前调用。size = 原图宽高。"""
    if outfit.get("hat") == "ponytail":
        _ponytail(p, origin, an, s, facing, t)
    if outfit.get("scarf") != "cape":
        return
    l, r = an["neck"]
    y = an["neck_y"]
    h_img = size[1] or (y * 4)

    def P(x: float, yy: float) -> QPointF:
        return QPointF(origin.x() + x * s, origin.y() + yy * s)

    w = r - l
    flow = -facing * w * 0.55          # 走路时往身后飘
    wave = math.sin(t * 5) * w * 0.06
    bottom = min(h_img * 0.88, y + w * 2.6)
    path = QPainterPath()
    path.moveTo(P(l + w * 0.05, y))
    path.lineTo(P(r - w * 0.05, y))
    path.cubicTo(P(r + w * 0.25 + flow * 0.3, y + w * 0.8), P(r + w * 0.35 + flow, bottom - w * 0.4),
                 P(r + w * 0.3 + flow + wave, bottom))
    path.lineTo(P(l - w * 0.3 + flow - wave, bottom))
    path.cubicTo(P(l - w * 0.35 + flow, bottom - w * 0.4), P(l - w * 0.25 + flow * 0.3, y + w * 0.8),
                 P(l + w * 0.05, y))
    p.save()
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(QPen(QColor(130, 10, 20), 1.2))
    p.setBrush(QColor(200, 30, 40))
    p.drawPath(path)
    p.restore()


def _hat(p, P, an, s, kind, facing, t) -> None:
    tx, ty = an["top"]
    hw = an["head_w"]
    base = P(tx, ty + hw * 0.1)          # 帽子底边稍微压进头里
    W = hw * s
    tilt = -10 * facing if facing else -8
    p.save()
    p.translate(base)
    p.rotate(tilt)
    if kind in IMAGE_HATS:
        name, rgb, k, sink = IMAGE_HATS[kind]
        pix = clothes.tinted(name, rgb)
        w = W * k
        h = w * pix.height() / pix.width()
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        p.drawPixmap(QRectF(-w / 2, -h * (1 - sink) - W * 0.1, w, h), pix, QRectF(pix.rect()))
    elif kind == "party":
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
    elif kind == "chef":
        p.setPen(QPen(QColor(170, 170, 175), 1.2))
        p.setBrush(QColor(252, 252, 252))
        puff = QPainterPath()
        for x, y, r in ((-W * 0.2, -W * 0.36, W * 0.2), (W * 0.2, -W * 0.36, W * 0.2), (0, -W * 0.48, W * 0.24)):
            puff.addEllipse(QPointF(x, y), r, r)
        puff.addRect(QRectF(-W * 0.3, -W * 0.36, W * 0.6, W * 0.2))
        puff.setFillRule(Qt.WindingFill)
        p.drawPath(puff.simplified())
        p.drawRoundedRect(QRectF(-W * 0.32, -W * 0.2, W * 0.64, W * 0.2), 3, 3)
    elif kind == "tophat":
        p.setPen(QPen(QColor(10, 10, 10), 1.2))
        p.setBrush(QColor(35, 35, 40))
        p.drawRect(QRectF(-W * 0.24, -W * 0.62, W * 0.48, W * 0.58))
        p.drawEllipse(QRectF(-W * 0.42, -W * 0.1, W * 0.84, W * 0.14))
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(190, 30, 50))
        p.drawRect(QRectF(-W * 0.24, -W * 0.2, W * 0.48, W * 0.09))
    elif kind in ("cat", "bunny"):
        for sgn in (-1, 1):
            p.save()
            if kind == "cat":
                p.translate(sgn * W * 0.27, W * 0.04)
                p.rotate(sgn * 14)
                outer = QPolygonF([QPointF(-W * 0.15, 0), QPointF(W * 0.15, 0), QPointF(0, -W * 0.34)])
                inner = QPolygonF([QPointF(-W * 0.08, -W * 0.03), QPointF(W * 0.08, -W * 0.03), QPointF(0, -W * 0.24)])
                p.setPen(QPen(QColor(60, 50, 50), 1.2))
                p.setBrush(QColor(90, 80, 80))
                p.drawPolygon(outer)
                p.setPen(Qt.NoPen)
                p.setBrush(QColor(255, 160, 180))
                p.drawPolygon(inner)
            else:
                p.translate(sgn * W * 0.15, -W * 0.02)
                p.rotate(sgn * (12 + math.sin(t * 2 + sgn) * 4))
                p.setPen(QPen(QColor(190, 185, 190), 1.2))
                p.setBrush(QColor(250, 250, 252))
                p.drawEllipse(QRectF(-W * 0.09, -W * 0.62, W * 0.18, W * 0.62))
                p.setPen(Qt.NoPen)
                p.setBrush(QColor(255, 175, 195))
                p.drawEllipse(QRectF(-W * 0.045, -W * 0.54, W * 0.09, W * 0.46))
            p.restore()
    elif kind == "santa":
        cone = QPainterPath()
        cone.moveTo(-W * 0.34, -W * 0.05)
        cone.lineTo(W * 0.34, -W * 0.05)
        cone.cubicTo(W * 0.2, -W * 0.5, W * 0.4, -W * 0.6, W * 0.55, -W * 0.38)
        cone.cubicTo(W * 0.2, -W * 0.7, -W * 0.25, -W * 0.45, -W * 0.34, -W * 0.05)
        p.setPen(QPen(QColor(140, 15, 25), 1.2))
        p.setBrush(QColor(215, 35, 45))
        p.drawPath(cone)
        p.setPen(QPen(QColor(210, 210, 215), 1.0))
        p.setBrush(QColor(252, 252, 252))
        p.drawRoundedRect(QRectF(-W * 0.38, -W * 0.13, W * 0.76, W * 0.15), W * 0.07, W * 0.07)
        p.drawEllipse(QPointF(W * 0.55, -W * 0.38), W * 0.09, W * 0.09)
    elif kind == "flowers":
        cols = (QColor(255, 130, 160), QColor(255, 215, 80), QColor(170, 140, 255), QColor(255, 255, 255),
                QColor(120, 200, 255))
        p.setPen(QPen(QColor(80, 150, 70), max(1.5, W * 0.03)))
        p.setBrush(Qt.NoBrush)
        p.drawArc(QRectF(-W * 0.44, -W * 0.16, W * 0.88, W * 0.3), 0, 180 * 16)
        for i in range(5):
            k = (i / 4) * 2 - 1
            fc = QPointF(k * W * 0.4, -W * 0.01 - (1 - k * k) * W * 0.14)
            p.setPen(Qt.NoPen)
            p.setBrush(cols[i])
            for j in range(5):
                a = j * 2 * math.pi / 5
                p.drawEllipse(QPointF(fc.x() + math.cos(a) * W * 0.045, fc.y() + math.sin(a) * W * 0.045),
                              W * 0.04, W * 0.04)
            p.setBrush(QColor(255, 190, 40))
            p.drawEllipse(fc, W * 0.03, W * 0.03)
    elif kind == "halo":
        p.rotate(-tilt)                 # 光环不歪，飘在头顶上下浮动
        y = -W * 0.32 + math.sin(t * 2.5) * W * 0.03
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor(255, 230, 120, 90), max(5.0, W * 0.1)))
        p.drawEllipse(QRectF(-W * 0.3, y - W * 0.07, W * 0.6, W * 0.14))
        p.setPen(QPen(QColor(255, 200, 40), max(2.0, W * 0.04)))
        p.drawEllipse(QRectF(-W * 0.3, y - W * 0.07, W * 0.6, W * 0.14))
    elif kind == "straw":
        p.translate(0, -W * 0.08)        # 帽檐别压到眼睛
        p.setPen(QPen(QColor(170, 120, 40), 1.2))
        p.setBrush(QColor(240, 205, 120))
        p.drawEllipse(QRectF(-W * 0.65, -W * 0.14, W * 1.3, W * 0.22))
        dome = QPainterPath()
        dome.moveTo(-W * 0.3, -W * 0.06)
        dome.cubicTo(-W * 0.3, -W * 0.45, W * 0.3, -W * 0.45, W * 0.3, -W * 0.06)
        dome.closeSubpath()
        p.drawPath(dome)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(220, 60, 60))
        p.drawRect(QRectF(-W * 0.3, -W * 0.16, W * 0.6, W * 0.08))
    elif kind == "sprout":
        sway = math.sin(t * 3) * 6
        p.rotate(sway)
        p.setPen(QPen(QColor(70, 140, 60), max(2.0, W * 0.035)))
        p.drawLine(QPointF(0, W * 0.02), QPointF(0, -W * 0.28))
        p.setPen(QPen(QColor(60, 120, 50), 1.0))
        p.setBrush(QColor(120, 200, 90))
        for sgn in (-1, 1):
            leaf = QPainterPath()
            leaf.moveTo(0, -W * 0.27)
            leaf.cubicTo(sgn * W * 0.08, -W * 0.42, sgn * W * 0.24, -W * 0.38, sgn * W * 0.26, -W * 0.3)
            leaf.cubicTo(sgn * W * 0.2, -W * 0.22, sgn * W * 0.07, -W * 0.22, 0, -W * 0.27)
            p.drawPath(leaf)
    p.restore()


def random_outfit() -> dict:
    return {"dress": random.choice(list(DRESSES)), "hat": random.choice(list(HATS)), "glasses": random.choice(list(GLASSES)),
            "scarf": random.choice(list(SCARVES)), "face": random.choice(list(FACES)),
            "blush": random.random() < 0.5}


# ---------- 不知火舞风：高马尾、折扇 ----------
def _ponytail(p: QPainter, origin: QPointF, an: dict, s: float, facing: int, t: float) -> None:
    """头顶后面扎一束长马尾，会甩。画在奶蛙身后（正面、侧面看是从脑后露出来）。"""
    tx, ty = an["top"]
    hw = an["head_w"]

    def P(x: float, y: float) -> QPointF:
        return QPointF(origin.x() + x * s, origin.y() + y * s)

    side = -facing if facing else 1                  # 正面时甩向右边，侧面时甩向身后
    swing = math.sin(t * 2.6) * hw * 0.12
    root = (tx - facing * hw * 0.18, ty + hw * 0.02)
    end = (root[0] + side * hw * 1.15 + swing, root[1] + hw * 2.4)
    c1 = (root[0] + side * hw * 0.75, root[1] - hw * 0.25)
    c2 = (end[0] + side * hw * 0.35 - swing, end[1] - hw * 1.1)
    w0 = hw * 0.55
    path = QPainterPath(P(root[0] - w0 / 2, root[1]))
    path.cubicTo(P(c1[0] - w0 / 2, c1[1] - w0 * 0.4), P(c2[0] - w0 * 0.3, c2[1]), P(*end))
    path.cubicTo(P(c2[0] + w0 * 0.6, c2[1] + w0 * 0.2), P(c1[0] + w0 * 0.6, c1[1] + w0 * 0.6),
                 P(root[0] + w0 / 2, root[1]))
    path.closeSubpath()
    p.save()
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(QPen(QColor(45, 25, 18), 1.0))
    p.setBrush(QColor(92, 52, 36))
    p.drawPath(path)
    p.setPen(QPen(QColor(150, 95, 65), max(1.0, 1.2 * s / 0.6)))   # 头发的光泽
    hl = QPainterPath(P(root[0], root[1] + hw * 0.1))
    hl.cubicTo(P(c1[0], c1[1] + hw * 0.15), P(c2[0], c2[1]), P(end[0] - side * hw * 0.08, end[1] - hw * 0.3))
    p.setBrush(Qt.NoBrush)
    p.drawPath(hl)
    # 白色发带：在头顶后面打个结，两条带子垂下来
    p.setPen(QPen(QColor(200, 200, 205), 0.8))
    p.setBrush(QColor(255, 255, 255))
    knot = P(root[0] + side * hw * 0.05, root[1] - hw * 0.05)
    W = hw * s
    for sgn in (-1, 1):
        wing = QPainterPath(knot)
        wing.cubicTo(QPointF(knot.x() + sgn * W * 0.25, knot.y() - W * 0.25),
                     QPointF(knot.x() + sgn * W * 0.32, knot.y() + W * 0.12), knot)
        p.drawPath(wing)
    for k in (0.0, 0.12):
        p.drawPolygon(QPolygonF([knot, QPointF(knot.x() + side * W * (0.18 + k) + swing * s * 0.5,
                                               knot.y() + W * (0.45 - k)),
                                 QPointF(knot.x() + side * W * (0.08 + k) + swing * s * 0.5,
                                         knot.y() + W * (0.48 - k))]))
    p.drawEllipse(knot, W * 0.06, W * 0.06)
    p.restore()


def _fan(p: QPainter, P, an: dict, s: float, t: float) -> None:
    """练功时伸出去的手里拿着一把打开的折扇。"""
    hx, hy, dirn = an["hand"]
    c = P(hx - dirn * 3, hy + 2)
    R = an["head_w"] * s * 0.95
    p.save()
    p.translate(c)
    p.rotate(-dirn * 25 + math.sin(t * 3) * 4)
    ribs = 9
    start, span = 200, 140                          # 往上张开的扇形
    for i in range(ribs - 1):
        a0 = start + span * i / (ribs - 1)
        path = QPainterPath(QPointF(0, 0))
        path.arcTo(QRectF(-R, -R, R * 2, R * 2), -a0, -span / (ribs - 1))
        path.closeSubpath()
        p.setPen(QPen(QColor(120, 20, 25), 0.8))
        p.setBrush(QColor(215, 35, 45) if i % 2 == 0 else QColor(245, 245, 245))
        p.drawPath(path)
    p.setPen(Qt.NoPen)                              # 扇面中间一个小圆纹
    p.setBrush(QColor(255, 205, 60))
    p.drawEllipse(QPointF(0, -R * 0.62), R * 0.11, R * 0.11)
    p.setBrush(QColor(60, 35, 20))
    p.drawEllipse(QPointF(0, 0), R * 0.07, R * 0.07)
    p.restore()
