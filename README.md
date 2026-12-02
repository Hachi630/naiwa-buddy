# 奶蛙桌宠 naiwa-buddy

一只住在桌面上的奶蛙。会散步、眨眼、睡觉、笑，还能摸头和投喂。

## 运行

需要 Python 3.10+（Windows）。

```powershell
pip install -r requirements.txt
```

然后双击 `启动奶蛙.bat`，或者：

```powershell
pythonw pet.py
```

## 怎么玩

| 操作 | 效果 |
| --- | --- |
| 左键点它 | 跳一下，说话或者笑（睡着时会被吵醒） |
| 左键拖它 | 拎起来，松手会掉下去，可以扔 |
| 鼠标在头上来回蹭 | 摸头，好感度 +1 |
| 右键 | 菜单：喂食、哈哈大笑、跟随鼠标、散步、哄睡、声音、休息提醒、大小、开机自启、退出 |

它还会自己散步、转身看风景、自言自语；太久没人理或者到了深夜会睡着。

设置和好感度保存在 `config.json`（不进 git）。

## 文件

- `pet.py` - 桌宠本体。台词（`LINES` 等）、笑声长度（`LAUGH_SHORT_MS`）、点击笑的概率（`CLICK_LAUGH_CHANCE`）都在文件开头
- `cut_sprites.py` - 把三视图 `assets/source.jpg` 切成透明背景的 `front` / `side` / `back` PNG。换图时改里面的 `CROPS` 坐标再运行
- `assets/` - 图片和笑声

## 素材说明

奶蛙形象来自网络梗图，笑声音效来自爱给网，版权归原作者所有。本项目仅供个人使用，公开发布前请确认素材授权。
