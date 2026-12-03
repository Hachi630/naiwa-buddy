"""用桌宠自己的画法，把宣传片要用的动作一帧一帧画成透明图片（public/clips/<名字>/0000.webp …）。

奶蛙在原地做动作，位置的移动（从天而降、飘上天、被甩）交给 Remotion 做；
对话气泡、爱心也在 Remotion 里画（字体更好看）。

用法（在仓库根目录）：python promo/tools/render_clips.py
"""
import json
import math
import os
import shutil
import sys
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["QT_SCALE_FACTOR"] = "1.5"           # 画成 1.5 倍，正好用上高清版素材

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "promo" / "public" / "clips"
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from PIL import Image                            # noqa: E402
from PySide6.QtWidgets import QApplication       # noqa: E402

import pet                                       # noqa: E402

FPS = 30
pet.WIN_W = 900                                  # 窗口放宽，换装、气球都放得下
app = QApplication([])
w = pet.NaiwaPet()
w._save = lambda: None                           # 别改动真实的设置
w._update_gaze = lambda dt: None                 # 眼珠由脚本控制
w.cfg["size"] = 2.0
w.cfg["outfit"] = dict(pet.outfit.DEFAULT_OUTFIT)
w._rescale()
P = pet.outfit.PRESETS


def reset(outfit=None) -> None:
    w.cfg["outfit"] = dict(outfit) if outfit else dict(pet.outfit.DEFAULT_OUTFIT)
    w.state, w.state_time = "idle", 0.0
    w.happy_left = w.blink_left = w.inflate = 0.0
    w.bubble_left, w.bubble_text = 0.0, ""
    w.gaze = [0.0, 0.0]
    w.tap = None
    w.next_tap = 999
    w.jump_t = w.land_t = -1
    w.pose_name = "front"
    w.balloon = {"sway": 0.0}
    for k in w.limbs:
        w.limbs[k] = 0.0


def talk(at: float) -> None:
    """让嘴巴动起来（不画 Qt 的气泡，气泡在 Remotion 里画）。"""
    w.say_t = at
    w.bubble_left, w.bubble_text = 5.0, ""


def render(name: str, frames: int, step) -> None:
    """step(i, t) 每帧设置状态；这里负责时间、四肢、截图。"""
    d = OUT / name
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir(parents=True)
    imgs = []
    for i in range(frames):
        t = i / FPS
        w.t = 100 + t
        step(i, t)
        w._update_limbs(1 / FPS)
        w.particles = []
        if w.bubble_text == "":
            w.bubble_left = max(w.bubble_left, 0.0)
        img = w.grab().toImage()
        imgs.append(Image.fromqimage(img).convert("RGBA"))
    # 所有帧共用一个裁剪框（裁掉四周的透明）
    box = None
    for im in imgs:
        b = im.getbbox()
        if b:
            box = b if box is None else (min(box[0], b[0]), min(box[1], b[1]), max(box[2], b[2]), max(box[3], b[3]))
    pad = 8
    W, H = imgs[0].size
    box = (max(0, box[0] - pad), max(0, box[1] - pad), min(W, box[2] + pad), H)   # 底边保留：脚踩在图片底边
    for i, im in enumerate(imgs):
        im.crop(box).save(d / f"{i:04d}.webp", quality=90, method=4)
    k = imgs[0].width / w.width()                     # 逻辑像素 → 图片像素
    mx, my = w._mouth_pos()
    meta = {"frames": frames, "width": box[2] - box[0], "height": box[3] - box[1],
            "footX": W / 2 - box[0], "footY": H - box[1],
            "mouthX": mx * k - box[0], "mouthY": my * k - box[1],
            "headTop": (w.height() - w.pet_h) * k - box[1]}
    (d / "meta.json").write_text(json.dumps(meta), "utf-8")
    print(f"{name}: {frames} 帧  {meta['width']}x{meta['height']}")


# 1. 站着、眼珠跟着鼠标转圈（2 秒后开始转，一圈 2.5 秒），中间眨两次眼
def idle_gaze(i, t):
    if i == 0:
        reset()
    if t >= 2:
        a = (t - 2) * 2 * math.pi / 2.5
        w.gaze = [math.cos(a) * 0.95, math.sin(a) * 0.7]
    else:
        w.gaze = [0.0, 0.0]
    w.blink_left = 0.12 if abs(t - 1.2) < 0.13 or abs(t - 6.6) < 0.13 else max(0.0, w.blink_left - 1 / FPS)


# 2. 开心挥手 + 说话
def wave(i, t):
    if i == 0:
        reset()
        talk(100)
    w.happy_left = 3


# 3. 张嘴准备伸舌头
def tongue(i, t):
    if i == 0:
        reset()
    w.state, w.state_time = "tongue", t


# 4. 啃 1.5 秒 → 嚼 2.2 秒 → 哈哈大笑 4.5 秒
def eat(i, t):
    if i == 0:
        reset()
        w.nibble = {"folder": False, "count": 1, "food": None, "dur": 1.5, "total": 3, "on_done": None,
                    "result": None, "bites": 0, "seed": 0.4}
    if t < 1.5:
        w.state, w.state_time = "nibble", t
    elif t < 3.7:
        w.state, w.state_time = "eat", t - 1.5
        w.happy_left = 1
    else:
        w.state, w.state_time = "laugh", t - 3.7
        w.happy_left = 0


# 5. 换装：每套 20 帧
OUTFITS = ["女仆", "水手服", "魔法少女", "巫女", "公主（素材）", "哥特萝莉", "猫猫"]   # 最后是小猫版


def outfits(i, t):
    k = i // 20
    if i % 20 == 0:
        reset(P[OUTFITS[k]])
    w.happy_left = 1


# 6. 吹气球：2 秒鼓起来，再 2 秒变成气球晃
def balloon(i, t):
    if i == 0:
        reset()
    if t < 2:
        w.inflate = min(1.0, (int(t / 0.28) + 1) * 0.14)
        w.state = "idle"
    else:
        w.inflate = 1.0
        w.state, w.state_time = "balloon", t - 2


# 7. 被拎起来甩
def shake(i, t):
    if i == 0:
        reset()
    w.state, w.state_time = "drag", t


# 8. 摸头：开心
def pat(i, t):
    if i == 0:
        reset()
    w.happy_left = 2


# 9. 红衣奶蛙：练功架势 + 折扇
def mai(i, t):
    if i == 0:
        reset(P["不知火舞"])
        talk(100)
    w.state, w.state_time = "pose", t
    w.pose_name = "kungfu"


# 11. 摆姿势：练功 45 帧 → 抱手臂 45 帧
def poses(i, t):
    if i == 0:
        reset()
    w.state, w.state_time = "pose", t
    w.pose_name = "kungfu" if i < 45 else "cross_arms"
    w.gaze = [0.6, -0.2] if i >= 45 else [0.0, 0.0]


# 12. 侧身往右走（跟着鼠标走）
def walk(i, t):
    if i == 0:
        reset()
        w.direction = 1
    w.state, w.state_time = "follow", t


# 10. 结尾挥手（原味奶蛙）
def goodbye(i, t):
    if i == 0:
        reset()
        talk(100.3)
    w.happy_left = 3 if t > 0.3 else 0


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    only = set(sys.argv[1:])               # python render_clips.py eat  → 只重画这几段
    _render = render
    render = lambda name, n, fn: _render(name, n, fn) if not only or name in only else None   # noqa: E731
    render("idle_gaze", 240, idle_gaze)
    render("wave", 90, wave)
    render("tongue", 45, tongue)
    render("eat", 246, eat)
    render("outfits", 20 * len(OUTFITS), outfits)
    render("balloon", 120, balloon)
    render("shake", 60, shake)
    render("pat", 60, pat)
    render("mai", 90, mai)
    render("goodbye", 120, goodbye)
    render("poses", 90, poses)
    render("walk", 60, walk)
    # 每段动作的信息（帧数、脚和嘴的位置）写成 TypeScript，给 Remotion 用
    metas = {d.name: json.loads((d / "meta.json").read_text("utf-8")) for d in sorted(OUT.iterdir()) if d.is_dir()}
    (ROOT / "promo" / "src" / "clipsMeta.ts").write_text(
        "// 由 tools/render_clips.py 生成，不要手改\n"
        "export type ClipMeta = {frames: number; width: number; height: number; footX: number; footY: number;"
        " mouthX: number; mouthY: number; headTop: number};\n"
        f"export const CLIPS: Record<string, ClipMeta> = {json.dumps(metas, ensure_ascii=False, indent=2)};\n",
        "utf-8")
    # 声音素材
    audio = ROOT / "promo" / "public" / "audio"
    audio.mkdir(parents=True, exist_ok=True)
    shutil.copy(ROOT / "assets" / "laugh.mp3", audio / "laugh.mp3")
    for f in (ROOT / "assets" / "voice").glob("*.mp3"):
        shutil.copy(f, audio / f.name)
    print("done")
