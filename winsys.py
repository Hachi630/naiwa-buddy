"""Windows 系统小工具（只用 ctypes，不需要额外安装库）：

- foreground_is_fullscreen()：当前前台窗口是不是全屏（游戏、视频）
- cpu_percent()：CPU 占用（和上一次调用之间的平均值）
- memory_percent()：内存占用
- battery()：(电量百分比, 是否在充电)；台式机没有电池返回 None
"""
import ctypes
from ctypes import wintypes

user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32

MONITOR_DEFAULTTONEAREST = 2


class _MONITORINFO(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT),
                ("rcWork", wintypes.RECT), ("dwFlags", wintypes.DWORD)]


# 桌面、任务栏这些"全屏"窗口不算
_SHELL_CLASSES = {"Progman", "WorkerW", "Shell_TrayWnd", "Shell_SecondaryTrayWnd"}


def foreground_is_fullscreen(ignore_hwnds: tuple[int, ...] = ()) -> bool:
    hwnd = user32.GetForegroundWindow()
    if not hwnd or hwnd in ignore_hwnds:
        return False
    cls = ctypes.create_unicode_buffer(256)
    user32.GetClassNameW(hwnd, cls, 256)
    if cls.value in _SHELL_CLASSES:
        return False
    rect = wintypes.RECT()
    if not user32.GetWindowRect(hwnd, ctypes.byref(rect)):
        return False
    mon = user32.MonitorFromWindow(hwnd, MONITOR_DEFAULTTONEAREST)
    info = _MONITORINFO(cbSize=ctypes.sizeof(_MONITORINFO))
    if not user32.GetMonitorInfoW(mon, ctypes.byref(info)):
        return False
    m = info.rcMonitor
    return rect.left <= m.left and rect.top <= m.top and rect.right >= m.right and rect.bottom >= m.bottom


class _FILETIME(ctypes.Structure):
    _fields_ = [("lo", wintypes.DWORD), ("hi", wintypes.DWORD)]


def _ft(f: _FILETIME) -> int:
    return (f.hi << 32) | f.lo


_last_cpu: tuple[int, int] | None = None


def cpu_percent() -> float | None:
    """两次调用之间的 CPU 平均占用；第一次调用返回 None。"""
    global _last_cpu
    idle, kern, user = _FILETIME(), _FILETIME(), _FILETIME()
    if not kernel32.GetSystemTimes(ctypes.byref(idle), ctypes.byref(kern), ctypes.byref(user)):
        return None
    i, total = _ft(idle), _ft(kern) + _ft(user)   # kernel 时间里包含 idle
    prev, _last_cpu = _last_cpu, (i, total)
    if prev is None or total == prev[1]:
        return None
    return max(0.0, min(100.0, 100.0 * (1 - (i - prev[0]) / (total - prev[1]))))


class _MEMORYSTATUSEX(ctypes.Structure):
    _fields_ = [("dwLength", wintypes.DWORD), ("dwMemoryLoad", wintypes.DWORD),
                ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]


def memory_percent() -> float | None:
    m = _MEMORYSTATUSEX(dwLength=ctypes.sizeof(_MEMORYSTATUSEX))
    return float(m.dwMemoryLoad) if kernel32.GlobalMemoryStatusEx(ctypes.byref(m)) else None


class _SYSTEM_POWER_STATUS(ctypes.Structure):
    _fields_ = [("ACLineStatus", ctypes.c_ubyte), ("BatteryFlag", ctypes.c_ubyte),
                ("BatteryLifePercent", ctypes.c_ubyte), ("SystemStatusFlag", ctypes.c_ubyte),
                ("BatteryLifeTime", wintypes.DWORD), ("BatteryFullLifeTime", wintypes.DWORD)]


def battery() -> tuple[int, bool] | None:
    """(电量 %, 是否插着电源)。没有电池（台式机）或读不到时返回 None。"""
    s = _SYSTEM_POWER_STATUS()
    if not kernel32.GetSystemPowerStatus(ctypes.byref(s)):
        return None
    if s.BatteryFlag == 128 or s.BatteryLifePercent == 255:   # 128 = 没有电池
        return None
    return int(s.BatteryLifePercent), s.ACLineStatus == 1
