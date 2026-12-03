"""演示模式：录宣传视频用。

打开以后：
- 奶蛙不会自己乱走、睡觉、自言自语，也不会弹整点报时、电脑状态提醒（只做你按键叫它做的事）
- 用全局快捷键 Ctrl+Alt+数字/字母 让它当场做某个动作（录屏软件在前台也能按）
关掉就恢复正常。这个开关不保存，下次启动默认是关的。
"""
import ctypes
import math
import os
import random
import sys
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QPointF, QTimer
from PySide6.QtGui import QCursor, QGuiApplication

WM_HOTKEY = 0x0312
MOD_ALT, MOD_CONTROL, MOD_NOREPEAT = 0x0001, 0x0002, 0x4000

# 每套衣服换一次（按 4）
DEMO_OUTFITS = ["女仆", "水手服", "魔法少女", "巫女", "公主（素材）", "芭蕾", "哥特萝莉", "猫猫"]

# (按键, 说明, 方法名)
CUES = [
    ("1", "从天而降（出场）", "entrance"),
    ("2", "正面站好、看着鼠标", "stand"),
    ("3", "伸舌头吃掉鼠标那里的演示文件（不删真文件）", "eat"),
    ("4", "换下一套衣服", "next_outfit"),
    ("5", "吹成气球飞走", "balloon"),
    ("6", "摸摸头、冒爱心", "pat"),
    ("7", "拎起来甩一甩", "shake"),
    ("8", "挥手说再见", "wave"),
    ("9", "红衣奶蛙 变身 / 变回", "mai"),
    ("0", "哈哈大笑", "laugh"),
    ("Q", "开始番茄钟", "pomo"),
    ("W", "整点报时", "chime"),
    ("E", "电量低提醒", "battery"),
    ("R", "装扮全部取下", "undress"),
]


class Demo:
    def __init__(self, pet) -> None:
        self.pet = pet
        self.on = False
        self.ids: dict[int, str] = {}
        self.outfit_i = -1
        self.anim = None              # 拎起来甩的动画
        self.pump_timer = QTimer(pet)
        self.pump_timer.timeout.connect(self._pump_once)
        self.pumps = 0

    # ---------- 开关 ----------
    def set_on(self, on: bool) -> list[str]:
        """打开 / 关闭演示模式。返回没注册上的快捷键（被别的软件占用了）。"""
        if on == self.on:
            return []
        self.on = on
        failed = []
        user32 = ctypes.windll.user32
        hwnd = int(self.pet.winId())
        if on:
            for i, (key, _, name) in enumerate(CUES):
                hid = 0xB000 + i
                if user32.RegisterHotKey(hwnd, hid, MOD_CONTROL | MOD_ALT | MOD_NOREPEAT, ord(key)):
                    self.ids[hid] = name
                else:
                    failed.append(key)
        else:
            for hid in self.ids:
                user32.UnregisterHotKey(hwnd, hid)
            self.ids.clear()
            self.pump_timer.stop()
            self.anim = None
        return failed

    def cheat_sheet(self) -> str:
        return "\n".join(f"Ctrl+Alt+{k}  {desc}" for k, desc, _ in CUES)

    def native_event(self, message) -> bool:
        """在奶蛙窗口的 nativeEvent 里调用：收到快捷键就执行对应动作。"""
        if not self.on:
            return False
        from ctypes import wintypes
        msg = wintypes.MSG.from_address(int(message))
        if msg.message != WM_HOTKEY or msg.wParam not in self.ids:
            return False
        getattr(self, "cue_" + self.ids[msg.wParam])()
        return True

    # ---------- 每帧（拎起来甩） ----------
    def tick(self, dt: float) -> bool:
        """返回 True 表示这一帧的位置由演示动画控制。"""
        a = self.anim
        if not a:
            return False
        p = self.pet
        a["t"] += dt
        k = a["t"]
        if k >= 1.6:
            self.anim = None
            p.vx, p.vy = 0.0, 0.0
            p.soft_fall = True
            p._set_state("fall", 0)
            return False
        lift = min(1.0, k * 4) * 130
        p.cx = a["cx"] + math.sin(k * 9) * 55 * min(1.0, k * 3)
        p.fy = a["fy"] - lift
        p.vx = math.cos(k * 9) * 300              # 让腿按甩的方向晃
        return True

    # ---------- 动作 ----------
    def _prep(self) -> None:
        p = self.pet
        p._touch()
        p._wake()
        if p.user_hidden:
            p._toggle_hidden()

    def cue_entrance(self) -> None:
        self._prep()
        p = self.pet
        screen = QGuiApplication.screenAt(QCursor.pos()) or QGuiApplication.primaryScreen()
        g = screen.availableGeometry()
        half = p.pix["front"].width() / 2
        p.cx = min(max(float(QCursor.pos().x()), g.left() + half), g.right() - half)
        p.fy = float(g.top()) + p.pet_h * 0.6
        p.vx, p.vy = 0.0, 0.0
        p.soft_fall = True
        p.inflate = 0.0
        p._set_state("fall", 0)
        p._sync_window()
        QTimer.singleShot(1100, lambda: p.say("奶蛙，登场！", 2.5))

    def cue_stand(self) -> None:
        self._prep()
        p = self.pet
        p.happy_left = 0
        p._set_state("idle", 8)

    def cue_eat(self) -> None:
        self._prep()
        p = self.pet
        if p.chewing or p.state in ("tongue", "travel", "nibble"):
            return
        folder = Path(os.environ.get("TEMP", ".")) / "naiwa-demo"
        folder.mkdir(exist_ok=True)
        f = folder / "不要的文件.txt"
        f.write_text("演示用的文件，奶蛙只是假装吃掉它。", "utf-8")
        p.demo_eat = True                         # _shoot_tongue 看到它就不会真的删文件
        p._approach_for_tongue(QCursor.pos(), [f])

    def cue_next_outfit(self) -> None:
        self._prep()
        from outfit import PRESETS
        self.outfit_i = (self.outfit_i + 1) % len(DEMO_OUTFITS)
        self.pet.set_outfit(None, PRESETS[DEMO_OUTFITS[self.outfit_i]])

    def cue_balloon(self) -> None:
        self._prep()
        self.pumps = 0
        self.pump_timer.start(230)

    def _pump_once(self) -> None:
        p = self.pet
        self.pumps += 1
        if p.state == "balloon" or self.pumps > 14:
            self.pump_timer.stop()
            return
        p._pump()
        p.jump_t = 0

    def cue_pat(self) -> None:
        self._prep()
        p = self.pet
        p._pet_head()
        p.say(random.choice(["嘿嘿……好舒服～", "再摸摸嘛～", "最喜欢主人了！"]), 2.5)

    def cue_shake(self) -> None:
        self._prep()
        p = self.pet
        if p.state in ("tongue", "travel", "nibble", "balloon"):
            return
        self.anim = {"t": 0.0, "cx": p.cx, "fy": p.fy}
        p._set_state("drag", 0)
        p.say(random.choice(["哇啊啊！要去哪里呀！", "放、放人家下来啦！"]), 1.6)

    def cue_wave(self) -> None:
        self._prep()
        p = self.pet
        p._set_state("idle", 4)
        p.happy_left = 2.8
        p.say("拜拜～下次见！", 2.8)

    def cue_mai(self) -> None:
        self._prep()
        self.pet.set_mai(not self.pet._mai())

    def cue_laugh(self) -> None:
        self._prep()
        self.pet.say("哈哈哈哈哈哈", 2.5)
        self.pet.laugh()

    def cue_pomo(self) -> None:
        self._prep()
        if not self.pet.pomo:
            self.pet.pomo_start()

    def cue_chime(self) -> None:
        self._prep()
        p = self.pet
        CHIME_LINES = sys.modules[type(p).__module__].CHIME_LINES
        p.jump_t = 0
        p.say(random.choice(CHIME_LINES).format(h=datetime.now().hour), 4)

    def cue_battery(self) -> None:
        self._prep()
        p = self.pet
        BATTERY_LINES = sys.modules[type(p).__module__].BATTERY_LINES
        p.jump_t = 0
        p.say(random.choice(BATTERY_LINES).format(p=15), 4)

    def cue_undress(self) -> None:
        self._prep()
        from outfit import DEFAULT_OUTFIT
        self.outfit_i = -1
        self.pet.set_outfit(None, dict(DEFAULT_OUTFIT))
