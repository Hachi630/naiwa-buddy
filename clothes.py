"""衣服：上衣 + 小裙子（二次元换装风格）。

上衣按奶蛙自己的轮廓剪出来（用图片的透明度当剪刀），所以每个姿势都贴身；
裙子从屁股那一圈往外蓬开，不剪，会盖在腿上面。
所有坐标都是原图像素（画之前会先把画笔平移、缩放到图片上）。
"""
import math
import random
from pathlib import Path

import numpy as np
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QBitmap, QColor, QImage, QPainter, QPainterPath, QPen, QPixmap, QPolygonF, QRegion

DRESSES = {"none": "不穿", "maid": "女仆装", "sailor": "水手服", "magical": "魔法少女裙", "miko": "巫女服",
           "floral": "碎花连衣裙", "tutu": "芭蕾纱裙", "gothic": "哥特洛丽塔", "kunoichi": "红衣忍者（不知火舞）",
           "g_gown": "晚礼服（素材）"}

# 用下载的 CC0 素材做的衣服（Glitch 游戏公开的美术，见 assets/outfit_src/glitch/LICENSE.txt）
# 原图是灰白色的"染色模板"，画的时候按这里的颜色染色。
IMAGE_DRESSES = {"g_gown": ("glitch_gown", (175, 125, 225))}
IMG_DIR = Path(__file__).resolve().parent / "assets" / "outfit"
_tint_cache: dict = {}


def tinted(name: str, rgb: tuple | None) -> QPixmap:
    """读素材图，按颜色染色（灰度 × 颜色，保留原来的透明度）。"""
    key = (name, rgb)
    if key not in _tint_cache:
        img = QImage(str(IMG_DIR / f"{name}.png")).convertToFormat(QImage.Format_ARGB32_Premultiplied)
        if rgb:
            out = QImage(img)
            p = QPainter(out)
            p.setCompositionMode(QPainter.CompositionMode_Multiply)
            p.fillRect(out.rect(), QColor(*rgb))
            p.setCompositionMode(QPainter.CompositionMode_DestinationIn)
            p.drawImage(0, 0, img)
            p.end()
            img = out
        _tint_cache[key] = QPixmap.fromImage(img)
    return _tint_cache[key]


# ---------- 身体锚点 ----------
def _spans(row: np.ndarray) -> list[tuple[int, int]]:
    xs = np.nonzero(row)[0]
    if not len(xs):
        return []
    parts = np.split(xs, np.nonzero(np.diff(xs) > 1)[0] + 1)
    return [(int(p[0]), int(p[-1])) for p in parts if len(p) >= 4]


def _near(spans: list[tuple[int, int]], x: float) -> tuple[int, int] | None:
    if not spans:
        return None
    return min(spans, key=lambda s: 0 if s[0] <= x <= s[1] else min(abs(s[0] - x), abs(s[1] - x)))


def body_anchors(al: np.ndarray, top_x: float, neck_y: float) -> dict:
    """裆部（两条腿分开的地方）、屁股宽度、腰。al = 透明度数组。"""
    solid = al > 128
    h, w = solid.shape
    crotch = None
    seen_two = False
    for y in range(h - 12, int(h * 0.5), -1):     # 从脚往上找：两条腿合成一个身体的那一行
        n = len(_spans(solid[y]))
        if n >= 2:
            seen_two = True
        elif n == 1 and seen_two:
            crotch = y
            break
    if crotch is None:
        crotch = int(h * 0.70)                     # 侧面只看得到一条腿
    hip = _near(_spans(solid[max(0, crotch - 2)]), top_x) or (top_x - w * 0.3, top_x + w * 0.3)
    hip_c = (hip[0] + hip[1]) / 2
    hip_w = hip[1] - hip[0]
    waist_y = max(neck_y + h * 0.12, crotch - h * 0.13)
    waist = _near(_spans(solid[int(waist_y)]), hip_c) or hip
    if waist[1] - waist[0] > hip_w * 1.05:          # 手臂贴着身体时那一行会很宽
        waist = (hip_c - hip_w * 0.525, hip_c + hip_w * 0.525)
    return {"crotch_y": float(crotch), "hip": (float(hip[0]), float(hip[1])), "waist_y": float(waist_y),
            "waist": (float(waist[0]), float(waist[1])), "img_h": float(h)}


def silhouette(img: QImage) -> QRegion:
    """奶蛙的轮廓（不透明的地方），上衣用它来剪。"""
    mask = img.convertToFormat(QImage.Format_ARGB32).createAlphaMask(Qt.ThresholdAlphaDither)
    return QRegion(QBitmap.fromImage(mask))


def clip_body(p: QPainter, an: dict) -> None:
    """只在奶蛙身上画（轮廓有高清版就用高清版，边缘更平滑）。"""
    k = an.get("mask_scale", 1.0)
    p.scale(k, k)
    p.setClipRegion(an["mask"])
    p.scale(1 / k, 1 / k)


# ---------- 画 ----------
def draw(p: QPainter, origin: QPointF, an: dict, s: float, kind: str, facing: int, t: float, back: bool) -> None:
    p.save()
    p.translate(origin)
    p.scale(s, s)
    p.setRenderHint(QPainter.Antialiasing)
    if kind in IMAGE_DRESSES:
        _image_dress(p, an, kind, facing)
    st = Style.get(kind)
    if st:
        _top(p, an, st, kind, back, facing)
        _skirt(p, an, st, kind, back, facing, t)
    p.restore()


class Style:
    """每件衣服的颜色和裙长（裙长 = 盖过裆部多少，占图高的比例）。"""
    TABLE = {
        "maid": dict(top=(45, 45, 62), skirt=(45, 45, 62), trim=(255, 255, 255), length=0.07, flare=1.45),
        "sailor": dict(top=(250, 250, 252), skirt=(40, 62, 128), trim=(40, 62, 128), length=0.055, flare=1.4),
        "magical": dict(top=(255, 140, 186), skirt=(255, 140, 186), trim=(255, 255, 255), length=0.05,
                        flare=1.6),
        "miko": dict(top=(252, 252, 252), skirt=(205, 40, 50), trim=(205, 40, 50), length=None, flare=1.25),
        "floral": dict(top=(150, 200, 242), skirt=(150, 200, 242), trim=(255, 255, 255), length=0.07, flare=1.45),
        "tutu": dict(top=(255, 170, 200), skirt=(255, 175, 205), trim=(255, 230, 240), length=-0.01, flare=2.0),
        "kunoichi": dict(top=(208, 32, 42), skirt=(208, 32, 42), trim=(255, 255, 255), length=0.03, flare=1.3),
        "gothic": dict(top=(35, 30, 40), skirt=(35, 30, 40), trim=(140, 80, 190), length=0.07, flare=1.5),
    }

    @classmethod
    def get(cls, kind: str) -> dict | None:
        st = cls.TABLE.get(kind)
        return {k: (QColor(*v) if isinstance(v, tuple) else v) for k, v in st.items()} if st else None


def _darker(c: QColor, f: int = 135) -> QColor:
    return c.darker(f)


def _top(p: QPainter, an: dict, st: dict, kind: str, back: bool, facing: int) -> None:
    hl, hr = an["hip"]
    W = hr - hl
    cx = (hl + hr) / 2
    h = an["img_h"]
    ny = an["neck_y"] + (h * 0.06 if kind in ("floral", "tutu") else 0)   # 吊带裙从胸口开始
    wy = an["waist_y"]
    p.save()
    clip_body(p, an)
    body = QPainterPath()
    body.moveTo(cx - W * 1.2, ny)
    body.quadTo(cx, ny + h * (0.035 if not back else 0.0), cx + W * 1.2, ny)   # 领口往下弯一点
    body.lineTo(cx + W * 1.2, wy + 3)
    body.lineTo(cx - W * 1.2, wy + 3)
    body.closeSubpath()
    p.setPen(Qt.NoPen)
    p.setBrush(st["top"])
    p.drawPath(body)
    # 两边暗一点，看起来有立体感
    for sgn in (-1, 1):
        p.setBrush(QColor(0, 0, 0, 28))
        p.drawRect(QRectF(cx + sgn * W * 0.62 - (W * 0.6 if sgn < 0 else 0), ny, W * 0.6, wy - ny + 3))
    # 领口描边
    p.setPen(QPen(_darker(st["top"]), 1.0))
    p.setBrush(Qt.NoBrush)
    neck = QPainterPath()
    neck.moveTo(cx - W * 1.2, ny)
    neck.quadTo(cx, ny + h * (0.035 if not back else 0.0), cx + W * 1.2, ny)
    p.drawPath(neck)
    p.restore()

    fy = ny + h * 0.035                       # 领口最低点
    fx = cx + facing * W * 0.18               # 侧面时胸口往前挪
    if kind == "maid":
        if not back:
            p.setPen(QPen(QColor(200, 200, 210), 0.6))
            p.setBrush(QColor(255, 255, 255))
            for sgn in (-1, 1):                     # 白色小圆领
                p.drawEllipse(QRectF(fx - (W * 0.22 if sgn < 0 else 0), fy - h * 0.015, W * 0.22, h * 0.035))
            p.setBrush(QColor(220, 40, 70))
            p.drawEllipse(QPointF(fx, fy + h * 0.012), W * 0.05, W * 0.05)
    elif kind == "sailor":
        navy = st["trim"]
        if not back:
            for sgn in (-1, 1):                     # V 字水手领
                flap = QPolygonF([QPointF(fx + sgn * W * 0.48, an["neck_y"]), QPointF(fx, fy + h * 0.09),
                                  QPointF(fx + sgn * W * 0.12, an["neck_y"] + h * 0.01)])
                p.setPen(QPen(_darker(navy), 0.8))
                p.setBrush(navy)
                p.drawPolygon(flap)
                p.setPen(QPen(QColor(255, 255, 255), 1.0))
                p.drawLine(QPointF(fx + sgn * W * 0.4, an["neck_y"] + h * 0.005), QPointF(fx + sgn * W * 0.03,
                                                                                         fy + h * 0.075))
            _bow(p, QPointF(fx, fy + h * 0.09), W * 0.2, QColor(220, 40, 60))
        else:                                       # 背后是方形的大领子
            p.setPen(QPen(_darker(navy), 0.8))
            p.setBrush(navy)
            p.drawRect(QRectF(cx - W * 0.45, an["neck_y"], W * 0.9, h * 0.085))
            p.setPen(QPen(QColor(255, 255, 255), 1.0))
            p.setBrush(Qt.NoBrush)
            p.drawRect(QRectF(cx - W * 0.38, an["neck_y"] + h * 0.005, W * 0.76, h * 0.07))
    elif kind == "magical":
        _frill(p, an, cx, W, an["neck_y"] + h * 0.032, QColor(255, 255, 255), 6, 0.9)
        if not back:
            _bow(p, QPointF(fx, fy + h * 0.035), W * 0.32, QColor(230, 55, 115), tails=True)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(255, 215, 70))
            p.drawEllipse(QPointF(fx, fy + h * 0.035), W * 0.045, W * 0.045)
        else:
            _bow(p, QPointF(cx, wy - h * 0.01), W * 0.42, QColor(230, 55, 115), tails=True)
    elif kind == "miko":
        if not back:
            p.setPen(QPen(QColor(200, 200, 205), 0.8))     # 交领
            p.drawLine(QPointF(fx - W * 0.3, an["neck_y"]), QPointF(fx + W * 0.08, fy + h * 0.06))
            p.drawLine(QPointF(fx + W * 0.3, an["neck_y"]), QPointF(fx - W * 0.02, fy + h * 0.035))
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(205, 40, 50))
            for dx in (-0.12, 0.12):                          # 红色的绳结
                p.drawEllipse(QPointF(fx + W * dx, fy + h * 0.07), W * 0.05, W * 0.05)
    elif kind in ("floral", "tutu"):
        if not back or kind == "floral":
            p.setPen(QPen(_darker(st["top"], 115), 1.6))       # 吊带
            for sgn in (-1, 1):
                p.drawLine(QPointF(cx + sgn * W * 0.28, an["neck_y"] - h * 0.005), QPointF(cx + sgn * W * 0.3, ny + 2))
    elif kind == "gothic":
        if not back:
            p.setPen(QPen(st["trim"], 1.0))                     # 胸前交叉绑带
            for k in range(4):
                y1 = fy + h * 0.02 + k * h * 0.022
                p.drawLine(QPointF(fx - W * 0.1, y1), QPointF(fx + W * 0.1, y1 + h * 0.022))
                p.drawLine(QPointF(fx + W * 0.1, y1), QPointF(fx - W * 0.1, y1 + h * 0.022))
        _frill(p, an, cx, W, an["neck_y"] + h * 0.03, st["trim"], 6, 0.9)
    if kind == "kunoichi":
        if not back:
            p.save()
            clip_body(p, an)                                      # 白边别画到身体外面
            p.setPen(QPen(QColor(255, 255, 255), 1.6))          # 交领的白边
            p.drawLine(QPointF(fx - W * 0.42, an["neck_y"]), QPointF(fx + W * 0.05, fy + h * 0.07))
            p.drawLine(QPointF(fx + W * 0.42, an["neck_y"]), QPointF(fx - W * 0.05, fy + h * 0.07))
            p.restore()
        wl, wr = an["waist"]                                   # 白腰带
        p.setPen(QPen(QColor(200, 200, 205), 0.6))
        p.setBrush(QColor(252, 252, 252))
        p.drawRoundedRect(QRectF(wl - 2, wy - h * 0.03, wr - wl + 4, h * 0.035), 2, 2)
    # 腰带
    if kind in ("maid", "magical", "gothic", "miko"):
        band = st["trim"] if kind != "maid" else QColor(255, 255, 255)
        wl, wr = an["waist"]
        p.setPen(Qt.NoPen)
        p.setBrush(band)
        p.drawRoundedRect(QRectF(wl - 1, wy - h * 0.012, wr - wl + 2, h * 0.022), 2, 2)


def _frill(p: QPainter, an: dict, cx: float, W: float, y: float, colour: QColor, n: int, span: float) -> None:
    """一排小荷叶边（领口用）。"""
    p.setPen(QPen(colour.darker(115), 0.5))
    p.setBrush(colour)
    r = W * span / n
    for i in range(n):
        x = cx - W * span / 2 + r * (i + 0.5)
        p.drawEllipse(QPointF(x, y), r * 0.6, r * 0.45)


def _bow(p: QPainter, c: QPointF, w: float, colour: QColor, tails: bool = False) -> None:
    p.setPen(QPen(colour.darker(140), 0.8))
    p.setBrush(colour)
    if tails:
        for sgn in (-1, 1):
            p.drawPolygon(QPolygonF([c, QPointF(c.x() + sgn * w * 0.35, c.y() + w * 0.9),
                                     QPointF(c.x() + sgn * w * 0.1, c.y() + w * 0.8)]))
    for sgn in (-1, 1):
        p.drawPolygon(QPolygonF([c, QPointF(c.x() + sgn * w * 0.5, c.y() - w * 0.3),
                                 QPointF(c.x() + sgn * w * 0.5, c.y() + w * 0.3)]))
    p.drawEllipse(c, w * 0.12, w * 0.12)


def _skirt_path(top_l: QPointF, top_r: QPointF, hem_l: QPointF, hem_r: QPointF, waves: int, depth: float,
                zigzag: bool = False) -> QPainterPath:
    """裙子：上窄下宽，下摆是一排波浪（荷叶边）或锯齿（纱裙）。"""
    path = QPainterPath(top_l)
    path.lineTo(top_r)
    path.quadTo(QPointF(hem_r.x() + (hem_r.x() - top_r.x()) * 0.1, (top_r.y() + hem_r.y()) / 2), hem_r)
    for i in range(waves):
        a = hem_r + (hem_l - hem_r) * (i / waves)
        b = hem_r + (hem_l - hem_r) * ((i + 1) / waves)
        mid = (a + b) / 2
        if zigzag:
            path.lineTo(QPointF(mid.x(), mid.y() + depth))
            path.lineTo(b)
        else:
            path.quadTo(QPointF(mid.x(), mid.y() + depth * 2), b)
    path.quadTo(QPointF(hem_l.x() - (top_l.x() - hem_l.x()) * 0.1, (top_l.y() + hem_l.y()) / 2), top_l)
    return path


def _skirt(p: QPainter, an: dict, st: dict, kind: str, back: bool, facing: int, t: float) -> None:
    h = an["img_h"]
    wl, wr = an["waist"]
    hl, hr = an["hip"]
    W = hr - hl
    cx = (hl + hr) / 2
    wy = an["waist_y"]
    hem_y = (h - 14) if st["length"] is None else an["crotch_y"] + h * st["length"]
    half = W * st["flare"] / 2
    back_shift = -facing * W * 0.1                  # 走路时裙摆往后飘
    sway = math.sin(t * 3) * W * 0.02
    hem_l = QPointF(cx - half + back_shift + sway, hem_y)
    hem_r = QPointF(cx + half + back_shift + sway, hem_y)
    top_l, top_r = QPointF(wl - 1, wy), QPointF(wr + 1, wy)
    waves = max(5, int(W / 9))

    if kind == "tutu":
        # 三层半透明的纱，一层比一层短
        for k, alpha in ((0, 140), (1, 170), (2, 210)):
            yy = an["crotch_y"] - h * 0.01 - k * h * 0.02
            hw = half * (1 - k * 0.12)
            path = _skirt_path(QPointF(wl - 1, wy), QPointF(wr + 1, wy),
                               QPointF(cx - hw + sway, yy), QPointF(cx + hw + sway, yy), waves + 3, h * 0.018,
                               zigzag=True)
            c = QColor(st["skirt"])
            c.setAlpha(alpha)
            p.setPen(QPen(QColor(240, 130, 170, 200), 0.6))
            p.setBrush(c)
            p.drawPath(path)
        return

    # 衬裙 / 蕾丝：比裙子长一点点，从下摆露出来
    if kind in ("maid", "magical", "gothic"):
        lace = QColor(255, 255, 255) if kind != "gothic" else st["trim"]
        under = _skirt_path(top_l, top_r, QPointF(hem_l.x() - 2, hem_y + h * 0.02),
                            QPointF(hem_r.x() + 2, hem_y + h * 0.02), waves + 2, h * 0.008)
        p.setPen(QPen(lace.darker(118), 0.6))
        p.setBrush(lace)
        p.drawPath(under)

    path = _skirt_path(top_l, top_r, hem_l, hem_r, waves, h * (0.0 if kind in ("sailor", "miko") else 0.01))
    p.setPen(QPen(_darker(st["skirt"]), 0.9))
    p.setBrush(st["skirt"])
    p.drawPath(path)

    # 褶子
    if kind in ("sailor", "miko", "maid", "gothic"):
        p.setPen(QPen(_darker(st["skirt"], 120) if kind != "sailor" else QColor(80, 105, 170), 0.8))
        n = 6 if kind != "miko" else 5
        for i in range(1, n):
            k = i / n
            p.drawLine(top_l + (top_r - top_l) * k, hem_l + (hem_r - hem_l) * k)
    if kind == "sailor":
        p.setPen(QPen(QColor(255, 255, 255), 1.0))
        p.drawLine(QPointF(hem_l.x() + 3, hem_y - h * 0.012), QPointF(hem_r.x() - 3, hem_y - h * 0.012))
    if kind == "magical":
        rnd = random.Random(7)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(255, 255, 255, 230))
        for _ in range(7):                       # 小星星
            k, v = rnd.uniform(0.15, 0.85), rnd.uniform(0.3, 0.85)
            x = (top_l.x() + (top_r.x() - top_l.x()) * k) * (1 - v) + (hem_l.x() + (hem_r.x() - hem_l.x()) * k) * v
            y = wy + (hem_y - wy) * v
            p.drawPolygon(_star(QPointF(x, y), W * 0.05, W * 0.022))
    if kind == "floral":
        rnd = random.Random(3)
        for _ in range(9):                       # 小碎花
            k, v = rnd.uniform(0.1, 0.9), rnd.uniform(0.2, 0.85)
            x = (top_l.x() + (top_r.x() - top_l.x()) * k) * (1 - v) + (hem_l.x() + (hem_r.x() - hem_l.x()) * k) * v
            y = wy + (hem_y - wy) * v
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(255, 255, 255))
            for j in range(5):
                a = j * 2 * math.pi / 5
                p.drawEllipse(QPointF(x + math.cos(a) * W * 0.03, y + math.sin(a) * W * 0.03), W * 0.025, W * 0.025)
            p.setBrush(QColor(255, 205, 60))
            p.drawEllipse(QPointF(x, y), W * 0.018, W * 0.018)
    if kind == "maid" and not back:
        # 白围裙：腰下面一块，带荷叶边
        aw = W * 0.34
        apron = _skirt_path(QPointF(cx - aw * 0.8 + back_shift * 0.3, wy), QPointF(cx + aw * 0.8 + back_shift * 0.3, wy),
                            QPointF(cx - aw + back_shift * 0.6, hem_y - h * 0.012),
                            QPointF(cx + aw + back_shift * 0.6, hem_y - h * 0.012), 4, h * 0.008)
        p.setPen(QPen(QColor(205, 205, 215), 0.7))
        p.setBrush(QColor(255, 255, 255))
        p.drawPath(apron)
    if kind == "maid" and back:
        _bow(p, QPointF(cx, wy + h * 0.01), W * 0.4, QColor(255, 255, 255), tails=True)
    if kind == "kunoichi":
        _kunoichi_extras(p, an, st, back, facing, t, cx, W, wy, hem_y, h)
    if kind == "miko":
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(170, 25, 35))
        p.drawRect(QRectF(top_l.x(), wy - h * 0.006, top_r.x() - top_l.x(), h * 0.016))


def _star(c: QPointF, r_out: float, r_in: float) -> QPolygonF:
    pts = []
    for i in range(10):
        a = math.radians(-90 + i * 36)
        r = r_out if i % 2 == 0 else r_in
        pts.append(QPointF(c.x() + r * math.cos(a), c.y() + r * math.sin(a)))
    return QPolygonF(pts)


def _kunoichi_extras(p, an, st, back, facing, t, cx, W, wy, hem_y, h) -> None:
    """红衣忍者：裙摆白边、前后垂下来的长布条、背后的大蝴蝶结。"""
    red, white = st["skirt"], QColor(255, 255, 255)
    p.setPen(QPen(white, 1.8))                       # 裙摆白边
    p.drawLine(QPointF(cx - W * 0.62, hem_y - 1), QPointF(cx + W * 0.62, hem_y - 1))
    # 长布条：从腰一直垂到小腿，走路时往后飘
    sway = math.sin(t * 2.4) * W * 0.06 - facing * W * 0.12
    fw = W * 0.3
    x0 = cx + facing * W * 0.2
    bottom = min(h - 18, hem_y + h * 0.2)
    flap = QPainterPath(QPointF(x0 - fw / 2, wy))
    flap.lineTo(QPointF(x0 + fw / 2, wy))
    flap.quadTo(QPointF(x0 + fw / 2, (wy + bottom) / 2), QPointF(x0 + fw / 2 + sway, bottom))
    flap.lineTo(QPointF(x0 - fw / 2 + sway, bottom))
    flap.quadTo(QPointF(x0 - fw / 2, (wy + bottom) / 2), QPointF(x0 - fw / 2, wy))
    p.setPen(QPen(white, 1.6))
    p.setBrush(red)
    p.drawPath(flap)
    if not back:
        mid = QPointF(x0 + sway * 0.45, wy + (bottom - wy) * 0.45)   # 布条上的小圆纹（原创图案）
        p.setPen(QPen(white, 1.0))
        p.setBrush(Qt.NoBrush)
        p.drawEllipse(mid, fw * 0.28, fw * 0.28)
        p.setPen(Qt.NoPen)
        p.setBrush(white)
        p.drawEllipse(mid, fw * 0.1, fw * 0.1)
    else:
        k = QPointF(cx, wy - h * 0.012)               # 背后的大蝴蝶结
        p.setPen(QPen(QColor(200, 200, 205), 0.8))
        p.setBrush(white)
        for sgn in (-1, 1):
            wing = QPainterPath(k)
            wing.cubicTo(QPointF(k.x() + sgn * W * 0.55, k.y() - W * 0.35),
                         QPointF(k.x() + sgn * W * 0.62, k.y() + W * 0.25), k)
            p.drawPath(wing)
        p.drawEllipse(k, W * 0.08, W * 0.08)


def _image_dress(p: QPainter, an: dict, kind: str, facing: int) -> None:
    """素材衣服：按屁股宽度缩放，领口对齐脖子。"""
    name, rgb = IMAGE_DRESSES[kind]
    pix = tinted(name, rgb)
    hl, hr = an["hip"]
    wl, wr = an["waist"]
    W = min(hr - hl, (wr - wl) * 1.1)      # 扎马步时两腿分很开，别按腿宽算
    w = W * 1.6
    h = w * pix.height() / pix.width()
    cx = (hl + hr) / 2 + facing * W * 0.05
    p.setRenderHint(QPainter.SmoothPixmapTransform)
    p.drawPixmap(QRectF(cx - w / 2, an["neck_y"] - h * 0.03, w, h), pix, QRectF(pix.rect()))
