"""用舌头卷文件：奶蛙站在地上，舌头"嗖"地伸到文件那里，卷住文件拉回嘴里。

舌头会伸出奶蛙自己的窗口，所以画在一个单独的透明窗口上（鼠标点击会直接穿过去）。
"""
import math
from pathlib import Path

from PySide6.QtCore import QFileInfo, QPointF, QRect, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import QFileIconProvider, QWidget

SHOOT_S = 0.22      # 伸出去
GRAB_S = 0.18       # 卷住
REEL_S = 0.75       # 拉回来（会边拉边转）
TOTAL_S = SHOOT_S + GRAB_S + REEL_S

_icons = QFileIconProvider()


def file_pixmap(path: Path, size: int) -> QPixmap:
    """文件在资源管理器里的图标（真图标，不是画的）。"""
    return _icons.icon(QFileInfo(str(path))).pixmap(size, size)


def _ease_out(k: float) -> float:
    return 1 - (1 - k) ** 3


def _ease_in_out(k: float) -> float:
    return 3 * k * k - 2 * k * k * k


class TongueOverlay(QWidget):
    """覆盖嘴巴到文件之间的区域，画舌头和被卷着的文件。"""

    def __init__(self, mouth: QPointF, target: QPointF, path: Path, count: int, scale: float) -> None:
        super().__init__(None)
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool |
                            Qt.WindowTransparentForInput | Qt.NoDropShadowWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.s = scale / 0.6
        self.icon = file_pixmap(path, int(48 * self.s))
        self.count = count
        pad = int(70 * self.s)
        x0, y0 = min(mouth.x(), target.x()) - pad, min(mouth.y(), target.y()) - pad
        x1, y1 = max(mouth.x(), target.x()) + pad, max(mouth.y(), target.y()) + pad
        self.setGeometry(QRect(int(x0), int(y0), int(x1 - x0), int(y1 - y0)))
        self.mouth_g, self.target_g = mouth, target
        self.t = 0.0
        # 舌头拐个弯，看起来更像甩出去的
        self.bend = 1 if target.x() >= mouth.x() else -1

    def set_mouth(self, mouth: QPointF) -> None:
        self.mouth_g = mouth

    def step(self, t: float) -> None:
        self.t = t
        self.update()

    # 舌尖现在在哪、文件跟着没有
    def _tip(self) -> tuple[float, bool]:
        t = self.t
        if t < SHOOT_S:
            return _ease_out(t / SHOOT_S), False
        if t < SHOOT_S + GRAB_S:
            return 1.0, True
        k = min(1.0, (t - SHOOT_S - GRAB_S) / REEL_S)
        return 1 - _ease_in_out(k), True

    def paintEvent(self, _e) -> None:
        reach, holding = self._tip()
        o = QPointF(self.geometry().topLeft())
        m = self.mouth_g - o
        tgt = self.target_g - o
        tip = m + (tgt - m) * reach
        dx, dy = tip.x() - m.x(), tip.y() - m.y()
        length = math.hypot(dx, dy)
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        if length > 2:
            nx, ny = -dy / length, dx / length          # 垂直方向
            wob = math.sin(self.t * 30) * min(12.0, length * 0.05) * (1 - reach * 0.3)
            curve = length * 0.18 * self.bend + wob
            ctrl = QPointF((m.x() + tip.x()) / 2 + nx * curve, (m.y() + tip.y()) / 2 + ny * curve)
            path = QPainterPath(m)
            path.quadTo(ctrl, tip)
            w = 11 * self.s
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(QColor(170, 45, 75), w + 3, Qt.SolidLine, Qt.RoundCap))
            p.drawPath(path)
            p.setPen(QPen(QColor(240, 105, 135), w, Qt.SolidLine, Qt.RoundCap))
            p.drawPath(path)
            p.setPen(QPen(QColor(255, 165, 185), w * 0.25, Qt.SolidLine, Qt.RoundCap))
            p.drawPath(path)
        # 舌尖：圆圆的一团，卷住文件时稍微大一点
        tip_r = (9 if not holding else 11) * self.s
        p.setPen(QPen(QColor(170, 45, 75), 1.5))
        p.setBrush(QColor(240, 105, 135))
        p.drawEllipse(tip, tip_r, tip_r * 0.85)
        if holding:
            # 卷着的文件：一边拉回来一边转，越靠近嘴越小
            spin = (self.t - SHOOT_S) * 540 * self.bend
            k = 0.55 + 0.45 * reach
            p.save()
            p.translate(tip)
            p.rotate(spin)
            p.scale(k, k)
            p.drawPixmap(QPointF(-self.icon.width() / 2, -self.icon.height() / 2), self.icon)
            if self.count > 1:          # 多个文件：右上角写个数字
                p.setPen(QColor(255, 255, 255))
                p.setBrush(QColor(230, 70, 90))
                r = QRectF(self.icon.width() * 0.15, -self.icon.height() * 0.65, 22 * self.s, 18 * self.s)
                p.drawRoundedRect(r, 8, 8)
                p.drawText(r, Qt.AlignCenter, str(self.count))
            p.restore()
            # 舌头缠着文件的一圈
            p.setPen(QPen(QColor(240, 105, 135), 5 * self.s, Qt.SolidLine, Qt.RoundCap))
            p.setBrush(Qt.NoBrush)
            rr = 22 * self.s * k
            p.drawArc(QRectF(tip.x() - rr, tip.y() - rr, rr * 2, rr * 2), int(spin * 16), 200 * 16)
        p.end()
