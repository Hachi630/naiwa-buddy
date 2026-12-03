"""奶蛙桌宠

左键点它：跳一下并说话（睡着时会被吵醒）
左键拖它：拎起来，松手会掉下去（可以扔）
鼠标在它头上来回蹭：摸头，好感度 +1
把文件拖到它身上：吃掉（送进回收站，可以去回收站还原）
右键：菜单（喂食、跟随鼠标、散步、提醒、大小、开机自启、退出）
"""
import json
import math
import os
import random
import subprocess
import sys
import threading
import time
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QEvent, QLockFile, QObject, QPoint, QPointF, QRectF, Qt, QTimer, QUrl, Signal
from PySide6.QtNetwork import QLocalServer, QLocalSocket

import outfit
import recycle
import shell_menu
import rig
import demo
import tongue
import winsys
from PySide6.QtGui import (QAction, QColor, QCursor, QFont, QGuiApplication, QIcon, QImage, QPainter,
                           QPainterPath, QPen, QPixmap)
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
from PySide6.QtWidgets import QApplication, QInputDialog, QMenu, QSystemTrayIcon, QWidget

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
VOICE_DIR = ASSETS / "voice"
LAUGH_SHORT_MS = 2650      # 平时笑多久（毫秒）：正好是大笑动画一轮；菜单"哈哈大笑"才放完整段
LAUGH_FULL_FALLBACK_S = 10.0  # 关掉声音时，"哈哈大笑"的动画放多久
CLICK_LAUGH_CHANCE = 0.4   # 点它时哈哈大笑的概率
# 闲着时下一个动作的权重（越大越常出现）
IDLE_WEIGHTS = {"walk": 40, "look_away": 10, "watch": 25, "kungfu": 5, "cross_arms": 5, "idle": 15}
WATCH_RADIUS = 350         # 鼠标离它多近（像素）它会转过来看你
# 养成数值：每分钟掉多少（0~100）
HUNGER_DECAY, MOOD_DECAY = 0.4, 0.3
CPU_WARN, MEM_WARN = 90, 92        # 连续两次（约 1 分钟）超过才提醒
BATTERY_WARN = (20, 10)            # 没插电时，电量掉到这些值各提醒一次
SYS_WARN_COOLDOWN = 600            # 同一类提醒至少隔多久（秒）
AIRBORNE_STATES = ("drag", "fall", "travel", "nibble", "eat", "laugh", "balloon")  # 这些状态不贴地
TRAVEL_MAX_S = 1.6         # 爬到文件那里最多花多久（秒）
TONGUE_REACH = 650         # 舌头横着能伸多远（像素，正常大小时）；再远就先走过去
TONGUE_STAND = 260         # 走过去的话，站在离文件多远的地方伸舌头
PUMP_GAP_S = 0.6           # 两次点击间隔小于这个算"连点"
PUMP_STEP = 0.14           # 每点一下吹进去多少气（满 1 变成气球）
INFLATE_DECAY = 0.25       # 不点了每秒瘪掉多少
BALLOON_SX, BALLOON_SY = 0.9, 0.3   # 吹满时横向、纵向放大多少
BALLOON_RISE = 70          # 气球上升速度（像素/秒）
BALLOON_MAX_S = 10         # 最多飞多久就"啪"地破掉
BALLOON_STRING = 42        # 绳子长度
NIBBLE_S = 2.8             # 啃一个文件要多久（秒）
NIBBLE_BITES = 6           # 分几口啃完
FEED_NIBBLE_S, FEED_BITES = 1.5, 3   # 喂食：几秒、几口咬完
CHEW_S = 2.2               # 咬完以后嚼多久
CHEW_HZ = 3.2              # 一秒嚼几下
CHEW_WORDS = ["吧唧", "嚼嚼", "咔嚓", "姆姆"]
MOUTH_Y = 0.135            # 嘴在正面图里的高度（从头顶往下的比例）
CLICK_VOICE_CHANCE = 0.35  # 点它时说一句配音的概率（剩下的就是普通对话框）

# 配音用在哪：改这里就能换。文件在 assets/voice/ 下，不用写 .mp3
VOICES = {
    "click": ["gagadilaxia", "andi", "gajiaosei"],  # 点它时随机说
    "remind": "ganbadie",              # 休息提醒（配合练功姿势）
    "sleep": None,                     # 睡着时（None = 不放配音）
}
# 这四段配音都是"不知火舞版奶蛙"的声音：开了不知火舞模式，点它时就用这四段
MAI_VOICES = ["gagadilaxia", "andi", "gajiaosei", "ganbadie"]
# 右键"配音"菜单里显示的名字
VOICE_NAMES = {"ganbadie": "干巴爹", "gajiaosei": "噶胶塞", "gagadilaxia": "嘎嘎滴拉下", "andi": "俺滴"}

# ---------- 台词 ----------
# 想换口吻就改这里。主人 = 你；奶蛙自称"人家"或"奶蛙"
LINES = [
    "主人～今天也要元气满满哦！", "人家才不是胖，是圆润啦(｀・ω・´)", "呐呐，主人在忙什么呀？",
    "偷偷看主人工作……被发现了！", "奶蛙今天也在努力发光哦✧", "主人不理人家的话，人家要闹了哦？",
    "嘿嘿，主人的屏幕好暖和～", "肚子里装的是梦想！才不是零食！", "主人主人，夸夸奶蛙嘛～",
    "人家会一直在这里陪着主人的", "唔……好想被摸摸头……", "今天的奶蛙也是限定版的可爱！",
    "主人要记得休息哦，不然奶蛙会担心的", "(・∀・)ノ 嗨嗨～", "奶蛙雷达侦测到主人有点累了！",
]
LOVE_LINES = [  # 好感度 ≥ 20 解锁
    "最、最喜欢主人了啦……(〃▽〃)", "能当主人的桌宠，是奶蛙最幸运的事～", "主人今天也超——好看的！",
    "只要主人在，奶蛙就什么都不怕！", "再摸一下嘛，就一下……好吧两下♡", "主人是奶蛙的宝物哦",
]
NIGHT_LINES = ["主人，已经好晚了……奶蛙陪你一起睡吧？", "熬夜的话，会变成熊猫眼的奶蛙哦！",
               "呼啊……奶蛙眼皮在打架了……"]
GREET_LINES = {"morning": "早安主人！今天也一起加油吧☀", "noon": "午安～主人吃饭了没有？",
               "afternoon": "下午好！奶蛙来报到啦～", "evening": "晚上好主人，今天辛苦啦✧"}
FOODS = {"小鱼干": "🐟", "蛋糕": "🍰", "虫虫": "🐛", "奶茶": "🧋"}
FEED_LINES = ["{food}！主人最好了～", "啊呜——好好吃(*´ω`*)", "还、还想要一个……可以吗？", "投喂成功！奶蛙幸福度 +100"]
REMIND_LINES = ["主人，该喝水啦！不喝的话奶蛙要生气了哦", "站起来伸个懒腰吧～奶蛙陪你一起！",
                "眼睛要休息一下哦，看看远处吧", "主人已经很努力了，休息一下下吧♪"]
WAKE_LINES = ["呜……被主人吵醒了……", "刚刚梦到和主人一起喝奶茶……", "人、人家才没有在睡觉！"]
SLEEP_LINES = ["奶蛙先睡一会儿……主人晚安……", "呼……呼……", "Zzz……主人……奶茶……"]
WAKE_UP_LINES = ["睡饱饱啦！满血复活✧", "早安……啊不对，主人好～"]
CLICK_LAUGH_LINES = ["呀哈哈！好痒好痒～", "不要戳肚子啦哈哈哈", "嘻嘻嘻——"]
PET_LINES = ["嘿嘿……好舒服……", "再、再摸一会儿也可以哦", "主人的手好温暖♡", "呼噜呼噜～"]
DRAG_LINES = ["哇啊啊！要去哪里呀！", "放、放人家下来啦！", "飞起来了——！"]
DROP_HURT_LINES = ["呜哇！好痛……主人坏蛋！", "哼！不理主人了！", "屁股摔成两半了啦……"]
POSE_KUNGFU_LINES = ["奶蛙流·修行中！", "哈！看我的必杀技！", "今天也要变强！"]
POSE_CROSS_LINES = ["哼哼，人家可是很酷的", "才、才不是在等主人夸我呢", "……（努力装酷中）"]
HUNGRY_LINES = ["哇！是好吃的吗？给我给我～", "{n} 个！主人好大方！全都给奶蛙吧！"]
NO_FEED_LINES = ["诶……不给奶蛙吃吗……", "呜，主人是坏蛋……"]
REFUSE_FILE_LINES = ["这个不可以吃啦！会肚子痛的！", "这是奶蛙的家，不能吃！"]
NIBBLE_LINES = ["啊呜——", "开动啦！", "咔嚓咔嚓～"]
ATE_LINES = ["{name}，消灭完毕！", "{name}……味道还不错嘛～", "吧唧吧唧……嗝，主人还有吗？"]
# 不知火舞模式的台词（原创）
MAI_LINES = ["红衣奶蛙，参上！", "看好了，这就是奶蛙流忍术～", "扇子一挥，烦恼全都飞走！", "主人，要不要和奶蛙过两招？",
             "这身红衣服很适合人家吧？嘿嘿", "忍者奶蛙今天的任务：陪着主人！", "哼哼，别小看奶蛙的身手哦～",
             "马尾甩起来——帅不帅？"]
MAI_ON_LINES = ["变身完成！红衣奶蛙，参上！", "换上忍者装啦～主人看招！"]
MAI_OFF_LINES = ["变回普通奶蛙啦～", "忍者休假中，奶蛙先歇一歇～"]
TONGUE_LINES = ["看我的舌头——嗖！", "够得着！啪叽！", "奶蛙舌头，发射！", "卷——过——来——！"]
SUMMON_LINES = ["收到召唤！奶蛙出动——！", "主人叫我？马上就来！", "嘿咻嘿咻，奶蛙爬过来啦～"]
INFLATE_LINES = ["唔？", "肚子……鼓起来了……", "主人别、别再吹了啦！", "要、要飘起来了——！", "噗呜——！！"]
BALLOON_LINES = ["奶蛙……飞起来了！主人快看！", "哇——好高好高！", "变成气球了啦！"]
FULLSCREEN_BACK_LINES = ["主人玩好啦？奶蛙回来了～", "嘿嘿，奶蛙刚刚有乖乖躲好哦！"]
RECALL_LINES = ["奶蛙回来啦！刚刚迷路了……", "主人找我？我在这里～"]
POMO_START_LINES = ["专注模式启动！奶蛙会安静陪着主人的✧", "{m} 分钟，一起加油吧！奶蛙不吵你～"]
POMO_BREAK_LINES = ["专注完成！主人超厉害的！休息 {m} 分钟吧～", "叮——！休息时间到！站起来动一动吧♪"]
POMO_FOCUS_LINES = ["休息结束～下一轮也一起努力吧！", "充电完毕！继续专注喽(ง •̀_•́)ง"]
POMO_STOP_LINES = ["番茄钟停下啦，主人辛苦了～"]
CHIME_LINES = ["叮咚～现在是 {h} 点整哦！", "报时！{h} 点啦，主人记得喝口水～", "{h} 点整！奶蛙准时报到✧"]
TODO_FIRE_LINES = ["主人主人！到时间啦：{text}", "叮！别忘了——{text}"]
CPU_LINES = ["主人，电脑好烫……CPU 在拼命工作哦（{v}%）", "CPU 跑到 {v}% 了！奶蛙都出汗了……"]
MEM_LINES = ["内存快满了（{v}%）！要不要关掉几个程序呀？", "电脑的肚子被塞满啦（内存 {v}%）……"]
BATTERY_LINES = ["主人！电量只剩 {p}% 了，快去充电吧！", "呜……电池快没电了（{p}%），奶蛙好饿……"]
HUNGRY_IDLE_LINES = ["肚子咕噜咕噜……主人，奶蛙饿了……", "想吃好吃的……（偷看主人）", "饿到没力气卖萌了……"]
SAD_LINES = ["主人好久没理奶蛙了……", "奶蛙有点寂寞……摸摸头好不好？", "（蹲在角落画圈圈）"]
OUTFIT_LINES = ["主人帮奶蛙换装啦～好看吗？", "嘿嘿，这身怎么样？(*/ω＼*)", "奶蛙变得更可爱了！对吧对吧？",
                "今天的奶蛙是时尚限定版✧"]
OUTFIT_OFF_LINES = ["清清爽爽～原味奶蛙也很可爱吧？", "全部脱掉啦，好轻松～"]
POP_LINES = ["啪！……又变回来了(｡•́︿•̀｡)", "噗咻——！奶蛙回来啦", "呜哇！屁股着地！"]

DEFAULTS = {"size": 0.6, "walk": True, "follow": False, "remind_min": 0, "affection": 0,
            "sound": True, "volume": 0.6, "eat_files": True, "eat_style": "tongue", "eaten": 0,
            "hide_fullscreen": True, "chime": True, "sys_watch": True,
            "pomo_focus": 25, "pomo_break": 5, "pomos_done": 0,
            "reminders": [], "hunger": 80.0, "mood": 80.0, "outfit": dict(outfit.DEFAULT_OUTFIT)}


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


def iris_colour(img: QImage, rect: QRectF) -> QColor:
    """眼睛里绿色部分的平均颜色（眼珠移开后用它补空出来的地方）。"""
    rs = gs = bs = n = 0
    for y in range(int(rect.top()), int(rect.bottom())):
        for x in range(int(rect.left()), int(rect.right())):
            c = img.pixelColor(x, y)
            if c.alpha() > 200 and c.green() > c.red() + 20 and c.green() > c.blue() + 20:
                rs, gs, bs, n = rs + c.red(), gs + c.green(), bs + c.blue(), n + 1
    return QColor(rs // n, gs // n, bs // n) if n else QColor(120, 170, 60)


class Particle:
    def __init__(self, text: str, x: float, y: float, vx: float, vy: float, life: float, size: int = 14,
                 gravity: float = 0.0, colour: tuple[int, int, int] = (90, 90, 160)) -> None:
        self.text, self.x, self.y, self.vx, self.vy = text, x, y, vx, vy
        self.life = self.max_life = life
        self.size, self.gravity, self.colour = size, gravity, colour


class NaiwaPet(QWidget):
    # 回收站操作在后台线程里做，做完用信号通知界面（成功的路径, 失败的路径）
    files_eaten = Signal(list, list)

    def __init__(self) -> None:
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAcceptDrops(True)   # 可以把文件拖到它身上吃掉
        self.setMouseTracking(True)
        self.files_eaten.connect(self._after_eat_files)
        self.chewing = False   # 正在吃文件时不接新的
        self.summon_queue: list[Path] = []
        self.tongue = None              # 舌头卷文件时：{"ov": 舌头窗口, "paths": [...]}
        self.summon_target = QCursor.pos()
        self.travel: dict = {}
        self.soft_fall = False      # 自己从半空跳下来，落地不算摔疼
        self.inflate = 0.0          # 连点吹气：0 = 正常，1 = 吹成气球
        self.last_click = 0.0
        self.pump_streak = 0
        self.balloon: dict = {}
        self.after_chew = None      # 嚼完以后要做的事
        self._setup_tools()
        self.summon_timer = QTimer(self)
        self.summon_timer.setSingleShot(True)
        self.summon_timer.timeout.connect(self._flush_summon)

        self.cfg = load_config()
        self.raw = {n: QPixmap(str(ASSETS / f"{n}.png"))
                    for n in ("front", "back", "side", "side_right", "cross_arms", "kungfu", "look", "look_right")}
        self.raw_laugh, self.laugh_ms = self._load_sheet("laugh_sheet")
        self.pose_name = "front"
        self.eyes = find_eyes(self.raw["front"].toImage())
        self.iris: dict[str, list] = {}  # 每张图眼睛的绿色，第一次用到时再算
        self.gaze = [0.0, 0.0]          # 眼珠往哪边看（-1 ~ 1），跟着鼠标
        # 装扮用的锚点（头顶、眼睛、脖子），每张图、大笑的每一帧各算一次
        # 高清版（3 倍大，assets/hd/）：只用来画，位置还是按普通版算。没有高清版的就用普通版
        self.hd = {n: QPixmap(str(ASSETS / "hd" / f"{n}.png")) for n in self.raw
                   if (ASSETS / "hd" / f"{n}.png").exists()}
        self.anchors = {n: outfit.anchors(px.toImage(), hd=self.hd[n].toImage() if n in self.hd else None)
                        for n, px in self.raw.items()}
        # 正面拆成部件（身体、手臂、腿），能单独动。拆不出来就还是整张图
        self.rig = rig.build(self.raw["front"].toImage(), self.hd["front"].toImage()) if "front" in self.hd else None
        if self.rig:
            # 衣服按"去掉手臂的身体"来剪，手臂抬起来时不会留下一块袖子
            self.anchors["front"]["mask"] = outfit.clothes.silhouette(self.rig.layers["body"])
            self.anchors["front"]["mask_scale"] = 1 / self.rig.scale
        self.limbs = {"arm_l": 0.0, "arm_r": 0.0, "leg_l": 0.0, "leg_r": 0.0, "lift_l": 0.0, "lift_r": 0.0,
                      "mouth": 0.0}
        self.next_tap = 4.0             # 站着时偶尔跺一下脚
        self.tap = None
        self.say_t = -10.0
        # 大笑时弯着腰、闭着眼：脖子比站着时低
        self.laugh_anchors = [outfit.anchors(px.toImage(), neck_ratio=0.26) for px in self.raw_laugh]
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
        self.player.mediaStatusChanged.connect(self._on_media_status)

        hour = datetime.now().hour
        key = "morning" if 5 <= hour < 11 else "noon" if hour < 14 else "afternoon" if hour < 18 else "evening"
        self.say(GREET_LINES[key], 3.5)

    # ---------- 工具 ----------
    def _save(self) -> None:
        try:
            CONFIG.write_text(json.dumps(self.cfg, ensure_ascii=False, indent=2), "utf-8")
        except OSError:
            pass

    @staticmethod
    def _load_sheet(name: str) -> tuple[list[QPixmap], list[int]]:
        """读取 cut_sprites.py 拼好的动画帧。"""
        try:
            meta = json.loads((ASSETS / f"{name}.json").read_text("utf-8"))
        except (OSError, ValueError):
            return [], []
        sheet = QPixmap(str(ASSETS / f"{name}.png"))
        w, h = meta["frame_w"], meta["frame_h"]
        frames = [sheet.copy(i * w, 0, w, h) for i in range(meta["frames"])]
        return frames, meta["durations_ms"]

    def _rescale(self) -> None:
        s = self.cfg["size"]
        self.pix = {n: p.scaledToHeight(int(p.height() * s), Qt.SmoothTransformation) for n, p in self.raw.items()}
        self.laugh_frames = [p.scaledToHeight(int(p.height() * s), Qt.SmoothTransformation) for p in self.raw_laugh]
        self.pet_h = self.pix["front"].height()
        # 真正拿来画的图：按屏幕的实际像素密度（150% 缩放 = 1.5 倍）准备，避免被系统再放大一次变糊
        dpr = max((sc.devicePixelRatio() for sc in QGuiApplication.screens()), default=1.0)

        def sharp(src: QPixmap, logical: QPixmap) -> QPixmap:
            out = src.scaled(round(logical.width() * dpr), round(logical.height() * dpr),
                             Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
            out.setDevicePixelRatio(dpr)
            return out

        self.draw_pix = {n: sharp(self.hd.get(n, self.raw[n]), self.pix[n]) for n in self.raw}
        self.draw_laugh = [sharp(r, l) for r, l in zip(self.raw_laugh, self.laugh_frames)]
        self.rig_pix = rig.sharp_layers(self.rig, s, dpr) if self.rig else {}
        # 窗口要比奶蛙高出一截：变气球时身子拉长、还被绳子吊起来，头顶还可能戴着高帽子、马尾，
        # 再加上对话气泡。不留够的话气泡会被挤下来盖住脸（透明的地方鼠标点不到，不影响操作）
        headroom = self.pet_h * (BALLOON_SY + 0.3) + BALLOON_STRING * s / 0.6
        self.setFixedSize(WIN_W, int(self.pet_h + headroom + BUBBLE_H + 20))

    def _ground(self) -> tuple[float, float, float]:
        screen = QGuiApplication.screenAt(self.geometry().center()) or QGuiApplication.primaryScreen()
        g = screen.availableGeometry()
        return float(g.left()), float(g.right()), float(g.bottom())

    def _sync_window(self) -> None:
        self.move(int(self.cx - WIN_W / 2), int(self.fy - self.height()))

    def _set_state(self, s: str, length: float) -> None:
        # 笑完（或者笑到一半被拎起来）就把笑声停掉
        if self.state == "laugh" and s != "laugh" and self._playing_laugh():
            self.player.stop()
        if self.state == "tongue" and s != "tongue" and self.tongue:
            self.tongue["ov"].close()        # 舌头伸到一半被拎起来：文件掉了，这次不吃
            self.tongue["ov"].deleteLater()
            self.tongue = None
        self.state, self.state_time, self.state_len = s, 0.0, length

    def say(self, text: str, secs: float = 3.0) -> None:
        self.say_t = self.t                 # 说话时嘴巴动一会儿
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

    def play(self, path: Path) -> None:
        """放一段声音（新的会打断旧的；但哈哈大笑的时候只能放笑声）。"""
        if not self.cfg["sound"] or not path.exists():
            return
        if self.state == "laugh" and path.resolve() != LAUGH_FILE.resolve():
            return
        self.player.stop()
        self.player.setSource(QUrl.fromLocalFile(str(path)))
        self.player.play()

    def _play_voice_line(self, name: str, text: str) -> None:
        """从菜单里点配音：不知火舞模式下顺便摆个架势。"""
        self._touch()
        self._wake()
        if self._mai() and self.state not in ("drag", "fall", "travel", "tongue", "nibble", "eat"):
            self.pose("kungfu", 1.8, text)
        else:
            self.say(text, 2)
        self.voice(name)

    def voice(self, name: str) -> None:
        self.play(VOICE_DIR / f"{name}.mp3")

    def pose(self, name: str, secs: float, text: str = "") -> None:
        """摆个姿势：cross_arms（抱手臂）/ kungfu（练功）。"""
        if self.state in ("drag", "fall"):
            return
        if self.state in ("travel", "tongue", "nibble", "eat", "balloon"):
            if text:
                self.say(text, min(secs, 3))     # 正忙着吃东西 / 飞着：只说话，不打断
            return
        self.pose_name = name
        self._set_state("pose", secs)
        if text:
            self.say(text, min(secs, 3))

    def laugh(self, full: bool = False) -> None:
        """哈哈大笑：播放大笑动画 + 笑声。

        平时只笑 LAUGH_SHORT_MS 这么长，笑声跟着动画一起停；
        full=True（菜单"哈哈大笑"）把整段笑声放完，动画一直循环到笑声结束。
        """
        if self.state in ("drag", "fall"):
            return
        if self.state == "laugh":
            return  # 正在笑就不重头再来，免得吵
        if not self.laugh_frames:   # 没有动画素材时退回眯眼
            self.happy_left = LAUGH_SHORT_MS / 1000
            self._set_state("idle", 3)
            self.play(LAUGH_FILE)
            return
        sound_on = self.cfg["sound"] and LAUGH_FILE.exists()
        if full and sound_on:
            secs = 60.0   # 放完由 _on_media_status 结束
        elif full:
            secs = LAUGH_FULL_FALLBACK_S
        else:
            secs = LAUGH_SHORT_MS / 1000
        self._set_state("laugh", secs)
        self.play(LAUGH_FILE)

    def _on_media_status(self, status) -> None:
        if status == QMediaPlayer.EndOfMedia and self.state == "laugh" and self._playing_laugh():
            self._set_state("idle", random.uniform(1.5, 3))

    def _playing_laugh(self) -> bool:
        src = self.player.source().toLocalFile()
        return bool(src) and Path(src).resolve() == LAUGH_FILE.resolve()

    def _wake(self) -> bool:
        if self.state != "sleep":
            return False
        self._set_state("idle", 3)
        self.say(random.choice(WAKE_LINES), 2.5)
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
        self._update_gaze(dt)
        self._update_limbs(dt)
        if getattr(self, "demo", None):
            self.demo.tick(dt)                 # 演示：拎起来甩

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
                soft, self.soft_fall = self.soft_fall, False
                if abs(self.vy) > 1200 and not soft:   # 自己跳下来的不算摔
                    self._love(-1)
                    self._mood(-8)
                    self.vx = self.vy = 0
                    self._set_state("idle", 0)
                    self.pose("cross_arms", 3.5, random.choice(DROP_HURT_LINES))
                else:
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
                self.say(random.choice(WAKE_UP_LINES), 2)

        elif self.state == "nibble":
            self._nibble_tick()

        elif self.state == "eat":
            # 嚼一下冒一个"吧唧"
            beat = int(self.state_time * CHEW_HZ)
            if beat != int((self.state_time - dt) * CHEW_HZ) and beat % 2 == 0:
                mx, my = self._mouth_pos()
                side = random.choice([-1, 1])
                self.particles.append(Particle(random.choice(CHEW_WORDS), mx + side * random.uniform(28, 40) - 10,
                                               my + 6, side * 25, -45, 0.8, 9, colour=(150, 110, 60)))
            if self.state_time > self.state_len:
                then, self.after_chew = self.after_chew, None
                if then:
                    then()                    # 嚼完接着做下一件事（哈哈大笑）
                else:
                    self._set_state("idle", 2)

        elif self.state in ("laugh", "pose"):
            if self.state_time > self.state_len:
                self._set_state("idle", random.uniform(1.5, 3))

        elif self.state in ("idle", "look_away", "watch"):
            if self._demo_on():
                pass                            # 演示模式：乖乖站着，等按键
            elif self.cfg["follow"] and self.state in ("idle", "watch") and self.state_time > 0.8:
                if abs(QCursor.pos().x() - self.cx) > 120:
                    self._set_state("follow", 0)
            elif self.state == "idle" and self.state_time > 1.5 and self._cursor_near():
                self._set_state("watch", random.uniform(4, 8))   # 鼠标靠近了，转过来看你
            if self.state_time > self.state_len:
                self._next_state()

        elif self.state == "travel":
            self._travel_tick(dt, left, right, ground, half)

        elif self.state == "tongue":
            self._tongue_tick()

        elif self.state == "balloon":
            self._balloon_tick(dt, left, right, half)

        # 吹气：一直不点就慢慢瘪回去
        if self.state != "balloon" and self.inflate > 0 and time.time() - self.last_click > 0.8:
            self.inflate = max(0.0, self.inflate - INFLATE_DECAY * dt)

        if self.state not in AIRBORNE_STATES:
            if self.fy < ground - 2:          # 吃完文件还挂在半空：跳回地面
                self.vx = self.vy = 0
                self.soft_fall = True
                self._set_state("fall", 0)
            else:
                self.fy = ground

        self._sync_window()
        self.update()

    def _demo_on(self) -> bool:
        return bool(getattr(self, "demo", None) and self.demo.on)

    def _next_state(self) -> None:
        if self._demo_on():
            self._set_state("idle", 5)          # 演示模式：不乱走、不睡、不自言自语
            return
        idle_for = time.time() - self.last_interact
        hour = datetime.now().hour
        night = hour >= 23 or hour < 6
        if (idle_for > SLEEPY_AFTER and random.random() < 0.35) or (night and random.random() < 0.25):
            self.fall_asleep(random.uniform(25, 60))
            return
        if night and not self.night_nagged:
            self.night_nagged = True
            self.say(random.choice(NIGHT_LINES), 4)

        can_walk = self.cfg["walk"] and not self.cfg["follow"]
        choice = random.choices(
            ["walk", "look_away", "watch", "kungfu", "cross_arms", "idle"],
            weights=[IDLE_WEIGHTS["walk"] if can_walk else 0] + [IDLE_WEIGHTS[k] for k in
                     ("look_away", "watch", "kungfu", "cross_arms", "idle")])[0]
        if choice == "walk":
            self.direction = random.choice([-1, 1])
            self._set_state("walk", random.uniform(3, 8))
        elif choice == "look_away":
            self._set_state("look_away", random.uniform(2, 4))
        elif choice == "watch":
            self._set_state("watch", random.uniform(4, 9))   # 侧身捧着肚子看你
        elif choice == "kungfu":
            self.pose("kungfu", random.uniform(3, 5), random.choice(POSE_KUNGFU_LINES))
        elif choice == "cross_arms":
            self.pose("cross_arms", random.uniform(3, 5), random.choice(POSE_CROSS_LINES))
        else:
            self._set_state("idle", random.uniform(2, 5))
            if self.pomo and self.pomo["phase"] == "focus":
                return                          # 专注中，不打扰主人
            if self.cfg["hunger"] < 25 and random.random() < 0.4:
                self.say(random.choice(HUNGRY_IDLE_LINES), 3)
            elif self.cfg["mood"] < 25 and random.random() < 0.4:
                self.say(random.choice(SAD_LINES), 3)
            elif random.random() < 0.25:
                pool = LINES + (LOVE_LINES if self.cfg["affection"] >= 20 else [])
                self.say(random.choice(pool))

    def _cursor_near(self) -> bool:
        c = QCursor.pos()
        return abs(c.x() - self.cx) < WATCH_RADIUS and self.fy - self.pet_h - 300 < c.y() < self.fy + 50

    # ---------- 绘制 ----------
    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)

        front = False
        facing = 0                          # 装扮用：-1 朝左，1 朝右，0 正面/背面
        climbing = self.state == "travel" and self.travel.get("vy", 0) < -0.6
        if climbing:
            key = "back"                    # 往上爬：背对着你
        elif self.state in ("walk", "follow", "travel"):
            key = "side_right" if self.direction > 0 else "side"
            facing = 1 if self.direction > 0 else -1
        elif self.state == "look_away":
            key = "back"
        elif self.state == "laugh":
            key = self._laugh_frame()       # 大笑动画的第几帧
        elif self.state == "pose":
            key = self.pose_name
        elif self.state == "watch":
            # 原图朝左看；鼠标在右边就换镜像，转过去看你
            key = "look_right" if QCursor.pos().x() > self.cx else "look"
            facing = 1 if key == "look_right" else -1
        else:
            key, front = "front", True
        pix = self.laugh_frames[key] if isinstance(key, int) else self.pix[key]
        anchor = self.laugh_anchors[key] if isinstance(key, int) else self.anchors[key]

        sx = sy = 1.0
        lift = tilt = 0.0
        string_len = 0.0
        if climbing:
            step = math.sin(self.t * 16)
            lift = abs(step) * 5
            tilt = step * 8                 # 左右扭着往上爬
        elif self.state in ("walk", "follow", "travel"):
            speed = {"walk": 9, "follow": 14, "travel": 18}[self.state]
            step = math.sin(self.t * speed)
            lift = abs(step) * 6
            tilt = step * 3
        elif self.state == "balloon":
            string_len = BALLOON_STRING * self.cfg["size"] / 0.6
            lift = string_len
            bob = math.sin(self.t * 2.4)
            sx, sy = 1 + BALLOON_SX + bob * 0.03, 1 + BALLOON_SY - bob * 0.02
            tilt = math.sin(self.t * 1.3 + self.balloon.get("sway", 0)) * 6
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
            chew = abs(math.sin(self.state_time * math.pi * CHEW_HZ))
            sy, sx = 1 - chew * 0.07, 1.05 + chew * 0.06    # 腮帮子鼓着，一嚼一压扁
            tilt = math.sin(self.state_time * math.pi * CHEW_HZ) * 2
        elif self.state == "nibble":
            # 每一口：往下一点头（压扁），再弹回来
            bite_dt = self.nibble["dur"] / self.nibble["total"]
            chomp = math.sin(((self.state_time % bite_dt) / bite_dt) * math.pi)
            sy, sx = 1 - chomp * 0.06, 1 + chomp * 0.04
        elif self.state == "laugh":
            pass  # 动画自己会动
        elif self.state == "pose" and self.pose_name == "kungfu":
            lift = abs(math.sin(self.t * 4)) * 3   # 扎马步微微起伏
        else:
            breath = math.sin(self.t * 2.2)
            sy, sx = 1 + breath * 0.015, 1 - breath * 0.012

        if self.inflate > 0 and self.state != "balloon":
            # 吹到一半：越来越圆，还会抖一抖
            wob = math.sin(self.t * 20) * 0.03 * self.inflate
            sx *= 1 + BALLOON_SX * self.inflate + wob
            sy *= 1 + BALLOON_SY * self.inflate - wob
        if self.jump_t >= 0:
            lift += math.sin(self.jump_t / 0.45 * math.pi) * 40
        if self.land_t >= 0:
            k = 1 - self.land_t / 0.35
            sy -= 0.18 * k
            sx += 0.14 * k

        foot = QPointF(self.width() / 2, self.height() - lift)
        if string_len:
            # 气球的绳子：从脚底垂下来，弯弯的
            sway = math.sin(self.t * 1.7) * 10
            rope = QPainterPath(QPointF(foot.x(), foot.y() - 2))
            rope.cubicTo(foot.x() + sway, foot.y() + string_len * 0.35,
                         foot.x() - sway, foot.y() + string_len * 0.7,
                         foot.x() + sway * 0.5, self.height() - 1)
            p.setPen(QPen(QColor(120, 100, 70), 1.5))
            p.setBrush(Qt.NoBrush)
            p.drawPath(rope)
        p.save()
        p.translate(foot)
        p.rotate(tilt)
        p.scale(sx, sy)
        origin = QPointF(-pix.width() / 2, -pix.height())
        s = self.cfg["size"]
        raw_size = (pix.width() / s, pix.height() / s)
        from_back = key == "back"           # 背对着你：披风在前面
        if not from_back:
            outfit.draw_back(p, origin, anchor, s, self.cfg["outfit"], facing, self.t, raw_size)
        rigged = key == "front" and self.rig is not None
        if rigged:
            self._draw_rig(p, origin, ("leg_l", "leg_r", "body"))
        else:
            dp = self.draw_laugh[key] if isinstance(key, int) else self.draw_pix[key]
            p.drawPixmap(QRectF(origin.x(), origin.y(), pix.width(), pix.height()), dp, QRectF(dp.rect()))
        if from_back:
            outfit.draw_back(p, origin, anchor, s, self.cfg["outfit"], facing, self.t, raw_size)
        if front:
            if self.state == "sleep":
                self._draw_eyes(p, origin, "sleep")
            elif self.happy_left > 0 or self.state in ("eat", "nibble", "balloon") or self.inflate > 0.4:
                self._draw_eyes(p, origin, "happy")
            elif self.blink_left > 0 and not rigged:
                self._draw_eyes(p, origin, "blink")
            else:
                self._draw_gaze(p, origin, key)
                if rigged and self.blink_left > 0:
                    self._draw_lids(p, origin)
            if rigged:
                self._draw_mouth(p, origin)
        elif isinstance(key, str) and key != "back" and self.state not in ("sleep", "eat", "nibble", "balloon"):
            self._draw_gaze(p, origin, key)      # 抱手臂、练功、侧身走路时眼珠也跟着鼠标
        if rigged:
            # 衣服 → 手臂（手在衣服前面）→ 其他配件
            outfit.draw(p, origin, anchor, s, self.cfg["outfit"], facing, self.t, only="dress")
            self._draw_rig(p, origin, ("arm_l", "arm_r"))
            outfit.draw(p, origin, anchor, s, self.cfg["outfit"], facing, self.t, only="acc")
        else:
            outfit.draw(p, origin, anchor, s, self.cfg["outfit"], facing, self.t, back=from_back)
        p.restore()

        if self.state == "nibble":
            self._draw_nibbled_file(p)
        elif self.state == "tongue":
            # 张着嘴（舌头从这里伸出去）
            mx, my = self._mouth_pos()
            k = self.cfg["size"] / 0.6
            p.setPen(QPen(QColor(90, 40, 30), 1.2))
            p.setBrush(QColor(120, 35, 45))
            p.drawEllipse(QPointF(mx, my), 13 * k, 8 * k)
        self._draw_particles(p)
        if self.bubble_left > 0 and self.bubble_text:
            self._draw_bubble(p, foot.y() - pix.height() * sy)

    def _laugh_frame(self) -> int:
        total = sum(self.laugh_ms)
        ms = (self.state_time * 1000) % total
        for i, d in enumerate(self.laugh_ms):
            if ms < d:
                return i
            ms -= d
        return len(self.laugh_ms) - 1

    # ---------- 拆成部件的正面：手、脚、嘴、眼皮 ----------
    def _update_limbs(self, dt: float) -> None:
        """按现在的状态算出手臂、腿该摆到哪，再平滑地靠过去。角度：正数 = 顺时针。"""
        st, t = self.state, self.t
        b = math.sin(t * 2.2)
        tgt = {"arm_l": 1.5 * b, "arm_r": -1.5 * b, "leg_l": 0.0, "leg_r": 0.0, "lift_l": 0.0, "lift_r": 0.0}
        speed = 10.0
        if st == "drag":                                   # 被拎着：腿晃来晃去，手举起来
            sw = math.sin(t * 7)
            tgt.update(arm_l=35 + sw * 6, arm_r=-35 + sw * 6, leg_l=sw * 12, leg_r=sw * 12)
            speed = 14
        elif st == "fall":
            tgt.update(arm_l=45, arm_r=-45, leg_l=-8, leg_r=8)
            speed = 16
        elif st == "balloon" or self.inflate > 0.4:        # 吹成气球：手脚张开、腿晃
            sw = math.sin(t * 3)
            tgt.update(arm_l=28 + sw * 5, arm_r=-28 + sw * 5, leg_l=-6 + sw * 6, leg_r=6 + sw * 6)
        elif st in ("nibble", "eat"):                      # 啃东西：双手往中间捧着
            tgt.update(arm_l=-14, arm_r=14)
        elif st == "tongue":
            tgt.update(arm_l=12, arm_r=-12)
        elif st == "sleep":
            tgt.update(arm_l=0.5 * b, arm_r=-0.5 * b)
        elif self.happy_left > 0:                          # 开心：右手挥一挥
            tgt.update(arm_r=-38 + math.sin(t * 13) * 14, arm_l=6)
        elif st in ("idle", "watch"):
            # 偶尔跺一下脚
            self.next_tap -= dt
            if self.next_tap <= 0 and self.tap is None:
                self.tap = {"leg": random.choice(("l", "r")), "t": 0.0}
                self.next_tap = random.uniform(4, 9)
        if self.tap:
            self.tap["t"] += dt
            k = self.tap["t"] / 0.35
            if k >= 1:
                self.tap = None
            else:
                tgt["lift_" + self.tap["leg"]] = -5 * math.sin(math.pi * k)
                speed = max(speed, 30)
        a = min(1.0, dt * speed)
        for key, v in tgt.items():
            self.limbs[key] += (v - self.limbs[key]) * a
        # 说话：开始说话后的 1.4 秒里嘴巴一张一合
        talking = self.bubble_left > 0 and t - self.say_t < 1.4 and st not in ("sleep", "nibble", "eat", "tongue")
        mouth = abs(math.sin((t - self.say_t) * 13)) if talking else 0.0
        self.limbs["mouth"] += (mouth - self.limbs["mouth"]) * min(1.0, dt * 25)

    def _draw_rig(self, p: QPainter, origin: QPointF, parts: tuple) -> None:
        s = self.cfg["size"]
        L = self.limbs
        for part in parts:
            if part.startswith("arm"):
                rig.draw_part(p, origin, s, self.rig, self.rig_pix[part], part, L[part])
            elif part.startswith("leg"):
                rig.draw_part(p, origin, s, self.rig, self.rig_pix[part], part, L[part], L["lift_" + part[-1]])
            else:
                rig.draw_part(p, origin, s, self.rig, self.rig_pix[part], part)

    def _draw_mouth(self, p: QPainter, origin: QPointF) -> None:
        """说话时张嘴：嘴线位置画一个会开合的小嘴，里面有舌头。"""
        m = self.limbs["mouth"]
        if m < 0.05:
            return
        s = self.cfg["size"]
        mx, my, mw, mh = self.rig.mouth
        cx = origin.x() + (mx + mw / 2) * s
        cy = origin.y() + (my + mh / 2) * s
        w = mw * s * 0.62
        h = (mh + 7 * m) * s
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        path = QPainterPath()
        path.moveTo(cx - w / 2, cy - h * 0.15)
        path.quadTo(cx, cy - h * 0.35, cx + w / 2, cy - h * 0.15)
        path.quadTo(cx, cy + h * 1.0, cx - w / 2, cy - h * 0.15)
        p.setPen(QPen(QColor(70, 45, 20), max(1.0, 1.2 * s / 0.6)))
        p.setBrush(QColor(110, 35, 40))
        p.drawPath(path)
        p.setClipPath(path)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(235, 110, 130))
        p.drawEllipse(QPointF(cx, cy + h * 0.55), w * 0.32, h * 0.32)
        p.restore()

    def _draw_lids(self, p: QPainter, origin: QPointF) -> None:
        """眨眼：眼皮从上往下盖下来再抬起（0.12 秒），边上一条睫毛线。"""
        s = self.cfg["size"]
        k = math.sin(math.pi * (1 - self.blink_left / 0.12))      # 0 → 1 → 0
        for rect, _ in self.eyes:
            r = QRectF(origin.x() + rect.x() * s, origin.y() + rect.y() * s, rect.width() * s, rect.height() * s)
            eye = QPainterPath()
            eye.addEllipse(r.adjusted(-0.5, -0.5, 0.5, 0.5))
            edge = r.top() + r.height() * k
            p.save()
            p.setRenderHint(QPainter.Antialiasing)
            p.setClipPath(eye)
            p.setPen(Qt.NoPen)
            p.setBrush(self.rig.lid)
            lid = QPainterPath()
            lid.moveTo(r.left() - 2, r.top() - 2)
            lid.lineTo(r.right() + 2, r.top() - 2)
            lid.lineTo(r.right() + 2, edge - r.height() * 0.12)
            lid.quadTo(r.center().x(), edge + r.height() * 0.18, r.left() - 2, edge - r.height() * 0.12)
            p.drawPath(lid)
            p.setClipping(False)
            p.setPen(QPen(QColor(70, 55, 25), max(1.2, 2.0 * s), Qt.SolidLine, Qt.RoundCap))
            p.setBrush(Qt.NoBrush)
            lash = QPainterPath()
            lash.moveTo(r.left() + 1, edge - r.height() * 0.08)
            lash.quadTo(r.center().x(), edge + r.height() * 0.16, r.right() - 1, edge - r.height() * 0.08)
            if k > 0.25:
                p.drawPath(lash)
            p.restore()

    # ---------- 眼珠跟着鼠标 ----------
    def _update_gaze(self, dt: float) -> None:
        if not self.eyes:
            return
        s = self.cfg["size"]
        raw_w = self.raw["front"].width()
        ex = sum(r.center().x() for r, _ in self.eyes) / len(self.eyes)
        ey = sum(r.center().y() for r, _ in self.eyes) / len(self.eyes)
        g = self.geometry()
        gx = g.x() + self.width() / 2 + (ex - raw_w / 2) * s
        gy = g.y() + self.height() - self.pet_h + ey * s
        c = QCursor.pos()
        dx, dy = c.x() - gx, c.y() - gy
        dist = math.hypot(dx, dy)
        if dist < 1:
            tx = ty = 0.0
        else:
            k = min(1.0, dist / 250)        # 离得近就只稍微看一下
            tx, ty = dx / dist * k, dy / dist * k
        a = min(1.0, dt * 12)               # 平滑一点，不要瞬移
        self.gaze[0] += (tx - self.gaze[0]) * a
        self.gaze[1] += (ty - self.gaze[1]) * a

    def _draw_gaze(self, p: QPainter, origin: QPointF, key: str = "front") -> None:
        """把原图里的眼珠挪向鼠标：在眼眶里填上眼睛的绿色，再把原来的眼珠平移过去画。"""
        s = self.cfg["size"]
        src = self.hd.get(key, self.raw[key])          # 用高清版的眼珠
        f = src.width() / self.raw[key].width()
        if key == "front":
            rects = [r for r, _ in self.eyes]
        else:
            rects = [QRectF(x - 1, y - 1, w + 2, h + 2) for x, y, w, h in self.anchors[key]["eyes"]]
        if key not in self.iris:
            img = src.toImage()
            self.iris[key] = [iris_colour(img, r) for r in rects]
        for rect, iris in zip(rects, self.iris[key]):
            r = QRectF(origin.x() + rect.x() * s, origin.y() + rect.y() * s, rect.width() * s, rect.height() * s)
            shift_x = self.gaze[0] * rect.width() * 0.2 * s
            shift_y = self.gaze[1] * rect.height() * 0.16 * s
            socket = QPainterPath()
            socket.addEllipse(r.adjusted(1, 1, -1, -1))
            p.save()
            p.setClipPath(socket)
            p.setPen(Qt.NoPen)
            p.setBrush(iris)
            p.drawEllipse(r)
            # 只挪眼珠中间那块（不带外圈的皮肤），免得挪进来一条黄边
            moved = r.translated(shift_x, shift_y)
            inner = QPainterPath()
            inner.addEllipse(moved.adjusted(r.width() * 0.12, r.height() * 0.12,
                                            -r.width() * 0.12, -r.height() * 0.12))
            p.setClipPath(inner, Qt.IntersectClip)
            p.drawPixmap(moved, src, QRectF(rect.x() * f, rect.y() * f, rect.width() * f, rect.height() * f))
            p.restore()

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
            p.setPen(QColor(*pt.colour, alpha))
            p.setOpacity(alpha / 255)
            p.drawText(QPointF(pt.x, pt.y), pt.text)
        p.setOpacity(1.0)

    def _draw_bubble(self, p: QPainter, head_y: float) -> None:
        p.setFont(QFont("Microsoft YaHei", 10))
        fm = p.fontMetrics()
        # 太长就自动换行（中文按字换）
        box = fm.boundingRect(0, 0, WIN_W - 44, 400, Qt.TextWrapAnywhere | Qt.AlignCenter, self.bubble_text)
        w, h = box.width() + 24, box.height() + 14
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
        p.drawText(QRectF(x + 12, y + 7, w - 24, h - 14), Qt.TextWrapAnywhere | Qt.AlignCenter, self.bubble_text)

    # ---------- 互动 ----------
    def feed(self, name: str) -> None:
        self._touch()
        if self.state in ("drag", "fall"):
            return
        self._wake()
        if self.chewing or self.state in ("nibble", "travel", "balloon"):
            return
        emoji = FOODS[name]
        self.chewing = True
        # 食物从头顶掉到嘴边，接着一口一口咬
        mx, my = self._mouth_pos()
        self.particles.append(Particle(emoji, mx - 12, 10, 0, 0, 0.45, 18, gravity=1000))
        if self.state not in ("idle",):
            self._set_state("idle", 5)
        QTimer.singleShot(450, lambda: self._start_nibble(food=emoji, dur=FEED_NIBBLE_S, bites=FEED_BITES,
                                                          on_done=lambda: self._eat(name)))

    def _eat(self, name: str) -> None:
        self.chewing = False
        self._set_state("eat", CHEW_S)
        self.happy_left = CHEW_S
        self._hearts(4)
        self._love(2)
        self._hunger(25)
        self._mood(5)
        self.say(random.choice(FEED_LINES).format(food=name), 2.5)
        self.after_chew = self.laugh

    # ---------- 常用功能：托盘、免打扰、番茄钟、报时、提醒、系统状态、养成 ----------
    def _setup_tools(self) -> None:
        self.user_hidden = False        # 托盘里手动隐藏
        self.fullscreen_hidden = False  # 有全屏程序时自动躲起来
        self.pomo: dict | None = None   # 番茄钟 {"phase": "focus"/"break", "end": 时间戳}
        self.last_chime_hour = datetime.now().hour if datetime.now().minute == 0 else -1
        self.cpu_high = self.mem_high = 0
        self.last_warn: dict[str, float] = {}
        self.battery_warned: set[int] = set()
        self.stat_tick = 0

        icon = QIcon(str(ASSETS / "naiwa.ico"))
        self.setWindowIcon(icon)
        self.tray = QSystemTrayIcon(icon, self)
        self.tray.setToolTip("奶蛙桌宠")
        self.tray_menu = QMenu()
        self.tray_menu.aboutToShow.connect(self._fill_tray_menu)
        self.tray.setContextMenu(self.tray_menu)
        self.tray.activated.connect(self._on_tray)
        self.tray.show()

        self.fs_timer = QTimer(self)
        self.fs_timer.timeout.connect(self._check_fullscreen)
        self.fs_timer.start(1500)
        self.sec_timer = QTimer(self)          # 每秒：番茄钟、报时、提醒；每 30 秒：系统状态；每分钟：养成
        self.sec_timer.timeout.connect(self._every_second)
        self.sec_timer.start(1000)
        self.demo = demo.Demo(self)            # 演示模式（录视频用）
        self.demo_eat = False
        winsys.cpu_percent()                   # 先取一次基准

    # 托盘
    def _fill_tray_menu(self) -> None:
        m = self.tray_menu
        m.clear()
        m.addAction("隐藏奶蛙" if not self.user_hidden else "显示奶蛙", self._toggle_hidden)
        m.addAction("召回奶蛙（找不到它时）", self._recall)
        m.addSeparator()
        self._add_tool_actions(m)
        m.addSeparator()
        m.addAction("👋 退出", self._quit)

    def _on_tray(self, reason) -> None:
        if reason == QSystemTrayIcon.Trigger:   # 左键单击托盘图标：显示/隐藏
            self._toggle_hidden()

    def _toggle_hidden(self) -> None:
        self.user_hidden = not self.user_hidden
        self._apply_visibility()
        if not self.user_hidden:
            self.say(random.choice(RECALL_LINES), 2.5)

    def _apply_visibility(self) -> None:
        visible = not self.user_hidden and not self.fullscreen_hidden
        if visible and not self.isVisible():
            self.show()
            self.raise_()
        elif not visible and self.isVisible():
            self.hide()

    def _recall(self) -> None:
        g = QGuiApplication.primaryScreen().availableGeometry()
        self.cx, self.fy = g.right() - 300.0, float(g.bottom())
        self.vx = self.vy = 0.0
        self.inflate = 0.0
        self._set_state("idle", 3)
        self.user_hidden = False
        self._apply_visibility()
        self._sync_window()
        self.say(random.choice(RECALL_LINES), 2.5)

    # 全屏免打扰
    def _check_fullscreen(self) -> None:
        fs = self.cfg["hide_fullscreen"] and winsys.foreground_is_fullscreen((int(self.winId()),))
        if fs != self.fullscreen_hidden:
            self.fullscreen_hidden = fs
            self._apply_visibility()
            if not fs and not self.user_hidden:
                self.say(random.choice(FULLSCREEN_BACK_LINES), 2.5)

    def _toggle_cfg(self, key: str, on: bool, msg_on: str, msg_off: str) -> None:
        self.cfg[key] = on
        self._save()
        self.say(msg_on if on else msg_off, 2.5)
        if key == "hide_fullscreen" and not on and self.fullscreen_hidden:
            self.fullscreen_hidden = False
            self._apply_visibility()

    # 番茄钟
    def pomo_start(self) -> None:
        m = self.cfg["pomo_focus"]
        self.pomo = {"phase": "focus", "end": time.time() + m * 60}
        self.pose("kungfu", 3, random.choice(POMO_START_LINES).format(m=m))

    def pomo_stop(self) -> None:
        self.pomo = None
        self.say(random.choice(POMO_STOP_LINES), 2.5)

    def _pomo_tick(self) -> None:
        if not self.pomo or time.time() < self.pomo["end"]:
            return
        self._wake()
        if self.pomo["phase"] == "focus":
            self.cfg["pomos_done"] += 1
            self._mood(5)
            b = self.cfg["pomo_break"]
            self.pomo = {"phase": "break", "end": time.time() + b * 60}
            self.say(random.choice(POMO_BREAK_LINES).format(m=b), 6)
            self.laugh()
        else:
            f = self.cfg["pomo_focus"]
            self.pomo = {"phase": "focus", "end": time.time() + f * 60}
            self.pose("kungfu", 4, random.choice(POMO_FOCUS_LINES))
            self.voice(VOICES["remind"])

    def pomo_status(self) -> str:
        if not self.pomo:
            return ""
        left = max(0, int(self.pomo["end"] - time.time()))
        name = "专注中" if self.pomo["phase"] == "focus" else "休息中"
        return f"{name} · 还剩 {left // 60:02d}:{left % 60:02d}"

    # 提醒事项
    def add_todo(self) -> None:
        when, ok = QInputDialog.getText(self, "添加提醒", "什么时候提醒？\n例如 15:30，或者 +20（20 分钟后）")
        if not ok or not when.strip():
            return
        at = self._parse_when(when.strip())
        if at is None:
            self.say("奶蛙看不懂这个时间……试试 15:30 或者 +20", 3)
            return
        text, ok = QInputDialog.getText(self, "添加提醒", "提醒什么事？")
        if not ok or not text.strip():
            return
        self.cfg["reminders"].append({"at": at.strftime("%Y-%m-%d %H:%M"), "text": text.strip()})
        self.cfg["reminders"].sort(key=lambda r: r["at"])
        self._save()
        self.say(f"记住啦！{at.strftime('%H:%M')} 提醒主人：{text.strip()}", 3.5)

    @staticmethod
    def _parse_when(s: str):
        from datetime import timedelta
        now = datetime.now()
        try:
            if s.startswith("+"):
                return now + timedelta(minutes=float(s[1:]))
            h, m = s.replace("：", ":").split(":")
            at = now.replace(hour=int(h), minute=int(m), second=0, microsecond=0)
            return at if at > now else at + timedelta(days=1)   # 已经过了就是明天
        except ValueError:
            return None

    def _todo_tick(self) -> None:
        now = datetime.now().strftime("%Y-%m-%d %H:%M")
        due = [r for r in self.cfg["reminders"] if r["at"] <= now]
        if not due:
            return
        self.cfg["reminders"] = [r for r in self.cfg["reminders"] if r["at"] > now]
        self._save()
        self.user_hidden = False
        self.fullscreen_hidden = False      # 提醒比免打扰重要
        self._apply_visibility()
        self._wake()
        self.jump_t = 0
        self.say(random.choice(TODO_FIRE_LINES).format(text="；".join(r["text"] for r in due)), 10)
        self.voice(VOICES["remind"])

    def _delete_todo(self, r: dict) -> None:
        if r in self.cfg["reminders"]:
            self.cfg["reminders"].remove(r)
            self._save()
            self.say("好～这条提醒删掉啦", 2)

    # 整点报时
    def _chime_tick(self) -> None:
        now = datetime.now()
        if self.cfg["chime"] and now.minute == 0 and now.hour != self.last_chime_hour:
            self.last_chime_hour = now.hour
            if self.state not in ("sleep", "nibble", "travel"):
                self.jump_t = 0
                self.say(random.choice(CHIME_LINES).format(h=now.hour), 4)

    # 系统状态
    def _sys_tick(self) -> None:
        if not self.cfg["sys_watch"]:
            return
        cpu, mem, bat = winsys.cpu_percent(), winsys.memory_percent(), winsys.battery()
        self.cpu_high = self.cpu_high + 1 if cpu is not None and cpu >= CPU_WARN else 0
        self.mem_high = self.mem_high + 1 if mem is not None and mem >= MEM_WARN else 0
        if self.cpu_high >= 2:
            self._sys_warn("cpu", random.choice(CPU_LINES).format(v=int(cpu)))
        elif self.mem_high >= 2:
            self._sys_warn("mem", random.choice(MEM_LINES).format(v=int(mem)))
        if bat:
            pct, charging = bat
            if charging:
                self.battery_warned.clear()
            else:
                for level in BATTERY_WARN:
                    if pct <= level and level not in self.battery_warned:
                        self.battery_warned.add(level)
                        self._sys_warn("bat", random.choice(BATTERY_LINES).format(p=pct), force=True)
                        break

    def _sys_warn(self, kind: str, text: str, force: bool = False) -> None:
        if not force and time.time() - self.last_warn.get(kind, 0) < SYS_WARN_COOLDOWN:
            return
        self.last_warn[kind] = time.time()
        if self.state == "sleep":
            self._wake()
        self.jump_t = 0
        self.say(text, 6)

    def sys_summary(self) -> str:
        mem, bat = winsys.memory_percent(), winsys.battery()
        parts = [f"内存 {int(mem)}%" if mem is not None else ""]
        if bat:
            parts.append(f"电量 {bat[0]}%{'（充电中）' if bat[1] else ''}")
        return " · ".join(x for x in parts if x)

    # 养成：饱食度、心情
    def _hunger(self, d: float) -> None:
        self.cfg["hunger"] = max(0.0, min(100.0, self.cfg["hunger"] + d))

    def _mood(self, d: float) -> None:
        self.cfg["mood"] = max(0.0, min(100.0, self.cfg["mood"] + d))

    def _stats_tick(self) -> None:
        self._hunger(-HUNGER_DECAY)
        self._mood(-MOOD_DECAY * (2 if self.cfg["hunger"] < 25 else 1))   # 饿着心情掉得快
        self._save()

    @staticmethod
    def _bar(v: float) -> str:
        n = round(v / 20)
        return "■" * n + "□" * (5 - n)

    def _every_second(self) -> None:
        self._pomo_tick()
        if self._demo_on():
            return                              # 演示模式：不弹提醒、报时
        self._todo_tick()
        self._chime_tick()
        self.stat_tick += 1
        if self.stat_tick % 30 == 0:
            self._sys_tick()
        if self.stat_tick % 60 == 0:
            self._stats_tick()

    def _add_tool_actions(self, m: QMenu) -> None:
        """番茄钟、提醒、报时等：右键菜单和托盘菜单共用。"""
        pomo = m.addMenu("🍅 番茄钟")
        if self.pomo:
            st = pomo.addAction(self.pomo_status())
            st.setEnabled(False)
            pomo.addAction("停止番茄钟", self.pomo_stop)
        else:
            pomo.addAction(f"开始专注（{self.cfg['pomo_focus']} 分钟 + 休息 {self.cfg['pomo_break']} 分钟）",
                           self.pomo_start)
        done = pomo.addAction(f"已完成 {self.cfg['pomos_done']} 个番茄")
        done.setEnabled(False)

        todo = m.addMenu("📝 提醒事项")
        todo.addAction("添加提醒……", self.add_todo)
        if self.cfg["reminders"]:
            todo.addSeparator()
            for r in self.cfg["reminders"]:
                label = f"{r['at'][5:]}  {r['text']}（点一下删除）"
                todo.addAction(label, lambda r=r: self._delete_todo(r))

        remind = m.addMenu("☕ 休息提醒")
        for label, mins in (("关闭", 0), ("每 30 分钟", 30), ("每 45 分钟", 45), ("每 60 分钟", 60)):
            a = remind.addAction(label)
            a.setCheckable(True)
            a.setChecked(self.cfg["remind_min"] == mins)
            a.triggered.connect(lambda _=False, v=mins: self._set_remind(v))

        for key, label, on_msg, off_msg in (
                ("chime", "整点报时", "整点报时交给奶蛙！", "好～不报时啦"),
                ("hide_fullscreen", "全屏时自动躲起来（游戏、视频）", "主人全屏的时候奶蛙会乖乖躲好～", "奶蛙会一直陪着主人！"),
                ("sys_watch", "电脑状态提醒（CPU、内存、电量）", "奶蛙会帮主人盯着电脑的！", "好～不盯着电脑了")):
            a = QAction(label, m, checkable=True, checked=self.cfg[key])
            a.toggled.connect(lambda on, k=key, a1=on_msg, a2=off_msg: self._toggle_cfg(k, on, a1, a2))
            m.addAction(a)
        summary = self.sys_summary()
        if summary:
            info = m.addAction(summary)
            info.setEnabled(False)

    # ---------- 演示模式 ----------
    def set_demo(self, on: bool) -> None:
        failed = self.demo.set_on(on)
        if on:
            self._set_state("idle", 5)
            self.say("开拍！奶蛙准备好了～（Ctrl+Alt+数字 叫我做动作）", 4)
            self.tray.showMessage("演示模式已打开", "Ctrl+Alt+1 出场 · 3 吃文件 · 4 换装 · 5 气球 · 9 红衣奶蛙\n"
                                  "全部快捷键在右键菜单 → 🎬 演示快捷键", self.windowIcon(), 6000)
            if failed:
                QTimer.singleShot(4200, lambda: self.say(f"这几个快捷键被别的软件占用了：{'、'.join(failed)}", 4))
        else:
            self.say("收工～辛苦啦！", 2.5)

    def nativeEvent(self, event_type, message):
        """收到演示模式的全局快捷键（Windows 消息 WM_HOTKEY）。"""
        if bytes(event_type) == b"windows_generic_MSG" and getattr(self, "demo", None) \
                and self.demo.native_event(message):
            return True, 0
        return super().nativeEvent(event_type, message)

    # ---------- 不知火舞模式 ----------
    def _mai(self) -> bool:
        return self.cfg["outfit"].get("dress") == "kunoichi"

    def set_mai(self, on: bool) -> None:
        if on == self._mai():
            return
        if on:
            self.cfg["outfit_before_mai"] = dict(self.cfg["outfit"])
            self.cfg["outfit"] = dict(outfit.PRESETS["不知火舞"])
        else:
            before = self.cfg.pop("outfit_before_mai", None)
            self.cfg["outfit"] = dict(before) if before and before.get("dress") != "kunoichi" \
                else dict(outfit.DEFAULT_OUTFIT)
        self._save()
        self._touch()
        self._wake()
        if on:
            self._hearts(4)
            self.pose("kungfu", 2.5, random.choice(MAI_ON_LINES))
            self.voice("gagadilaxia")
        else:
            self._set_state("idle", 2)
            self.say(random.choice(MAI_OFF_LINES), 2.5)

    # ---------- 装扮 ----------
    def _add_outfit_menu(self, m: QMenu) -> None:
        cur = self.cfg["outfit"]
        sets = m.addMenu("✨ 整套搭配")
        for name, preset in outfit.PRESETS.items():
            a = sets.addAction(name)
            a.setCheckable(True)
            a.setChecked(all(cur.get(k, outfit.DEFAULT_OUTFIT[k]) == v for k, v in preset.items()))
            a.triggered.connect(lambda _=False, o=preset: self.set_outfit(None, o))
        m.addSeparator()
        for part, title, options in outfit.CATEGORIES:
            sub = m.addMenu(f"{title}：{options.get(cur.get(part, 'none'), '不戴')}")
            for k, label in options.items():
                a = sub.addAction(label)
                a.setCheckable(True)
                a.setChecked(cur.get(part, "none") == k)
                a.triggered.connect(lambda _=False, pt=part, v=k: self.set_outfit(pt, v))
        blush = QAction("腮红", m, checkable=True, checked=bool(cur.get("blush")))
        blush.toggled.connect(lambda on: self.set_outfit("blush", on))
        m.addAction(blush)
        m.addSeparator()
        m.addAction("随机搭配", lambda: self.set_outfit(None, outfit.random_outfit()))
        m.addAction("全部取下", lambda: self.set_outfit(None, dict(outfit.DEFAULT_OUTFIT)))

    def set_outfit(self, part: str | None, value) -> None:
        if part is None:
            self.cfg["outfit"] = dict(value)
        else:
            self.cfg["outfit"] = {**self.cfg["outfit"], part: value}
        self._save()
        self._touch()
        self._wake()
        bare = outfit.is_bare(self.cfg["outfit"])
        if not bare:
            self._hearts(3)
            self._mood(3)
            self.happy_left = 2
        if self.state in ("walk", "follow", "look_away", "pose"):
            self._set_state("idle", 4)        # 停下来给主人看看
        self.say(random.choice(OUTFIT_OFF_LINES if bare else OUTFIT_LINES), 2.5)

    # ---------- 吃文件 ----------
    def _dropped_paths(self, mime) -> list[Path]:
        if not mime.hasUrls():
            return []
        return [Path(u.toLocalFile()) for u in mime.urls() if u.isLocalFile() and u.toLocalFile()]

    def dragEnterEvent(self, e) -> None:
        if not self.cfg["eat_files"] or self.chewing or self.state in ("drag", "fall"):
            return
        paths = self._dropped_paths(e.mimeData())
        if not paths:
            return
        e.acceptProposedAction()
        self._touch()
        self._wake()
        if self.state in ("walk", "follow", "look_away", "pose", "laugh"):
            self._set_state("idle", 5)
        self.happy_left = 5
        self.say(HUNGRY_LINES[0] if len(paths) == 1 else HUNGRY_LINES[1].format(n=len(paths)), 5)

    def dragMoveEvent(self, e) -> None:
        if self.cfg["eat_files"] and not self.chewing and self._dropped_paths(e.mimeData()):
            e.acceptProposedAction()

    def dragLeaveEvent(self, _e) -> None:
        if not self.chewing:
            self.happy_left = 0
            self.say(random.choice(NO_FEED_LINES), 2)

    def dropEvent(self, e) -> None:
        paths = self._dropped_paths(e.mimeData())
        if not paths or self.chewing:
            return
        e.acceptProposedAction()
        self.eat_paths(paths)

    # ---------- 右键菜单召唤 ----------
    def summon_eat(self, paths: list[Path], at_phys: list | None = None) -> None:
        """资源管理器右键"让奶蛙吃掉"：多选时每个文件各来一次，攒一小会儿一起吃。

        at_phys：文件图标在屏幕上的位置（物理像素，由 locate.py 读出来）；没有就用鼠标位置。
        """
        if not self.summon_queue:
            pt = phys_to_logical(*at_phys) if at_phys else None
            self.summon_target = pt or QCursor.pos()
        self.summon_queue += [p for p in paths if p not in self.summon_queue]
        self.summon_timer.start(400)

    def _flush_summon(self) -> None:
        if self.chewing:
            self.summon_timer.start(500)   # 还在嚼上一口，等等
            return
        paths, self.summon_queue = self.summon_queue, []
        if not paths:
            return
        self._touch()
        self._wake()
        self.inflate = 0.0
        if self.cfg.get("eat_style", "tongue") == "tongue":
            self._approach_for_tongue(self.summon_target, paths)
        else:
            self.say(random.choice(SUMMON_LINES), 1.8)
            self._start_travel(self.summon_target, paths)

    # ---------- 用舌头卷文件 ----------
    def _mouth_global(self) -> QPointF:
        mx, my = self._mouth_pos()
        return QPointF(self.x() + mx, self.y() + my)

    def _approach_for_tongue(self, target, paths: list[Path]) -> None:
        """待在地上：够得着就直接伸舌头，够不着先沿着地面走近一点。"""
        screen = QGuiApplication.screenAt(target) or QGuiApplication.primaryScreen()
        g = screen.availableGeometry()
        k = self.cfg["size"] / 0.6
        half = self.pix["front"].width() / 2
        dx = target.x() - self.cx
        here = QGuiApplication.screenAt(QPoint(int(self.cx), int(self.fy) - 5))
        on_ground = abs(self.fy - g.bottom()) < 3 and here is screen
        if on_ground and abs(dx) <= TONGUE_REACH * k:
            self._shoot_tongue(target, paths)
            return
        side = 1 if dx >= 0 else -1
        tx = target.x() - side * TONGUE_STAND * k
        tx = min(max(tx, g.left() + half), g.right() - half)
        self.say(random.choice(SUMMON_LINES), 1.8)
        self._start_travel(QPoint(int(tx), g.bottom()), paths, on_arrive=lambda: self._shoot_tongue(target, paths),
                           ground=True)

    def _shoot_tongue(self, target, paths: list[Path]) -> None:
        if not any(p.exists() for p in paths):
            self.eat_paths(paths)            # 都不在了：交给 eat_paths 说"不能吃"
            return
        first = next(p for p in paths if p.exists())
        ov = tongue.TongueOverlay(self._mouth_global(), QPointF(target), first, len(paths), self.cfg["size"])
        ov.show()
        self.tongue = {"ov": ov, "paths": paths, "demo": self.demo_eat}
        self.demo_eat = False
        self._set_state("tongue", tongue.TOTAL_S)
        self.say(random.choice(TONGUE_LINES), 1.5)

    def _tongue_tick(self) -> None:
        tg = self.tongue
        if not tg:
            self._set_state("idle", 1)
            return
        tg["ov"].set_mouth(self._mouth_global())
        tg["ov"].step(self.state_time)
        if self.state_time >= tongue.TOTAL_S:
            self.tongue = None
            tg["ov"].close()
            tg["ov"].deleteLater()
            self._set_state("idle", 0)
            if tg.get("demo"):
                # 演示：只假装吃，文件不进回收站
                self.chewing = True
                self._start_nibble(count=1, dur=FEED_NIBBLE_S, bites=FEED_BITES)
                self.nibble["result"] = (list(tg["paths"]), [])
                self.say(random.choice(NIBBLE_LINES), 1.5)
            else:
                self.eat_paths(tg["paths"], quick=True)   # 卷进嘴里了，开啃

    # ---------- 连点吹成气球 ----------
    def _pump(self) -> bool:
        """连续快速点击 = 往它肚子里吹气。返回 True 表示这次点击用来吹气了。"""
        now = time.time()
        self.pump_streak = self.pump_streak + 1 if now - self.last_click < PUMP_GAP_S else 1
        self.last_click = now
        if self.pump_streak < 3 and self.inflate == 0:
            return False                      # 前两下还是普通的点
        if self.state not in ("idle", "watch", "look_away", "pose", "walk", "follow", "eat", "laugh", "sleep"):
            return False
        if self.state != "idle":
            self._set_state("idle", 5)          # 笑到一半、睡着了也停下来，开始吹气（会顺便停掉笑声）
        self.inflate = min(1.0, self.inflate + PUMP_STEP)
        self.jump_t = -1
        stage = int(self.inflate * (len(INFLATE_LINES) - 1))
        self.say(INFLATE_LINES[stage], 1.2)
        if self.inflate >= 1.0:
            self._start_balloon()
        return True

    def _start_balloon(self) -> None:
        self._mood(3)
        self._set_state("balloon", BALLOON_MAX_S)
        self.balloon = {"sway": random.uniform(0, 6.28)}
        self.say(random.choice(BALLOON_LINES), 3)

    def _balloon_tick(self, dt: float, left: float, right: float, half: float) -> None:
        b = self.balloon
        self.fy -= BALLOON_RISE * dt
        self.cx += math.sin(self.t * 1.3 + b["sway"]) * 35 * dt
        self.cx = min(max(self.cx, left + half * 2), right - half * 2)
        screen_top = (QGuiApplication.screenAt(self.geometry().center()) or
                      QGuiApplication.primaryScreen()).availableGeometry().top()
        string_len = BALLOON_STRING * self.cfg["size"] / 0.6
        head_top = self.fy - string_len - self.pet_h * (1 + BALLOON_SY)
        if head_top < screen_top or self.state_time > self.state_len:   # 头碰到屏幕顶就破
            self._pop_balloon()

    def _pop_balloon(self) -> None:
        mx, my = self._mouth_pos()
        for _ in range(10):
            self.particles.append(Particle(random.choice(["✦", "✧", "·"]), mx + random.uniform(-40, 40),
                                           my + random.uniform(-10, 60), random.uniform(-120, 120),
                                           random.uniform(-120, 20), random.uniform(0.5, 0.9),
                                           random.randint(8, 13), gravity=300, colour=(255, 210, 90)))
        self.inflate = 0.0
        self.pump_streak = 0
        self.vx, self.vy = 0.0, -200.0
        self.soft_fall = True
        self._set_state("fall", 0)
        self.say(random.choice(POP_LINES), 2.5)

    # ---------- 爬到文件那里 ----------
    def _start_travel(self, target, paths: list[Path], on_arrive=None, ground: bool = False) -> None:
        """爬过去。ground=True：target 就是脚要站的地方（沿着地面走）；否则让嘴巴对准 target。"""
        screen = QGuiApplication.screenAt(target) or QGuiApplication.primaryScreen()
        g = screen.availableGeometry()
        half = self.pix["front"].width() / 2
        # 让嘴巴对准鼠标点（文件图标的位置）
        tx = min(max(float(target.x()), g.left() + half), g.right() - half)
        ty = float(g.bottom()) if ground else float(target.y()) + self.pet_h * (1 - MOUTH_Y)
        # 图标在屏幕顶上时也要对准，气泡露出屏幕外面一点没关系
        ty = min(max(ty, g.top() + self.pet_h * (1 - MOUTH_Y)), float(g.bottom()))
        dist = math.hypot(tx - self.cx, ty - self.fy)
        self.travel = {"tx": tx, "ty": ty, "paths": paths, "on_arrive": on_arrive,
                       "speed": min(max(dist / TRAVEL_MAX_S, 300.0), 1600.0), "vx": 0.0, "vy": 0.0}
        self._set_state("travel", 0)

    def _travel_tick(self, dt: float, left: float, right: float, ground: float, half: float) -> None:
        tr = self.travel
        dx, dy = tr["tx"] - self.cx, tr["ty"] - self.fy
        dist = math.hypot(dx, dy)
        step = tr["speed"] * dt
        if dist <= step:
            self.cx, self.fy = tr["tx"], tr["ty"]
            self._set_state("idle", 0)
            if tr.get("on_arrive"):
                tr["on_arrive"]()
            else:
                self.eat_paths(tr["paths"])
            return
        tr["vx"], tr["vy"] = dx / dist, dy / dist
        self.cx += tr["vx"] * step
        self.fy += tr["vy"] * step
        if abs(dx) > 2:
            self.direction = 1 if dx > 0 else -1

    def eat_paths(self, paths: list[Path], quick: bool = False) -> None:
        if self.chewing:
            return
        safe = [p for p in paths if p.exists() and not recycle.is_protected(p, [HERE])]
        refused = len(paths) - len(safe)
        if not safe:
            self.happy_left = 0
            self.pose("cross_arms", 3, random.choice(REFUSE_FILE_LINES))
            return
        self.chewing = True
        # 一口一口啃（动画），同时后台把文件送进回收站，两边都完成了再结算
        self._start_nibble(folder=any(p.is_dir() for p in safe), count=len(safe),
                           dur=FEED_NIBBLE_S if quick else NIBBLE_S, bites=FEED_BITES if quick else NIBBLE_BITES)
        self.say(random.choice(NIBBLE_LINES) if not refused else f"有 {refused} 个不能吃，其他的奶蛙开动啦！", 1.5 if not refused else 2.5)
        hwnd = int(self.winId())
        threading.Thread(target=lambda: self.files_eaten.emit(*recycle.to_recycle_bin(safe, hwnd)),
                         daemon=True).start()

    def _after_eat_files(self, done: list, failed: list) -> None:
        if self.state == "nibble":
            self.nibble["result"] = (done, failed)   # 还在啃，啃完再说
            return
        self._finish_eat(done, failed)

    def _start_nibble(self, folder: bool = False, count: int = 1, food: str | None = None,
                      dur: float = NIBBLE_S, bites: int = NIBBLE_BITES, on_done=None) -> None:
        """开始一口一口地啃：文件（folder/count）或者食物（food = emoji）。"""
        self.nibble = {"folder": folder, "count": count, "food": food, "dur": dur, "total": bites,
                       "on_done": on_done, "result": None, "bites": 0, "seed": random.random()}
        self._set_state("nibble", dur)

    def _nibble_tick(self) -> None:
        nb = self.nibble
        bite_dt = nb["dur"] / nb["total"]
        n = min(nb["total"], int(self.state_time / bite_dt) + 1)
        if n > self.nibble["bites"]:          # 新咬了一口：溅碎屑
            self.nibble["bites"] = n
            mx, my = self._mouth_pos()
            colours = ([(240, 170, 120), (210, 140, 90)] if nb["food"] else
                       [(235, 190, 70), (210, 160, 50)] if nb["folder"] else [(250, 250, 250), (200, 200, 205)])
            for _ in range(random.randint(4, 7)):
                self.particles.append(Particle("▪", mx + random.uniform(-14, 14), my + 4,
                                               random.uniform(-70, 70), random.uniform(-110, -30),
                                               random.uniform(0.6, 1.0), random.randint(5, 8), gravity=700,
                                               colour=random.choice(colours)))
        if self.state_time >= nb["dur"]:
            if nb["on_done"]:                 # 喂食：咬完就去嚼
                nb["on_done"]()
            elif nb["result"] is not None:
                self._finish_eat(*self.nibble["result"])
            else:
                self._set_state("eat", 30)   # 文件还没处理完（比如大文件夹），先嚼着等
                self.happy_left = 30

    def _mouth_pos(self) -> tuple[float, float]:
        """嘴巴在窗口里的大概位置（正面图，眼睛下面一点）。"""
        h = self.pix["front"].height()
        return self.width() / 2, self.height() - h * (1 - MOUTH_Y)

    def _draw_nibbled_file(self, p: QPainter) -> None:
        """画一个正在被啃的文件：从上往下被咬掉，咬口是一排月牙。"""
        s = self.cfg["size"]
        mx, my = self._mouth_pos()
        fw = 52 * s / 0.6
        fh = fw * 1.25
        nb = self.nibble
        bite_dt = nb["dur"] / nb["total"]
        eaten = min(1.0, nb["bites"] / nb["total"])   # 已经啃掉的比例（按口算，一口一截）
        if nb["food"]:
            fw *= 0.8
            fh = fw
        phase = (self.state_time % bite_dt) / bite_dt
        push = math.sin(phase * math.pi) * 3                    # 每口往嘴里送一下
        if eaten >= 1.0:
            return
        top = my - eaten * fh - push + 2                        # 被咬的边始终在嘴边
        x0 = mx - fw / 2
        rect = QRectF(x0, top, fw, fh)

        shape = QPainterPath()
        if nb["food"]:
            shape.addRect(rect)
        elif self.nibble["folder"]:
            tab = QRectF(x0, top + fh * 0.08, fw * 0.45, fh * 0.14)
            shape.addRoundedRect(tab, 3, 3)
            shape.addRoundedRect(QRectF(x0, top + fh * 0.16, fw, fh * 0.84), 4, 4)
            shape = shape.simplified()
        else:
            fold = fw * 0.28
            shape.moveTo(x0, top)
            shape.lineTo(x0 + fw - fold, top)
            shape.lineTo(x0 + fw, top + fold)
            shape.lineTo(x0 + fw, top + fh)
            shape.lineTo(x0, top + fh)
            shape.closeSubpath()

        # 咬掉的部分：嘴巴以上全部去掉，再在咬口上挖一排圆
        cut = QPainterPath()
        cut.setFillRule(Qt.WindingFill)   # 圆和矩形叠在一起时按并集算，不然重叠处会留下圆圈
        cut.addRect(QRectF(x0 - 20, top - 50, fw + 40, (my + 2 - push) - (top - 50)))
        rng = random.Random(self.nibble["seed"] + self.nibble["bites"])
        r = fw * 0.16
        cx = x0 - r * 0.3
        while cx < x0 + fw + r:
            cut.addEllipse(QPointF(cx, my + 2 - push), r, r * rng.uniform(0.8, 1.1))
            cx += r * rng.uniform(1.4, 1.8)
        visible = shape.subtracted(cut.simplified())

        p.save()
        if nb["food"]:
            # 食物：emoji 本身，被咬掉的部分裁掉
            p.setClipPath(visible)
            p.setFont(QFont("Segoe UI Emoji", max(8, int(fw * 0.62))))
            p.setPen(QColor(0, 0, 0))
            p.drawText(rect, Qt.AlignCenter, nb["food"])
            p.restore()
            return
        if self.nibble["folder"]:
            p.setPen(QPen(QColor(190, 140, 40), 1.4))
            p.setBrush(QColor(250, 200, 80))
        else:
            p.setPen(QPen(QColor(150, 150, 160), 1.4))
            p.setBrush(QColor(255, 255, 255))
        p.drawPath(visible)
        p.setClipPath(visible)
        if not self.nibble["folder"]:
            # 纸上的字（几条灰线）和折角
            p.setPen(QPen(QColor(190, 190, 200), max(1.0, 2 * s)))
            for i in range(5):
                y = top + fh * (0.32 + i * 0.13)
                p.drawLine(QPointF(x0 + fw * 0.16, y), QPointF(x0 + fw * (0.84 if i % 2 == 0 else 0.62), y))
            fold = fw * 0.28
            corner = QPainterPath()
            corner.moveTo(x0 + fw - fold, top)
            corner.lineTo(x0 + fw - fold, top + fold)
            corner.lineTo(x0 + fw, top + fold)
            p.setPen(QPen(QColor(150, 150, 160), 1.2))
            p.setBrush(QColor(225, 225, 232))
            p.drawPath(corner)
        p.setClipping(False)
        if self.nibble["count"] > 1:   # 一次吃好几个：右下角标数量
            p.setFont(QFont("Microsoft YaHei", max(7, int(9 * s / 0.6)), QFont.Bold))
            badge = QRectF(x0 + fw * 0.55, top + fh * 0.78, fw * 0.6, fh * 0.28)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(230, 80, 70))
            p.drawRoundedRect(badge, 8, 8)
            p.setPen(QColor(255, 255, 255))
            p.drawText(badge, Qt.AlignCenter, f"×{self.nibble['count']}")
        p.restore()

    def _finish_eat(self, done: list, failed: list) -> None:
        self.chewing = False
        self.happy_left = 0
        if done:
            self.cfg["eaten"] += len(done)
            self._love(1)
            self._hunger(min(25, 8 * len(done)))
            self._set_state("eat", CHEW_S)
            self.happy_left = CHEW_S
            name = done[0].name if len(done) == 1 else f"{len(done)} 个文件"
            if len(name) > 14:
                name = name[:12] + "…"
            self.say(random.choice(ATE_LINES).format(name=name), 3)
            # 嚼完了哈哈大笑
            self.after_chew = lambda: (self.say("呀哈哈哈！好饱好饱～", 2.5), self.laugh())
            if failed:
                QTimer.singleShot(3000, lambda: self.say(f"呜……有 {len(failed)} 个太硬了，咽不下去", 2.5))
        else:
            self.pose("cross_arms", 3, "呜……咽不下去……")

    def _open_recycle_bin(self) -> None:
        subprocess.Popen(["explorer.exe", "shell:RecycleBinFolder"])

    def _toggle_shell_menu(self, on: bool) -> None:
        try:
            if on:
                shell_menu.install()
                self.say("在文件上右键就能召唤奶蛙啦！（Win11 在\"显示更多选项\"里）", 5)
            else:
                shell_menu.uninstall()
                self.say("右键菜单里的奶蛙下班啦～", 2.5)
        except OSError:
            self.say("设置失败了……", 2.5)

    def _toggle_eat_files(self, on: bool) -> None:
        self.cfg["eat_files"] = on
        self._save()
        self.say("肚子饿饿～有不要的文件就给奶蛙吧！" if on else "好～奶蛙不乱吃东西了", 2)

    def _pet_head(self) -> None:
        self.pet_rub = 0
        self.happy_left = 1.8
        self._hearts(3)
        self._love(1)
        self._mood(6)
        if self.state == "sleep":
            self.say("嗯……主人……（蹭蹭）", 2)
        else:
            if self.state in ("walk", "follow", "look_away", "pose", "watch"):
                self._set_state("idle", 3)
            self.say(random.choice(PET_LINES), 2)
            if random.random() < 0.5:
                self.laugh()

    def fall_asleep(self, secs: float) -> None:
        self._set_state("sleep", secs)
        self.say(random.choice(SLEEP_LINES), 1.8)
        if VOICES["sleep"]:
            self.voice(VOICES["sleep"])

    def _remind(self) -> None:
        self._wake()
        self.pose("kungfu", 6, "干巴爹！" + random.choice(REMIND_LINES))
        self.voice(VOICES["remind"])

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
            self.say(random.choice(DRAG_LINES), 1.5)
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
        elif self.state == "balloon":
            self._pop_balloon()                 # 飞着的时候再点一下：戳破
        elif self.state in ("travel", "nibble", "tongue"):
            pass                                # 忙着呢
        elif self._pump():
            pass                                # 连点：在吹气（优先于大笑，不然笑起来就吹不动了）
        elif self.state == "laugh":
            self.say(random.choice(["哈哈哈哈哈", "停不下来了啦——"]), 1.5)   # 笑的时候只能笑，不插配音
        elif not self._wake():
            self.jump_t = 0
            pool = LINES + (LOVE_LINES if self.cfg["affection"] >= 20 else [])
            if self.state in ("look_away", "pose", "watch"):
                self._set_state("idle", 2)
            self._mood(1)
            r = random.random()
            if self._mai():
                # 不知火舞模式：一半时间摆个架势说一句配音
                if r < 0.5:
                    name = random.choice(MAI_VOICES)
                    self.pose("kungfu", 1.8, VOICE_NAMES.get(name, "♪"))
                    self.voice(name)
                elif r < 0.6:
                    self.say(random.choice(CLICK_LAUGH_LINES), 2)
                    self.laugh()
                else:
                    self.say(random.choice(MAI_LINES))
            elif r < CLICK_LAUGH_CHANCE:
                self.say(random.choice(CLICK_LAUGH_LINES), 2)
                self.laugh()
            elif r < CLICK_LAUGH_CHANCE + CLICK_VOICE_CHANCE:
                name = random.choice(VOICES["click"])
                self.say(VOICE_NAMES.get(name, "♪"), 2)
                self.voice(name)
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
        ate = m.addAction(f"已吃掉 {self.cfg['eaten']} 个文件")
        ate.setEnabled(False)
        st = m.addAction(f"饱食度 {self._bar(self.cfg['hunger'])} {int(self.cfg['hunger'])}   "
                         f"心情 {self._bar(self.cfg['mood'])} {int(self.cfg['mood'])}")
        st.setEnabled(False)
        if self.pomo:
            ps = m.addAction(f"🍅 {self.pomo_status()}")
            ps.setEnabled(False)
        m.addSeparator()

        feed_menu = m.addMenu("🍙 喂食")
        for name, emoji in FOODS.items():
            feed_menu.addAction(f"{emoji} {name}", lambda n=name: self.feed(n))

        follow = QAction("跟着鼠标走", m, checkable=True, checked=self.cfg["follow"])
        follow.toggled.connect(self._toggle_follow)
        m.addAction(follow)
        walk = QAction("允许散步", m, checkable=True, checked=self.cfg["walk"])
        walk.toggled.connect(self._toggle_walk)
        m.addAction(walk)
        if self.state == "sleep":
            m.addAction("☀️ 叫醒它", self._wake)
        else:
            m.addAction("💤 哄它睡觉", lambda: self.fall_asleep(40))

        if self.state != "sleep":
            m.addAction("😆 哈哈大笑", lambda: (self.say("哈哈哈哈哈哈哈", 4), self.laugh(full=True)))
            pose_menu = m.addMenu("🕺 摆姿势")
            pose_menu.addAction("练功", lambda: self.pose("kungfu", 5, "哈！"))
            pose_menu.addAction("抱手臂", lambda: self.pose("cross_arms", 5, "嗯哼"))

        mai = QAction("🔥 不知火舞模式", m, checkable=True, checked=self._mai())
        mai.toggled.connect(self.set_mai)
        m.addAction(mai)
        self._add_outfit_menu(m.addMenu("👗 装扮"))

        eat_menu = m.addMenu("🗑️ 吃文件")
        eat = QAction("允许吃文件（拖到我身上）", eat_menu, checkable=True, checked=self.cfg["eat_files"])
        eat.toggled.connect(self._toggle_eat_files)
        eat_menu.addAction(eat)
        style = eat_menu.addMenu("右键召唤时怎么吃")
        for key, label in (("tongue", "👅 站在地上用舌头卷过来"), ("crawl", "🐾 爬到文件那里啃")):
            a = style.addAction(label)
            a.setCheckable(True)
            a.setChecked(self.cfg.get("eat_style", "tongue") == key)
            a.triggered.connect(lambda _=False, k=key: (self.cfg.update(eat_style=k), self._save()))
        shell = QAction("在文件右键菜单里显示\"让奶蛙吃掉\"", eat_menu, checkable=True,
                        checked=shell_menu.is_installed())
        shell.toggled.connect(self._toggle_shell_menu)
        eat_menu.addAction(shell)
        eat_menu.addAction("打开回收站（吃错了去这里还原）", self._open_recycle_bin)

        voice_menu = m.addMenu("🎤 配音（不知火舞奶蛙）")
        for f in sorted(VOICE_DIR.glob("*.mp3")):
            label = VOICE_NAMES.get(f.stem, f.stem)
            voice_menu.addAction(label, lambda n=f.stem, t=label: self._play_voice_line(n, t))

        sound_menu = m.addMenu("🔊 声音")
        mute = QAction("开启声音", sound_menu, checkable=True, checked=self.cfg["sound"])
        mute.toggled.connect(self._toggle_sound)
        sound_menu.addAction(mute)
        sound_menu.addSeparator()
        for label, v in (("音量 小", 0.3), ("音量 中", 0.6), ("音量 大", 1.0)):
            a = sound_menu.addAction(label)
            a.setCheckable(True)
            a.setChecked(abs(self.cfg["volume"] - v) < 0.01)
            a.triggered.connect(lambda _=False, v=v: self._set_volume(v))

        self._add_tool_actions(m.addMenu("🧰 小工具"))
        dm = QAction("🎬 演示模式（录视频用）", m, checkable=True, checked=self._demo_on())
        dm.toggled.connect(self.set_demo)
        m.addAction(dm)
        if self._demo_on():
            keys = m.addMenu("🎬 演示快捷键")
            for key, desc, name in demo.CUES:
                keys.addAction(f"Ctrl+Alt+{key}    {desc}", getattr(self.demo, "cue_" + name))

        size_menu = m.addMenu("📏 大小")
        for label, s in (("小", 0.4), ("中", 0.6), ("大", 0.85)):
            a = size_menu.addAction(label)
            a.setCheckable(True)
            a.setChecked(abs(self.cfg["size"] - s) < 0.01)
            a.triggered.connect(lambda _=False, v=s: self._set_size(v))

        auto = QAction("开机自动启动", m, checkable=True, checked=STARTUP_FILE.exists())
        auto.toggled.connect(self._toggle_autostart)
        m.addAction(auto)
        m.addAction("🙈 隐藏奶蛙（点托盘图标找回）", self._toggle_hidden)
        m.addSeparator()
        m.addAction("👋 退出", self._quit)
        m.exec(e.globalPos())

    def _toggle_walk(self, on: bool) -> None:
        self.cfg["walk"] = on
        self._save()
        if not on and self.state == "walk":
            self._set_state("idle", 3)

    def _toggle_follow(self, on: bool) -> None:
        self.cfg["follow"] = on
        self._save()
        self.say("主人等等奶蛙～" if on else "那奶蛙自己去散步啦", 2)
        if not on and self.state == "follow":
            self._set_state("idle", 2)

    def _set_remind(self, mins: int) -> None:
        self.cfg["remind_min"] = mins
        self._save()
        self._apply_remind()
        self.say(f"交给奶蛙吧！每 {mins} 分钟提醒主人一次♪" if mins else "好～不吵主人啦", 2.5)

    def _apply_remind(self) -> None:
        self.remind_timer.stop()
        if self.cfg["remind_min"]:
            self.remind_timer.start(self.cfg["remind_min"] * 60 * 1000)

    def _toggle_sound(self, on: bool) -> None:
        self.cfg["sound"] = on
        self._save()
        if not on:
            self.player.stop()
        self.say("嘘——奶蛙安静下来了" if not on else "奶蛙可以说话啦！", 2)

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
                self.say("以后主人一开机，奶蛙就来陪你！", 2.5)
            else:
                STARTUP_FILE.unlink(missing_ok=True)
                self.say("呜……那奶蛙开机就不来了……", 2.5)
        except OSError:
            self.say("设置失败了……", 2.5)

    def _quit(self) -> None:
        self._save()
        self.tray.hide()
        QApplication.quit()


def phys_to_logical(x: float, y: float):
    """物理像素（屏幕缩放之前）-> Qt 坐标。多屏、每块屏缩放不同也能换算。"""
    for sc in QGuiApplication.screens():
        g, r = sc.geometry(), sc.devicePixelRatio()
        if g.x() <= x < g.x() + g.width() * r and g.y() <= y < g.y() + g.height() * r:
            return QPoint(round(g.x() + (x - g.x()) / r), round(g.y() + (y - g.y()) / r))
    return None


# ---------- 菜单外观 ----------
# 苹果风格的排版（单色 ✓ 和 ›、细分隔线），配色用奶黄色
MENU_QSS = """
QMenu {
    background: #FFFBEA;
    border: 2px solid #F2C94C;
    border-radius: 9px;
    padding: 5px 0px;
    font-family: "Segoe UI", "Microsoft YaHei UI", "Segoe UI Emoji";
    font-size: 9.5pt;
    color: #5A4A1F;
}
QMenu::item {
    padding: 4px 26px 4px 26px;
    margin: 0px 5px;
    border-radius: 5px;
    background: transparent;
}
QMenu::item:selected { background: #FFE27A; color: #3D2F00; }
QMenu::item:disabled { color: #A8956A; background: transparent; }
QMenu::separator { height: 1px; background: #F3E2A8; margin: 5px 12px; }
QMenu::indicator { width: 12px; height: 12px; left: 9px; }
QMenu::indicator:unchecked { image: none; }
QMenu::indicator:checked { image: url(CHECK); }
QMenu::indicator:checked:selected { image: url(CHECK_ON); }
QMenu::right-arrow { image: url(ARROW); width: 8px; height: 10px; right: 9px; }
QMenu::right-arrow:selected { image: url(ARROW_ON); }
"""


def menu_qss() -> str:
    """画好 ✓ 和 › 两个小图标（普通 / 高亮各一份），填进样式表。要在 QApplication 之后调用。"""
    out = Path(os.environ.get("TEMP", HERE)) / "naiwa-buddy-ui"
    out.mkdir(exist_ok=True)
    paths = {}
    for key, colour in (("CHECK", "#5A9E5E"), ("CHECK_ON", "#3D7A41"), ("ARROW", "#B89B55"), ("ARROW_ON", "#3D2F00")):
        img = QImage(48, 48, QImage.Format_ARGB32)
        img.fill(Qt.transparent)
        p = QPainter(img)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(QColor(colour), 6, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        path = QPainterPath()
        if key.startswith("CHECK"):
            path.moveTo(8, 25)
            path.lineTo(19, 36)
            path.lineTo(40, 12)
        else:
            path.moveTo(16, 8)
            path.lineTo(32, 24)
            path.lineTo(16, 40)
        p.drawPath(path)
        p.end()
        f = out / f"{key.lower()}.png"
        img.save(str(f))
        paths[key] = f.as_posix()
    qss = MENU_QSS
    for key in ("CHECK_ON", "ARROW_ON", "CHECK", "ARROW"):   # 先换长的名字
        qss = qss.replace(f"url({key})", f'url("{paths[key]}")')
    return qss


class MenuStyler(QObject):
    """给所有弹出菜单（包括子菜单、托盘菜单）加圆角：窗口要透明，圆角外面才不会是方的白底。"""

    def eventFilter(self, obj, ev) -> bool:
        if ev.type() == QEvent.Polish and isinstance(obj, QMenu) and not obj.property("naiwa_styled"):
            obj.setProperty("naiwa_styled", True)
            obj.setAttribute(Qt.WA_TranslucentBackground)
            obj.setWindowFlags(obj.windowFlags() | Qt.FramelessWindowHint | Qt.NoDropShadowWindowHint)
        return False


INSTANCE_NAME = f"naiwa-buddy-{os.environ.get('USERNAME', 'user')}"
LOCK_FILE = Path(os.environ.get("TEMP", HERE)) / "naiwa-buddy.lock"


def _send_to_running(paths: list[str], wait_s: float, at: list | None = None) -> bool:
    """把要吃的文件交给已经在运行的奶蛙。wait_s 秒内连不上就返回 False。"""
    deadline = time.time() + wait_s
    while True:
        sock = QLocalSocket()
        sock.connectToServer(INSTANCE_NAME)
        if sock.waitForConnected(300):
            sock.write((json.dumps({"eat": paths, "at": at}, ensure_ascii=False) + "\n").encode("utf-8"))
            sock.flush()
            sock.waitForBytesWritten(1000)
            sock.disconnectFromServer()
            return True
        if time.time() > deadline:
            return False
        time.sleep(0.2)


def main() -> None:
    # 用法：pythonw pet.py                 启动奶蛙
    #       pythonw pet.py --eat 文件 ...   让奶蛙吃掉这些文件（资源管理器右键菜单用的）
    #       pythonw pet.py --demo           直接打开演示模式（录宣传视频用）
    args = sys.argv[1:]
    eat = [str(Path(a).resolve()) for a in args[args.index("--eat") + 1:]] if "--eat" in args else []
    # 先趁资源管理器还有焦点，读出文件图标的位置（物理像素）
    at = None
    if eat:
        import locate
        at = locate.file_icon_center(Path(eat[0]))

    app = QApplication(sys.argv[:1])
    app.setQuitOnLastWindowClosed(False)   # 隐藏到托盘时不退出
    app.setStyleSheet(menu_qss())
    styler = MenuStyler(app)
    app.installEventFilter(styler)
    # 只允许一只奶蛙：拿不到锁说明已经有一只（或者别的右键进程正在把它叫出来）
    lock = QLockFile(str(LOCK_FILE))
    lock.setStaleLockTime(0)
    if not lock.tryLock(100):
        if eat:
            _send_to_running(eat, wait_s=15, at=list(at) if at else None)   # 等它启动好再交过去
        sys.exit(0)

    pet = NaiwaPet()
    server = QLocalServer()
    QLocalServer.removeServer(INSTANCE_NAME)   # 上次异常退出留下的
    server.listen(INSTANCE_NAME)

    def on_conn() -> None:
        sock = server.nextPendingConnection()

        def read() -> None:
            while sock.canReadLine():
                try:
                    msg = json.loads(bytes(sock.readLine()).decode("utf-8"))
                except ValueError:
                    continue
                pet.summon_eat([Path(p) for p in msg.get("eat", [])], msg.get("at"))
        sock.readyRead.connect(read)
        sock.disconnected.connect(sock.deleteLater)
    server.newConnection.connect(on_conn)

    pet.show()
    if "--demo" in args:                     # pythonw pet.py --demo：直接进演示模式（录视频用）
        QTimer.singleShot(600, lambda: pet.set_demo(True))
    if eat:
        QTimer.singleShot(800, lambda: pet.summon_eat([Path(p) for p in eat], list(at) if at else None))
    code = app.exec()
    lock.unlock()
    sys.exit(code)


if __name__ == "__main__":
    main()
