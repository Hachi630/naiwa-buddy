# 奶蛙桌宠 naiwa-buddy

<p align="center">
  <img src="docs/promo/preview.gif" width="640" alt="奶蛙宣传片片段：伸舌头卷走文件，然后哈哈大笑">
</p>
<p align="center">
  <a href="docs/promo/naiwa-promo-16x9.mp4">▶ 观看完整宣传片 / Watch the full promo（mp4，约 54 秒）</a>
</p>

[中文](#中文) | [English](#english)

---

## 中文

一只住在桌面上的奶蛙。会散步、眨眼、睡觉、捧腹大笑、练功，还能摸头和投喂。眼珠会跟着你的鼠标转。

正面的奶蛙是拆成部件的：说话时会张嘴，开心时挥手，被拎起来时手脚乱晃，眨眼是眼皮真的盖下来，站着时偶尔跺跺脚。图是按屏幕的真实像素密度画的（高清版在 `assets/hd/`），150% 缩放的屏幕上也很清楚。拆解示意图见 [docs/naiwa_breakdown.png](docs/naiwa_breakdown.png)。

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
| 连续快速点它 | 越吹越鼓，变成气球飞起来；飞的时候再点一下就"啪"地戳破 |
| 把文件拖到它身上 | 吃掉文件 = 送进回收站（可以还原） |
| 右键 | 菜单：喂食、跟随鼠标、散步、哄睡、哈哈大笑、摆姿势、不知火舞模式、装扮、吃文件、配音、声音、休息提醒、大小、开机自启、退出 |

**吃文件：** 从资源管理器把文件或文件夹拖到奶蛙身上，它会吃掉。文件是放进 Windows 回收站，不是永久删除，吃错了右键 → 吃文件 → 打开回收站还原。
如果某个文件进不了回收站（比如网络盘上的、特别大的），Windows 会弹窗提醒"将被永久删除"，确认了才会删。
它不吃磁盘根目录和自己的程序文件夹。右键 → 吃文件 可以关掉这个功能。它会把文件一口一口啃掉（掉纸屑），嚼一会儿，然后哈哈大笑。喂食也是先一口口咬，再嚼。

**文件右键菜单召唤：** 右键奶蛙 → 吃文件 → 勾选"在文件右键菜单里显示'让奶蛙吃掉'"。之后在资源管理器里右键文件或文件夹就能叫奶蛙来吃：默认它会站在地上，伸出舌头把文件卷回嘴里吃掉（够不着就先沿着地面走近一点）；也可以在 吃文件 → 右键召唤时怎么吃 里改成"爬到文件那里啃"。文件图标的位置是用 Windows 的 UI 自动化读出来的，读不到时用鼠标位置（奶蛙没开的话会先把它叫出来）。Windows 11 上要先点"显示更多选项"，或者按住 Shift 再右键。这个开关写的是当前用户的注册表（`HKCU\Software\Classes`），取消勾选就会删掉；也可以运行 `python shell_menu.py install` / `uninstall`。

同一时间只会有一只奶蛙，重复启动会自动退出。

它还会自己散步、转身看风景、练功、抱手臂、自言自语；太久没人理或者到了深夜会睡着。闲着时常常侧身捧着肚子看着你（鼠标在哪边就转向哪边）。
休息提醒时会扎马步喊"干巴爹"。

点它时的大笑只笑一小段（`LAUGH_SHORT_MS`），右键"哈哈大笑"会把整段笑声放完。

配音放在 `assets/voice/`，用在哪里由 `pet.py` 开头的 `VOICES` 决定，菜单里显示的名字在 `VOICE_NAMES`。

台词是二次元桌宠的口吻，全部集中在 `pet.py` 开头的"台词"一节，可以随便改。

设置和好感度保存在 `config.json`（不进 git）。

### 装扮（右键 → 装扮）

- **衣服**：女仆装、水手服、魔法少女裙、巫女服、碎花连衣裙、芭蕾纱裙、哥特洛丽塔（都带小裙子）
- **帽子**：派对帽、小皇冠、蝴蝶结、贝雷帽、魔法帽、厨师帽、绅士礼帽、猫耳朵、兔耳朵、圣诞帽、花环、天使光环、草帽、头顶小草
- **眼镜**：墨镜、圆框眼镜、爱心眼镜、星星眼镜、单片眼镜、像素墨镜
- **颈饰**：红/蓝/条纹围巾、小领结、铃铛项圈、珍珠项链、超人披风
- **脸上**：小胡子、猫胡须、创可贴、星星贴纸，还有腮红
- **素材款**：水晶头冠、晚礼服（来自 Glitch 游戏公开的 CC0 美术，见 `assets/outfit_src/glitch/LICENSE.txt`）
- **整套搭配**：不知火舞、公主、魔法少女、女仆、水手服、巫女、哥特萝莉、芭蕾、绅士、大厨、猫猫、圣诞、度假、天使、超级英雄、派对

**演示模式**（右键 → 🎬 演示模式，或者用 `pythonw pet.py --demo` 直接启动）：录宣传视频用。打开后奶蛙不会自己乱走、睡觉、自言自语，也不弹报时和提醒，只听你的快捷键（录屏软件在前台也能按）：

| 快捷键 | 动作 |
|---|---|
| Ctrl+Alt+1 | 从天而降（出场） |
| Ctrl+Alt+2 | 正面站好、看着鼠标 |
| Ctrl+Alt+3 | 伸舌头吃掉鼠标那里的演示文件（不会删真文件） |
| Ctrl+Alt+4 | 换下一套衣服 |
| Ctrl+Alt+5 | 吹成气球飞走 |
| Ctrl+Alt+6 | 摸摸头、冒爱心 |
| Ctrl+Alt+7 | 拎起来甩一甩 |
| Ctrl+Alt+8 | 挥手说再见 |
| Ctrl+Alt+9 | 红衣奶蛙 变身 / 变回 |
| Ctrl+Alt+0 | 哈哈大笑 |
| Ctrl+Alt+Q / W / E | 开始番茄钟 / 整点报时 / 电量低提醒 |
| Ctrl+Alt+R | 装扮全部取下 |

**宣传片**（`promo/` 文件夹，用 Remotion 做的）：横版（16:9）和竖版（9:16）两个版本，内容一样，约 47 秒。奶蛙的动作是用桌宠自己的画法一帧一帧画出来的，大字、舌头、气泡、音效、结尾预告里的奶狗和奶蛋在 Remotion 里画。背景音乐是 Mixkit 的《Kidding Around》（Mixkit Stock Music Free License）。

```
python promo/tools/render_clips.py     # 先画出奶蛙的动作素材（约 44MB，不进仓库）
cd promo && npm i && npm run dev       # 打开 Remotion Studio 预览、改字、调节奏
npx remotion render NaiwaPromo out/naiwa.mp4               # 导出横版
npx remotion render NaiwaPromoVertical out/naiwa-9x16.mp4  # 导出竖版
```

**不知火舞模式**（右键 → 🔥 不知火舞模式）：一键换上红衣忍者装、高马尾和白发带，练功时手里拿着折扇。开着这个模式时，点它会摆个架势并随机说一句配音（"配音"菜单里的四段都是不知火舞版奶蛙的声音），台词也换成忍者口吻；关掉就换回原来的装扮。

可以自由搭配，也可以"随机搭配"。所有配件都是用代码画的：上衣按奶蛙自己的轮廓剪出来，所以每个姿势都贴身；裙子从屁股那一圈蓬开。走路、侧身、背过身、大笑、变气球时都穿戴着，设置会保存。

### 小工具（右键 → 小工具，或者右键托盘图标）

- **托盘图标**：任务栏右下角的奶蛙头像。左键单击显示/隐藏奶蛙；右键有"召回奶蛙"（找不到它时用）和所有小工具。
- **全屏免打扰**：有程序全屏（游戏、视频）时奶蛙自动躲起来，退出全屏再回来。
- **番茄钟**：25 分钟专注 + 5 分钟休息，循环进行。专注时奶蛙不闲聊，到点会跳出来提醒。
- **提醒事项**：输入时间（`15:30` 或 `+20` 表示 20 分钟后）和内容，到点奶蛙会来叫你（就算在全屏也会出来）。
- **休息提醒、整点报时**：定时提醒喝水活动；每到整点报一次时。
- **电脑状态提醒**：CPU 持续很高、内存快满、笔记本电量低于 20% / 10% 时提醒你。
- **饱食度和心情**：显示在右键菜单最上面，会随时间慢慢下降。喂食、吃文件涨饱食度；摸头、陪它玩涨心情；摔它会掉心情。饿了或不开心时它会念叨。

### 文件

- `pet.py` - 桌宠本体。台词（`LINES` 等）、笑声长度（`LAUGH_SHORT_MS`）、点击笑的概率（`CLICK_LAUGH_CHANCE`）、配音用法（`VOICES`）都在文件开头
- `cut_sprites.py` - 把 `assets/src/` 里的原图处理成桌宠用的图：三视图切成 `front` / `side` / `back`，姿势图统一大小，大笑 gif 抠掉灰底拼成 `laugh_sheet.png`；半身图和截断的腿会自动接上，所有图的皮肤和肚皮颜色统一成三视图的颜色（`COLOUR_REF`）。换图后重新运行
- `recycle.py` - 把文件送进 Windows 回收站（吃文件用）
- `shell_menu.py` - 资源管理器右键菜单"让奶蛙吃掉"的安装和卸载
- `winsys.py` - 读取全屏状态、CPU、内存、电量（只用 Windows 自带接口）
- `locate.py` - 找到资源管理器 / 桌面里文件图标的位置（右键召唤用）
- `outfit.py` - 装扮：自动找头顶、眼睛、脖子的位置，画帽子、眼镜、颈饰、脸上的小东西
- `clothes.py` - 衣服和小裙子：找到腰和裆部的位置，上衣按轮廓剪裁
- `tongue.py` - 舌头卷文件的动画（画在一个点不到的透明窗口上）
- `demo.py` - 演示模式：全局快捷键和每个动作
- `rig.py` - 把正面的奶蛙拆成身体、左右手臂、左右腿，找出肩膀、大腿根、嘴巴的位置，让它们能单独动
- `assets/src/` - 原图（三视图、抱手臂、练功、大笑 gif）
- `assets/` - 处理好的图片、笑声；`assets/voice/` - 配音

### 素材说明

奶蛙形象来自网络梗图，笑声音效来自爱给网，版权归原作者所有。本项目仅供个人学习和娱乐使用，如需其他用途请先确认素材授权。

---

## English

A little Naiwa (奶蛙, "milk frog" meme character) that lives on your desktop. It walks around, blinks, naps, laughs until it holds its belly, practises kung fu, and loves head pats and snacks. Its eyes follow your mouse.

The front view is rigged from separate parts: Naiwa moves its mouth when it talks, waves when happy, flails when picked up, blinks with real eyelids and taps a foot now and then. Sprites are drawn at your screen's real pixel density (high-res copies live in `assets/hd/`), so they stay sharp at 150% scaling. See [docs/naiwa_breakdown.png](docs/naiwa_breakdown.png) for the breakdown.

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
| Click it rapidly | It puffs up into a balloon and floats away; click again while it's flying to pop it |
| Drag a file onto it | It eats the file = sends it to the Recycle Bin (restorable) |
| Right-click | Menu: feed, follow the mouse, wander, put to sleep, big laugh, poses, eat files, voice lines, sound, break reminders, size, start with Windows, quit |

**Eating files:** drag files or folders from File Explorer onto Naiwa and it eats them. They go to the Windows Recycle Bin, not permanently deleted - if it ate the wrong thing, right-click → 吃文件 (eat files) → open the Recycle Bin and restore it.
If something can't go to the Recycle Bin (e.g. on a network drive, or too large), Windows warns you that it will be permanently deleted and only deletes it if you confirm.
It won't eat a drive root or its own program folder. You can turn the feature off under right-click → 吃文件. It nibbles the file bite by bite (with paper crumbs), chews for a bit, then has a good laugh. Feeding works the same way: bite, chew, laugh.

**Summon from the file context menu:** right-click Naiwa → 吃文件 → tick "在文件右键菜单里显示'让奶蛙吃掉'" (show "let Naiwa eat it" in the file menu). Then right-click any file or folder in File Explorer to call Naiwa over: by default it stays on the ground and flicks its tongue out to reel the file back into its mouth (walking a little closer first if it's out of reach); you can switch to "crawl over and nibble" under 吃文件 → 右键召唤时怎么吃. The icon is located with Windows UI Automation, falling back to the mouse position (it starts the pet first if it isn't running). On Windows 11, click "Show more options" first, or hold Shift while right-clicking. The toggle writes to your own user registry (`HKCU\Software\Classes`) and unticking removes it; you can also run `python shell_menu.py install` / `uninstall`.

Only one Naiwa runs at a time - launching it again just exits.

On its own it wanders, turns around to admire the view, practises kung fu, crosses its arms and mutters to itself. Leave it alone long enough, or keep it up late at night, and it falls asleep. It often stands side-on holding its belly and watching you, turning towards whichever side your mouse is on.
Break reminders come with a kung fu stance and a "干巴爹" (ganbatte - you can do it!).

A click laugh is short (`LAUGH_SHORT_MS`); the right-click "哈哈大笑" (big laugh) plays the full laugh.

Voice clips live in `assets/voice/`. Where each one is used is set by `VOICES` at the top of `pet.py`, and their menu labels by `VOICE_NAMES`.

The lines are written in a cute anime-desk-pet voice and all live in the 台词 (lines) section at the top of `pet.py`.

Settings and affection are saved to `config.json` (not tracked by git).

### Dress-up (right-click → 装扮)

- **Clothes**: maid dress, sailor uniform, magical-girl dress, shrine-maiden outfit, floral sundress, ballet tutu and gothic lolita (all with little skirts)
- **Hats**: party hat, little crown, bow, beret, witch hat, chef's hat, top hat, cat ears, bunny ears, Santa hat, flower crown, halo, straw hat and a sprout
- **Glasses**: sunglasses, round, heart, star, monocle and pixel shades
- **Neckwear**: red/blue/striped scarves, bow tie, bell collar, pearls and a hero cape
- **Face**: moustache, cat whiskers, plaster, star sticker, plus blush
- **From CC0 art**: a crystal tiara and an evening gown, taken from the public-domain Glitch game art (see `assets/outfit_src/glitch/LICENSE.txt`)
- **Full sets**: 16 ready-made looks under "整套搭配"

**Demo mode** (right-click → 🎬 演示模式, or start with `pythonw pet.py --demo`): for recording promo videos. Naiwa stops wandering, napping, chattering and showing reminders, and instead acts on global hotkeys (they work while your screen recorder has focus): Ctrl+Alt+1 entrance, 2 stand and watch the cursor, 3 tongue-grab a dummy file at the cursor (nothing real is deleted), 4 next outfit, 5 balloon, 6 head pat, 7 pick up and shake, 8 wave goodbye, 9 red ninja on/off, 0 laugh, Q/W/E Pomodoro / hourly chime / low-battery bubble, R remove all outfits.

**Mai Shiranui mode** (right-click → 🔥 不知火舞模式): one click puts on a red kunoichi outfit, a high ponytail with a white ribbon, and a folding fan in the kung-fu pose. While it's on, clicking Naiwa strikes a pose and plays one of the four voice clips (they're all the Mai version of Naiwa's voice), with ninja-flavoured lines; switching it off restores the previous outfit.

Mix and match, or pick "随机搭配" (random outfit). Everything is drawn in code: tops are cut to Naiwa's own silhouette so they fit every pose, and skirts flare out from the hips. Naiwa keeps them on while walking, side-on, from behind, laughing or floating as a balloon, and your outfit is saved.

### Tools (right-click → 小工具, or right-click the tray icon)

- **Tray icon**: Naiwa's head in the notification area. Left-click to show/hide; right-click for "recall Naiwa" (if you lose it) and all the tools.
- **Full-screen quiet mode**: when something is full screen (a game or a video), Naiwa hides and comes back afterwards.
- **Pomodoro**: 25 minutes focus + 5 minutes break, on repeat. Naiwa stays quiet while you focus and pops up when time is up.
- **Reminders**: enter a time (`15:30`, or `+20` for 20 minutes from now) and a note; Naiwa comes to tell you, even over full-screen apps.
- **Break reminders and hourly chime**: regular nudges to drink water and move; a chime every hour on the hour.
- **Computer status**: warns you about sustained high CPU, nearly full memory, or laptop battery dropping below 20% / 10%.
- **Hunger and mood**: shown at the top of the right-click menu and slowly dropping over time. Feeding and eating files fill it up; head pats and play cheer it up; dropping it hurts its mood. It will grumble when hungry or sad.

### Files

- `pet.py` - the pet itself. Lines (`LINES` etc.), laugh length (`LAUGH_SHORT_MS`), click laugh chance (`CLICK_LAUGH_CHANCE`) and voice usage (`VOICES`) are all at the top of the file
- `cut_sprites.py` - turns the source images in `assets/src/` into sprites: splits the three-view sheet into `front` / `side` / `back`, resizes the pose images, and removes the grey background from the laugh gif into `laugh_sheet.png`. It also grafts legs onto half-body or cut-off images and recolours skin and belly in every sprite to match the three-view sheet (`COLOUR_REF`). Re-run it after changing images
- `recycle.py` - sends files to the Windows Recycle Bin (used for eating files)
- `shell_menu.py` - installs/removes the "让奶蛙吃掉" File Explorer context menu entry
- `winsys.py` - reads full-screen state, CPU, memory and battery via built-in Windows APIs
- `locate.py` - finds a file icon's position in File Explorer or on the desktop (for summoning)
- `outfit.py` - dress-up: finds the head top, eyes and neck on each sprite and draws hats, glasses, neckwear and face items
- `clothes.py` - clothes and skirts: finds the waist and hips, and cuts tops to the sprite's silhouette
- `tongue.py` - the tongue-grab animation (drawn on a click-through transparent window)
- `demo.py` - demo mode: global hotkeys and the cue actions
- `rig.py` - splits the front view into body, arms and legs, finds the shoulders, hips and mouth, so each part can move on its own
- `assets/src/` - source images (three-view sheet, crossed arms, kung fu, laugh gif)
- `assets/` - processed sprites and laugh sound; `assets/voice/` - voice clips

### Asset notice

The Naiwa character comes from online meme images and the laugh sound effect is from aigei.com (爱给网). All rights belong to their original creators. This project is for personal learning and fun only - please check the asset licences before using them for anything else.
