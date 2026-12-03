# 奶蛙桌宠 naiwa-buddy

[中文](#中文) | [English](#english)

---

## 中文

一只住在桌面上的奶蛙。会散步、眨眼、睡觉、捧腹大笑、练功，还能摸头和投喂。

### 运行

需要 Python 3.10+（Windows）。

```powershell
pip install -r requirements.txt
```

然后双击 `启动奶蛙.bat`，或者：

```powershell
pythonw pet.py
```

### 怎么玩

| 操作 | 效果 |
| --- | --- |
| 左键点它 | 跳一下，说话、说配音或者捧腹大笑（睡着时会被吵醒） |
| 左键拖它 | 拎起来，松手会掉下去，可以扔；摔太重它会抱手臂生气 |
| 鼠标在头上来回蹭 | 摸头，好感度 +1 |
| 右键 | 菜单：喂食、跟随鼠标、散步、哄睡、哈哈大笑、摆姿势、配音、声音、休息提醒、大小、开机自启、退出 |

它还会自己散步、转身看风景、练功、抱手臂、自言自语；太久没人理或者到了深夜会睡着（"嘎觉睡"）。
休息提醒时会扎马步喊"干巴爹"。

点它时的大笑只笑一小段（`LAUGH_SHORT_MS`），右键"哈哈大笑"会把整段笑声放完。

配音放在 `assets/voice/`，用在哪里由 `pet.py` 开头的 `VOICES` 决定，菜单里显示的名字在 `VOICE_NAMES`。

设置和好感度保存在 `config.json`（不进 git）。

### 文件

- `pet.py` - 桌宠本体。台词（`LINES` 等）、笑声长度（`LAUGH_SHORT_MS`）、点击笑的概率（`CLICK_LAUGH_CHANCE`）、配音用法（`VOICES`）都在文件开头
- `cut_sprites.py` - 把 `assets/src/` 里的原图处理成桌宠用的图：三视图切成 `front` / `side` / `back`，姿势图统一大小，大笑 gif 抠掉灰底拼成 `laugh_sheet.png`；半身图和截断的腿会自动接上，所有图的皮肤和肚皮颜色统一成三视图的颜色（`COLOUR_REF`）。换图后重新运行
- `assets/src/` - 原图（三视图、抱手臂、练功、大笑 gif）
- `assets/` - 处理好的图片、笑声；`assets/voice/` - 配音

### 素材说明

奶蛙形象来自网络梗图，笑声音效来自爱给网，版权归原作者所有。本项目仅供个人学习和娱乐使用，如需其他用途请先确认素材授权。

---

## English

A little Naiwa (奶蛙, "milk frog" meme character) that lives on your desktop. It walks around, blinks, naps, laughs until it holds its belly, practises kung fu, and loves head pats and snacks.

### Running it

Requires Python 3.10+ on Windows.

```powershell
pip install -r requirements.txt
```

Then double-click `启动奶蛙.bat`, or run:

```powershell
pythonw pet.py
```

### How to play

| Action | What happens |
| --- | --- |
| Left-click | It hops and says something, plays a voice line, or bursts out laughing (wakes it up if asleep) |
| Left-drag | Pick it up; let go and it falls - you can throw it. Drop it too hard and it crosses its arms in a huff |
| Rub the mouse back and forth over its head | Head pat, affection +1 |
| Right-click | Menu: feed, follow the mouse, wander, put to sleep, big laugh, poses, voice lines, sound, break reminders, size, start with Windows, quit |

On its own it wanders, turns around to admire the view, practises kung fu, crosses its arms and mutters to itself. Leave it alone long enough, or keep it up late at night, and it falls asleep ("嘎觉睡").
Break reminders come with a kung fu stance and a "干巴爹" (ganbatte - you can do it!).

A click laugh is short (`LAUGH_SHORT_MS`); the right-click "哈哈大笑" (big laugh) plays the full laugh.

Voice clips live in `assets/voice/`. Where each one is used is set by `VOICES` at the top of `pet.py`, and their menu labels by `VOICE_NAMES`.

Settings and affection are saved to `config.json` (not tracked by git).

### Files

- `pet.py` - the pet itself. Lines (`LINES` etc.), laugh length (`LAUGH_SHORT_MS`), click laugh chance (`CLICK_LAUGH_CHANCE`) and voice usage (`VOICES`) are all at the top of the file
- `cut_sprites.py` - turns the source images in `assets/src/` into sprites: splits the three-view sheet into `front` / `side` / `back`, resizes the pose images, and removes the grey background from the laugh gif into `laugh_sheet.png`. It also grafts legs onto half-body or cut-off images and recolours skin and belly in every sprite to match the three-view sheet (`COLOUR_REF`). Re-run it after changing images
- `assets/src/` - source images (three-view sheet, crossed arms, kung fu, laugh gif)
- `assets/` - processed sprites and laugh sound; `assets/voice/` - voice clips

### Asset notice

The Naiwa character comes from online meme images and the laugh sound effect is from aigei.com (爱给网). All rights belong to their original creators. This project is for personal learning and fun only - please check the asset licences before using them for anything else.
