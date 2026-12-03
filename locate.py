"""找到资源管理器 / 桌面里某个文件图标在屏幕上的位置。

在文件上右键 → "让奶蛙吃掉" 之后，那个文件在资源管理器里还是"有焦点"的状态。
用 Windows 自带的 UI 自动化（UI Automation）读焦点元素的位置，就知道图标在哪。

返回的是**物理像素**坐标（屏幕缩放之前），交给 pet.py 再换算成 Qt 的坐标。
"""
from pathlib import Path

UIA_ListItem = 50007
UIA_DataItem = 50029
UIA_TreeItem = 50024


def _uia():
    import comtypes.client
    comtypes.client.GetModule("UIAutomationCore.dll")
    from comtypes.gen.UIAutomationClient import CUIAutomation, IUIAutomation
    return comtypes.client.CreateObject(CUIAutomation, interface=IUIAutomation)


def _matches(name: str, path: Path) -> bool:
    name = name.strip().lower()
    return bool(name) and name in (path.name.lower(), path.stem.lower())


def _icon_point(r) -> tuple[int, int] | None:
    if r.right <= r.left or r.bottom <= r.top:
        return None
    # 图标在格子的上半部分（图标视图）或最左边（详细信息/列表视图）
    w, h = r.right - r.left, r.bottom - r.top
    if w > h * 2:
        return r.left + min(w, h) // 2 + 4, (r.top + r.bottom) // 2
    return (r.left + r.right) // 2, r.top + int(h * 0.38)


def _find_once(u, path: Path) -> tuple[int, int] | None:
    import ctypes
    from comtypes.gen.UIAutomationClient import TreeScope_Descendants, UIA_NamePropertyId
    # 1) 焦点元素就是这个文件（点完右键菜单后通常是这样）
    el = u.GetFocusedElement()
    if el is not None and el.CurrentControlType in (UIA_ListItem, UIA_DataItem, UIA_TreeItem) \
            and _matches(el.CurrentName, path):
        return _icon_point(el.CurrentBoundingRectangle)
    # 2) 在前台窗口（资源管理器或桌面）里按名字找
    fg = ctypes.windll.user32.GetForegroundWindow()
    if not fg:
        return None
    root = u.ElementFromHandle(fg)
    for name in (path.name, path.stem):
        hit = root.FindFirst(TreeScope_Descendants, u.CreatePropertyCondition(UIA_NamePropertyId, name))
        if hit is not None and hit.CurrentControlType in (UIA_ListItem, UIA_DataItem, UIA_TreeItem):
            return _icon_point(hit.CurrentBoundingRectangle)
    return None


def file_icon_center(path: Path, tries: int = 4) -> tuple[int, int] | None:
    """文件图标中心的物理像素坐标；找不到时返回 None（调用方退回用鼠标位置）。"""
    import time
    try:
        import comtypes
        comtypes.CoInitialize()
        u = _uia()
        for i in range(tries):
            pt = _find_once(u, path)
            if pt:
                return pt
            time.sleep(0.15)   # 右键菜单刚关，焦点可能还没回到文件上
    except Exception:
        pass
    return None


if __name__ == "__main__":
    import sys
    import time
    time.sleep(3)  # 给你 3 秒去资源管理器里点一下某个文件
    print(file_icon_center(Path(sys.argv[1])) if len(sys.argv) > 1 else "用法：python locate.py 文件路径")
