"""奶蛙桌宠

左键点它：跳一下并说话（睡着时会被吵醒）
左键拖它：拎起来，松手会掉下去（可以扔）
鼠标在它头上来回蹭：摸头，好感度 +1
右键：菜单（喂食、跟随鼠标、散步、提醒、大小、开机自启、退出）
"""
import json
import math
import os
import random
import sys
import time
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer, QUrl
from PySide6.QtGui import (QAction, QColor, QCursor, QFont, QGuiApplication, QImage, QPainter,
                           QPainterPath, QPen, QPixmap)
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
from PySide6.QtWidgets import QApplication, QMenu, QWidget

HERE = Path(__file__).resolve().parent
ASSETS = HERE / "assets"
CONFIG = HERE / "config.json"
STARTUP_FILE = Path(os.environ.get("APPDATA", "")) / "Microsoft/Windows/Start Menu/Programs/Startup/奶蛙桌宠.bat"

FPS = 60
GRAVITY = 2200.0
WALK_SPEED = 45.0
FOLLOW_SPEED = 110.0
BUBBLE_H = 80
WIN_W = 260
SLEEPY_AFTER = 120.0  # 多少秒没人理它就可能睡着
LAUGH_FILE = ASSETS / "laugh.mp3"
LAUGH_SHORT_MS = 2500  # 平时只放笑声开头这么长（毫秒），"哈哈大笑"才放完整版
CLICK_LAUGH_CHANCE = 0.5  # 点它时笑出声的概率

LINES = [
    "奶。", "今天也是圆滚滚的一天", "别戳了，肚子会响", "我在审美积累",
    "下班了吗", "喝水！", "我没有在偷懒，我在思考", "蛙蛙不想上班",
    "你看我干嘛", "……", "摸鱼时间到", "嗯哼",
]
LOVE_LINES = ["最喜欢你了", "你今天也很好看", "奶～", "再摸一下", "嘿嘿"]
NIGHT_LINES = ["好晚了，该睡觉了", "熬夜会变成奶蛙的", "困……"]
FOODS = {"小鱼干": "🐟", "蛋糕": "🍰", "虫虫": "🐛", "奶茶": "🧋"}
REMIND_LINES = ["该喝水啦～", "起来活动一下！", "眼睛休息一会儿", "伸个懒腰吧"]

DEFAULTS = {"size": 0.6, "walk": True, "follow": False, "remind_min": 0, "affection": 0,
            "sound": True, "volume": 0.6}


def load_config() -> dict:
    try:
        return {**DEFAULTS, **json.loads(CONFIG.read_text("utf-8"))}
    except (OSError, ValueError):
        return dict(DEFAULTS)


def find_eyes(img: QImage) -> list[tuple[QRectF, QColor]]:
    """在正面图里找绿色眼睛，返回 [(眼睛范围, 眼皮颜色)]。"""
    w, h = img.width(), img.height()
    boxes = [[w, h, -1, -1], [w, h, -1, -1]]
    for y in range(int(h * 0.3)):
        for x in range(w):
            c = img.pixelColor(x, y)
            if c.alpha() > 200 and c.green() > c.red() + 20 and c.green() > c.blue() + 20:
                b = boxes[0 if x < w / 2 else 1]
                b[0], b[1], b[2], b[3] = min(b[0], x), min(b[1], y), max(b[2], x), max(b[3], y)
    eyes = []
    for x0, y0, x1, y1 in boxes:
        if x1 < 0:
            continue
        rect = QRectF(x0 - 1, y0 - 1, x1 - x0 + 3, y1 - y0 + 3)
        lid = img.pixelColor(int(rect.center().x()), max(0, int(rect.top()) - 3))
        eyes.append((rect, lid))
    return eyes


class Particle:
    def __init__(self, text: str, x: float, y: float, vx: float, vy: float, life: float, size: int = 14,
                 gravity: float = 0.0) -> None:
        self.text, self.x, self.y, self.vx, self.vy = text, x, y, vx, vy
        self.life = self.max_life = life
        self.size, self.gravity = size, gravity


class NaiwaPet(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setMouseTracking(True)

        self.cfg = load_config()
        self.raw = {n: QPixmap(str(ASSETS / f"{n}.png")) for n in ("front", "back", "side", "side_right")}
        self.eyes = find_eyes(self.raw["front"].toImage())
        self._rescale()

        self.state = "idle"   # idle / walk / follow / look_away / sleep / eat / drag / fall
        self.state_time = 0.0
        self.state_len = 3.0
        self.direction = -1
        self.t = 0.0
        self.jump_t = -1.0
        self.land_t = -1.0
        self.vx = self.vy = 0.0
        self.bubble_text = ""
        self.bubble_left = 0.0
        self.particles: list[Particle] = []
        self.blink_left = 0.0
        self.next_blink = random.uniform(2, 5)
        self.happy_left = 0.0         # 开心眯眼
        self.last_interact = time.time()
        self.pet_rub = 0.0            # 摸头累计距离
        self.last_hover = None
        self.night_nagged = False

        self.press_pos = None
        self.drag_offset = QPointF()
        self.dragging = False
        self.last_mouse = None

        geo = QGuiApplication.primaryScreen().availableGeometry()
        self.cx = geo.right() - 300.0
        self.fy = float(geo.bottom())
        self._sync_window()

        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)
        self.timer.start(int(1000 / FPS))

        self.remind_timer = QTimer(self)
        self.remind_timer.timeout.connect(self._remind)
        self._apply_remind()

        # 笑声
        self.audio = QAudioOutput(self)
        self.audio.setVolume(self.cfg["volume"])
        self.player = QMediaPlayer(self)
        self.player.setAudioOutput(self.audio)
        if LAUGH_FILE.exists():
            self.player.setSource(QUrl.fromLocalFile(str(LAUGH_FILE)))
        self.laugh_stop = QTimer(self)
        self.laugh_stop.setSingleShot(True)
        self.laugh_stop.timeout.connect(self.player.stop)
        self.laugh_left = 0.0   # 笑的时候身体抖

        hour = datetime.now().hour
        greet = "早上好！" if 5 <= hour < 11 else "中午好～" if hour < 14 else "下午好" if hour < 18 else "晚上好"
        self.say(f"奶！{greet}")

    # ---------- 工具 ----------
    def _save(self) -> None:
        try:
            CONFIG.write_text(json.dumps(self.cfg, ensure_ascii=False, indent=2), "utf-8")
        except OSError:
            pass

    def _rescale(self) -> None:
        s = self.cfg["size"]
        self.pix = {n: p.scaledToHeight(int(p.height() * s), Qt.SmoothTransformation) for n, p in self.raw.items()}
        self.pet_h = self.pix["front"].height()
        self.setFixedSize(WIN_W, self.pet_h + BUBBLE_H + 20)

    def _ground(self) -> tuple[float, float, float]:
        screen = QGuiApplication.screenAt(self.geometry().center()) or QGuiApplication.primaryScreen()
        g = screen.availableGeometry()
        return float(g.left()), float(g.right()), float(g.bottom())

    def _sync_window(self) -> None:
        self.move(int(self.cx - WIN_W / 2), int(self.fy - self.height()))

    def _set_state(self, s: str, length: float) -> None:
        self.state, self.state_time, self.state_len = s, 0.0, length

    def say(self, text: str, secs: float = 3.0) -> None:
        self.bubble_text, self.bubble_left = text, secs

    def _hearts(self, n: int = 5) -> None:
        head_y = self.height() - self.pet_h * 0.8
        for _ in range(n):
            self.particles.append(Particle(random.choice("❤💛🧡"), self.width() / 2 + random.uniform(-30, 30),
                                           head_y, random.uniform(-25, 25), random.uniform(-90, -50),
                                           random.uniform(1.0, 1.6), random.randint(11, 16)))

    def _love(self, amount: int) -> None:
        self.cfg["affection"] = max(0, self.cfg["affection"] + amount)
        self._save()

    def _touch(self) -> None:
        self.last_interact = time.time()

    def laugh(self, full: bool = False) -> None:
        """笑：眯眼 + 抖肚子，开着声音就放笑声。"""
        secs = self.player.duration() / 1000 if full and self.player.duration() > 0 else LAUGH_SHORT_MS / 1000
        self.laugh_left = secs
        self.happy_left = max(self.happy_left, secs)
        if not self.cfg["sound"] or not LAUGH_FILE.exists():
            return
        if self.player.playbackState() == QMediaPlayer.PlayingState and not full:
            return  # 正在笑就不重头再来，免得吵
        self.laugh_stop.stop()
        self.player.setPosition(0)
        self.player.play()
        if not full:
            self.laugh_stop.start(LAUGH_SHORT_MS)

    def _wake(self) -> bool:
        if self.state != "sleep":
            return False
        self._set_state("idle", 3)
        self.say(random.choice(["干嘛啦……", "我刚梦到奶茶", "被吵醒了"]), 2.5)
        return True

    # ---------- 每帧 ----------
    def _tick(self) -> None:
        dt = 1 / FPS
        self.t += dt
        self.state_time += dt
        left, right, ground = self._ground()
        half = self.pix["front"].width() / 2

        self.bubble_left = max(0.0, self.bubble_left - dt)
        self.happy_left = max(0.0, self.happy_left - dt)
        self.laugh_left = max(0.0, self.laugh_left - dt)
        if self.jump_t >= 0:
            self.jump_t = self.jump_t + dt if self.jump_t < 0.45 else -1
        if self.land_t >= 0:
            self.land_t = self.land_t + dt if self.land_t < 0.35 else -1

        # 眨眼
        self.next_blink -= dt
        if self.next_blink <= 0:
            self.blink_left = 0.12
            self.next_blink = random.uniform(2.5, 6) if random.random() > 0.2 else 0.25  # 偶尔连眨两下
        self.blink_left = max(0.0, self.blink_left - dt)

        # 粒子
        for p in self.particles:
            p.life -= dt
            p.vy += p.gravity * dt
            p.x += p.vx * dt
            p.y += p.vy * dt
        self.particles = [p for p in self.particles if p.life > 0]

        if self.state == "fall":
            self.vy += GRAVITY * dt
            self.cx += self.vx * dt
            self.fy += self.vy * dt
            if self.cx - half < left or self.cx + half > right:
                self.cx = min(max(self.cx, left + half), right - half)
                self.vx = -self.vx * 0.5
            if self.fy >= ground:
                self.fy = ground
                self.land_t = 0
                if abs(self.vy) > 1200:
                    self.say(random.choice(["哎哟", "好痛", "奶！！"]), 2)
                    self._love(-1)
                self.vx = self.vy = 0
                self._set_state("idle", random.uniform(1.5, 3))

        elif self.state == "walk":
            self.cx += self.direction * WALK_SPEED * dt
            if self.cx - half < left or self.cx + half > right:
                self.direction *= -1
                self.cx = min(max(self.cx, left + half), right - half)
            if self.state_time > self.state_len:
                self._next_state()

        elif self.state == "follow":
            target = min(max(QCursor.pos().x(), left + half), right - half)
            gap = target - self.cx
            if abs(gap) < 50:
                self._set_state("idle", 1.0)
            else:
                self.direction = 1 if gap > 0 else -1
                self.cx += self.direction * min(FOLLOW_SPEED * dt, abs(gap))

        elif self.state == "sleep":
            if int(self.state_time * 1.2) != int((self.state_time - dt) * 1.2):  # 定时冒 Z
                self.particles.append(Particle(random.choice(["Z", "z"]), self.width() / 2 + 25,
                                               self.height() - self.pet_h * 0.85, 18, -30, 2.2,
                                               random.randint(12, 18)))
            if self.state_time > self.state_len:
                self._set_state("idle", 2)
                self.say("睡饱了～", 2)

        elif self.state == "eat":
            if self.state_time > self.state_len:
                self._set_state("idle", 2)

        elif self.state in ("idle", "look_away"):
            if self.cfg["follow"] and self.state == "idle" and self.state_time > 0.8:
                if abs(QCursor.pos().x() - self.cx) > 120:
                    self._set_state("follow", 0)
            if self.state_time > self.state_len:
                self._next_state()

        if self.state not in ("drag", "fall"):
            self.fy = ground

        self._sync_window()
        self.update()

    def _next_state(self) -> None:
        idle_for = time.time() - self.last_interact
        hour = datetime.now().hour
        night = hour >= 23 or hour < 6
        if (idle_for > SLEEPY_AFTER and random.random() < 0.35) or (night and random.random() < 0.25):
            self._set_state("sleep", random.uniform(25, 60))
            self.say("呼……", 1.5)
            return
        if night and not self.night_nagged:
            self.night_nagged = True
            self.say(random.choice(NIGHT_LINES), 4)

        r = random.random()
        if self.cfg["walk"] and not self.cfg["follow"] and r < 0.5:
            self.direction = random.choice([-1, 1])
            self._set_state("walk", random.uniform(3, 8))
        elif r < 0.62:
            self._set_state("look_away", random.uniform(2, 4))
        else:
            self._set_state("idle", random.uniform(2, 5))
            if random.random() < 0.25:
                pool = LINES + (LOVE_LINES if self.cfg["affection"] >= 20 else [])
                self.say(random.choice(pool))

    # ---------- 绘制 ----------
    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)

        front = False
        if self.state in ("walk", "follow"):
            pix = self.pix["side_right" if self.direction > 0 else "side"]
        elif self.state == "look_away":
            pix = self.pix["back"]
        else:
            pix, front = self.pix["front"], True

        sx = sy = 1.0
        lift = tilt = 0.0
        if self.state in ("walk", "follow"):
            speed = 9 if self.state == "walk" else 14
            step = math.sin(self.t * speed)
            lift = abs(step) * 6
            tilt = step * 3
        elif self.state == "drag":
            tilt = max(-25, min(25, self.vx * 0.02))
            sy, sx = 1.06, 0.95
        elif self.state == "fall":
            sy, sx = 1.08, 0.94
        elif self.state == "sleep":
            breath = math.sin(self.t * 1.2)
            sy, sx = 0.93 + breath * 0.025, 1.04 - breath * 0.015
            tilt = 4
        elif self.state == "eat":
            chew = math.sin(self.t * 18)
            sy, sx = 1 + chew * 0.03, 1 - chew * 0.025
        else:
            breath = math.sin(self.t * 2.2)
            sy, sx = 1 + breath * 0.015, 1 - breath * 0.012

        if self.laugh_left > 0 and front:
            shake = math.sin(self.t * 30)       # 笑得发抖
            sy += abs(shake) * 0.04
            sx -= abs(shake) * 0.02
            tilt += math.sin(self.t * 11) * 4
        if self.jump_t >= 0:
            lift += math.sin(self.jump_t / 0.45 * math.pi) * 40
        if self.land_t >= 0:
            k = 1 - self.land_t / 0.35
            sy -= 0.18 * k
            sx += 0.14 * k

        foot = QPointF(self.width() / 2, self.height() - lift)
        p.save()
        p.translate(foot)
        p.rotate(tilt)
        p.scale(sx, sy)
        origin = QPointF(-pix.width() / 2, -pix.height())
        p.drawPixmap(origin, pix)
        if front:
            if self.state == "sleep":
                self._draw_eyes(p, origin, "sleep")
            elif self.happy_left > 0 or self.state == "eat":
                self._draw_eyes(p, origin, "happy")
            elif self.blink_left > 0:
                self._draw_eyes(p, origin, "blink")
        p.restore()

        self._draw_particles(p)
        if self.bubble_left > 0 and self.bubble_text:
            self._draw_bubble(p, foot.y() - pix.height() * sy)

    def _draw_eyes(self, p: QPainter, origin: QPointF, mode: str) -> None:
        s = self.cfg["size"]
        for rect, lid in self.eyes:
            r = QRectF(origin.x() + rect.x() * s, origin.y() + rect.y() * s, rect.width() * s, rect.height() * s)
            p.setPen(Qt.NoPen)
            p.setBrush(lid)
            p.drawEllipse(r.adjusted(-1, -1, 1, 1))
            pen = QPen(QColor(70, 55, 25), max(1.2, 2.2 * s), Qt.SolidLine, Qt.RoundCap)
            p.setPen(pen)
            p.setBrush(Qt.NoBrush)
            path = QPainterPath()
            y = r.center().y()
            path.moveTo(r.left() + 1, y)
            bend = r.height() * 0.45
            if mode == "happy":   # ^ ^
                path.quadTo(r.center().x(), y - bend * 1.6, r.right() - 1, y)
            elif mode == "sleep":  # ‿ ‿
                path.quadTo(r.center().x(), y + bend, r.right() - 1, y)
            else:                  # 眨眼 —
                path.lineTo(r.right() - 1, y)
            p.drawPath(path)

    def _draw_particles(self, p: QPainter) -> None:
        for pt in self.particles:
            alpha = int(255 * min(1.0, pt.life / (pt.max_life * 0.4)))
            f = QFont("Segoe UI Emoji", pt.size)
            f.setBold(pt.text in ("Z", "z"))
            p.setFont(f)
            p.setPen(QColor(90, 90, 160, alpha))
            p.setOpacity(alpha / 255)
            p.drawText(QPointF(pt.x, pt.y), pt.text)
        p.setOpacity(1.0)

    def _draw_bubble(self, p: QPainter, head_y: float) -> None:
        p.setFont(QFont("Microsoft YaHei", 10))
        fm = p.fontMetrics()
        tw = min(fm.horizontalAdvance(self.bubble_text), WIN_W - 40)
        w, h = tw + 24, fm.height() + 14
        x = (self.width() - w) / 2
        y = max(2, head_y - h - 14)
        alpha = int(255 * min(1, self.bubble_left / 0.3))

        path = QPainterPath()
        path.addRoundedRect(QRectF(x, y, w, h), 10, 10)
        tail = QPainterPath()
        cx = self.width() / 2
        tail.moveTo(cx - 7, y + h - 1)
        tail.lineTo(cx, y + h + 9)
        tail.lineTo(cx + 7, y + h - 1)
        path = path.united(tail)

        p.setPen(QColor(120, 100, 40, alpha))
        p.setBrush(QColor(255, 252, 235, alpha))
        p.drawPath(path)
        p.setPen(QColor(60, 50, 20, alpha))
        p.drawText(QRectF(x, y, w, h), Qt.AlignCenter, self.bubble_text)

    # ---------- 互动 ----------
    def feed(self, name: str) -> None:
        self._touch()
        if self.state in ("drag", "fall"):
            return
        self._wake()
        emoji = FOODS[name]
        # 食物从头顶上方掉进嘴里
        self.particles.append(Particle(emoji, self.width() / 2 - 10, 10, 0, 0, 0.55, 18, gravity=900))
        QTimer.singleShot(550, lambda: self._eat(name))

    def _eat(self, name: str) -> None:
        self._set_state("eat", 1.6)
        self.happy_left = 2.0
        self._hearts(4)
        self._love(2)
        self.say(random.choice([f"{name}！好吃", "吧唧吧唧", "还要！", "谢谢投喂"]), 2.5)
        QTimer.singleShot(1600, self.laugh)

    def _pet_head(self) -> None:
        self.pet_rub = 0
        self.happy_left = 1.8
        self._hearts(3)
        self._love(1)
        if self.state == "sleep":
            self.say("嗯……（蹭蹭）", 2)
        else:
            if self.state in ("walk", "follow", "look_away"):
                self._set_state("idle", 3)
            self.say(random.choice(["嘿嘿", "好舒服", "再摸摸", "奶～"]), 2)
            self.laugh()

    def _remind(self) -> None:
        self._wake()
        self.jump_t = 0
        self.say(random.choice(REMIND_LINES), 6)

    # ---------- 鼠标 ----------
    def mousePressEvent(self, e) -> None:
        if e.button() == Qt.LeftButton:
            self._touch()
            self.press_pos = e.globalPosition()
            self.drag_offset = QPointF(self.cx, self.fy) - e.globalPosition()
            self.last_mouse = e.globalPosition()
            self.dragging = False

    def mouseMoveEvent(self, e) -> None:
        gp = e.globalPosition()
        if self.press_pos is None:
            # 没按键时在头上蹭 = 摸头
            head_top = self.height() - self.pet_h
            if head_top <= e.position().y() <= head_top + self.pet_h * 0.4 and self.state not in ("drag", "fall"):
                if self.last_hover is not None:
                    self.pet_rub += (gp - self.last_hover).manhattanLength()
                self.last_hover = gp
                if self.pet_rub > 350:
                    self._touch()
                    self._pet_head()
            else:
                self.last_hover = None
            return
        if not self.dragging and (gp - self.press_pos).manhattanLength() > 5:
            self.dragging = True
            self._set_state("drag", 0)
            self.say(random.choice(["放我下来", "诶诶诶", "晕了"]), 1.5)
        if self.dragging:
            d = gp - self.last_mouse
            self.vx = self.vx * 0.6 + d.x() * FPS * 0.4
            self.vy = self.vy * 0.6 + d.y() * FPS * 0.4
            pos = gp + self.drag_offset
            self.cx, self.fy = pos.x(), pos.y()
            self.last_mouse = gp

    def leaveEvent(self, _e) -> None:
        self.last_hover = None
        self.pet_rub = 0

    def mouseReleaseEvent(self, e) -> None:
        if e.button() != Qt.LeftButton or self.press_pos is None:
            return
        if self.dragging:
            self.vx = max(-1500, min(1500, self.vx))
            self.vy = max(-1500, min(1500, self.vy))
            self._set_state("fall", 0)
        elif not self._wake():
            self.jump_t = 0
            pool = LINES + (LOVE_LINES if self.cfg["affection"] >= 20 else [])
            if self.state == "look_away":
                self._set_state("idle", 2)
            if random.random() < CLICK_LAUGH_CHANCE:
                self.say(random.choice(["哈哈哈哈", "嘿嘿嘿", "痒！"]), 2)
                self.laugh()
            else:
                self.say(random.choice(pool))
        self.press_pos = None
        self.dragging = False

    def contextMenuEvent(self, e) -> None:
        self._touch()
        m = QMenu(self)
        heart = "❤" * min(5, 1 + self.cfg["affection"] // 10)
        info = m.addAction(f"好感度 {self.cfg['affection']}  {heart}")
        info.setEnabled(False)
        m.addSeparator()

        feed_menu = m.addMenu("喂食")
        for name, emoji in FOODS.items():
            feed_menu.addAction(f"{emoji} {name}", lambda n=name: self.feed(n))

        follow = QAction("跟着鼠标走", m, checkable=True, checked=self.cfg["follow"])
        follow.toggled.connect(self._toggle_follow)
        m.addAction(follow)
        walk = QAction("允许散步", m, checkable=True, checked=self.cfg["walk"])
        walk.toggled.connect(self._toggle_walk)
        m.addAction(walk)
        if self.state == "sleep":
            m.addAction("叫醒它", self._wake)
        else:
            m.addAction("哄它睡觉", lambda: (self._set_state("sleep", 40), self.say("晚安……", 1.5)))

        if self.state != "sleep":
            m.addAction("哈哈大笑", lambda: (self.say("哈哈哈哈哈哈哈", 4), self.laugh(full=True)))
        sound_menu = m.addMenu("声音")
        mute = QAction("开启声音", sound_menu, checkable=True, checked=self.cfg["sound"])
        mute.toggled.connect(self._toggle_sound)
        sound_menu.addAction(mute)
        sound_menu.addSeparator()
        for label, v in (("音量 小", 0.3), ("音量 中", 0.6), ("音量 大", 1.0)):
            a = sound_menu.addAction(label)
            a.setCheckable(True)
            a.setChecked(abs(self.cfg["volume"] - v) < 0.01)
            a.triggered.connect(lambda _=False, v=v: self._set_volume(v))

        remind = m.addMenu("休息提醒")
        for label, mins in (("关闭", 0), ("每 30 分钟", 30), ("每 45 分钟", 45), ("每 60 分钟", 60)):
            a = remind.addAction(label)
            a.setCheckable(True)
            a.setChecked(self.cfg["remind_min"] == mins)
            a.triggered.connect(lambda _=False, v=mins: self._set_remind(v))

        size_menu = m.addMenu("大小")
        for label, s in (("小", 0.4), ("中", 0.6), ("大", 0.85)):
            a = size_menu.addAction(label)
            a.setCheckable(True)
            a.setChecked(abs(self.cfg["size"] - s) < 0.01)
            a.triggered.connect(lambda _=False, v=s: self._set_size(v))

        auto = QAction("开机自动启动", m, checkable=True, checked=STARTUP_FILE.exists())
        auto.toggled.connect(self._toggle_autostart)
        m.addAction(auto)
        m.addSeparator()
        m.addAction("退出", self._quit)
        m.exec(e.globalPos())

    def _toggle_walk(self, on: bool) -> None:
        self.cfg["walk"] = on
        self._save()
        if not on and self.state == "walk":
            self._set_state("idle", 3)

    def _toggle_follow(self, on: bool) -> None:
        self.cfg["follow"] = on
        self._save()
        self.say("等等我！" if on else "我自己逛逛", 2)
        if not on and self.state == "follow":
            self._set_state("idle", 2)

    def _set_remind(self, mins: int) -> None:
        self.cfg["remind_min"] = mins
        self._save()
        self._apply_remind()
        self.say(f"好，每 {mins} 分钟叫你一次" if mins else "不提醒啦", 2.5)

    def _apply_remind(self) -> None:
        self.remind_timer.stop()
        if self.cfg["remind_min"]:
            self.remind_timer.start(self.cfg["remind_min"] * 60 * 1000)

    def _toggle_sound(self, on: bool) -> None:
        self.cfg["sound"] = on
        self._save()
        if not on:
            self.player.stop()
        self.say("我会小声笑的" if not on else "可以出声了！", 2)

    def _set_volume(self, v: float) -> None:
        self.cfg["volume"] = v
        self.audio.setVolume(v)
        self._save()
        self.laugh()

    def _set_size(self, s: float) -> None:
        self.cfg["size"] = s
        self._save()
        self._rescale()

    def _toggle_autostart(self, on: bool) -> None:
        try:
            if on:
                pyw = Path(sys.executable).with_name("pythonw.exe")
                STARTUP_FILE.write_text(f'@echo off\nstart "" "{pyw}" "{HERE / "pet.py"}"\n', encoding="gbk")
                self.say("以后开机我就来陪你", 2.5)
            else:
                STARTUP_FILE.unlink(missing_ok=True)
                self.say("好吧，开机不来了", 2.5)
        except OSError:
            self.say("设置失败了……", 2.5)

    def _quit(self) -> None:
        self._save()
        QApplication.quit()


def main() -> None:
    app = QApplication(sys.argv)
    pet = NaiwaPet()
    pet.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
