"""把文件送进 Windows 回收站（不是永久删除）。

用 Windows 自带的 SHFileOperationW，不需要额外安装库：
- FOF_ALLOWUNDO：进回收站，可以还原
- FOF_NOCONFIRMATION：不弹"确定要放入回收站吗"
- FOF_WANTNUKEWARNING：如果某个文件进不了回收站（网络盘、太大等）、
  会被永久删除，Windows 会弹窗警告让你确认，而不是悄悄删掉
- FOF_SILENT：不显示进度条
"""
import ctypes
import sys
from ctypes import wintypes
from pathlib import Path

FO_DELETE = 0x0003
FOF_SILENT = 0x0004
FOF_NOCONFIRMATION = 0x0010
FOF_ALLOWUNDO = 0x0040
FOF_WANTNUKEWARNING = 0x4000


class _SHFILEOPSTRUCTW(ctypes.Structure):
    _fields_ = [
        ("hwnd", wintypes.HWND),
        ("wFunc", wintypes.UINT),
        ("pFrom", wintypes.LPCWSTR),
        ("pTo", wintypes.LPCWSTR),
        ("fFlags", ctypes.c_ushort),
        ("fAnyOperationsAborted", wintypes.BOOL),
        ("hNameMappings", ctypes.c_void_p),
        ("lpszProgressTitle", wintypes.LPCWSTR),
    ]


def is_protected(path: Path, protect: list[Path]) -> bool:
    """不能吃的：磁盘根目录（比如 C:\\）、受保护文件夹本身和里面的东西、以及包含受保护文件夹的上级。"""
    p = path.resolve()
    if p.parent == p:  # 磁盘根目录
        return True
    for q in protect:
        q = q.resolve()
        if p == q or q in p.parents or p in q.parents:
            return True
    return False


def to_recycle_bin(paths: list[Path], hwnd: int = 0) -> tuple[list[Path], list[Path]]:
    """把 paths 送进回收站。返回 (成功的, 失败或取消的)。"""
    if sys.platform != "win32":
        raise OSError("只支持 Windows")
    paths = [Path(p).resolve() for p in paths if Path(p).exists()]
    if not paths:
        return [], []
    # pFrom 是一串以 \0 分隔、以 \0\0 结尾的路径
    joined = "\0".join(str(p) for p in paths) + "\0\0"
    buf = ctypes.create_unicode_buffer(joined, len(joined))
    op = _SHFILEOPSTRUCTW(
        hwnd=hwnd,
        wFunc=FO_DELETE,
        pFrom=ctypes.cast(buf, wintypes.LPCWSTR),
        pTo=None,
        fFlags=FOF_ALLOWUNDO | FOF_NOCONFIRMATION | FOF_WANTNUKEWARNING | FOF_SILENT,
    )
    ctypes.windll.shell32.SHFileOperationW(ctypes.byref(op))
    # 以文件还在不在为准（返回码在部分取消时不可靠）
    done = [p for p in paths if not p.exists()]
    failed = [p for p in paths if p.exists()]
    return done, failed
