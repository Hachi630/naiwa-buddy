"""在资源管理器的右键菜单里加"让奶蛙吃掉"。

写在当前用户的注册表里（HKCU\\Software\\Classes），不需要管理员权限，
只影响你自己的账户。由奶蛙右键菜单里的开关来装/卸，不会自动安装。

Windows 11 上第三方菜单项在"显示更多选项"里（或者按住 Shift 再右键）。
"""
import sys
import winreg
from pathlib import Path

HERE = Path(__file__).resolve().parent
VERB = "NaiwaEat"
LABEL = "让奶蛙吃掉"
# * = 所有文件；Directory = 文件夹
TARGETS = [r"Software\Classes\*\shell", r"Software\Classes\Directory\shell"]


def _command() -> str:
    pyw = Path(sys.executable).with_name("pythonw.exe")
    return f'"{pyw}" "{HERE / "pet.py"}" --eat "%1"'


def is_installed() -> bool:
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, rf"{TARGETS[0]}\{VERB}\command") as k:
            return winreg.QueryValueEx(k, "")[0] == _command()
    except OSError:
        return False


def install() -> None:
    icon = HERE / "assets" / "naiwa.ico"
    for base in TARGETS:
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, rf"{base}\{VERB}") as k:
            winreg.SetValueEx(k, "MUIVerb", 0, winreg.REG_SZ, LABEL)
            if icon.exists():
                winreg.SetValueEx(k, "Icon", 0, winreg.REG_SZ, str(icon))
            # 多选时也显示（默认超过 15 个就不显示了）
            winreg.SetValueEx(k, "MultiSelectModel", 0, winreg.REG_SZ, "Player")
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, rf"{base}\{VERB}\command") as k:
            winreg.SetValueEx(k, "", 0, winreg.REG_SZ, _command())


def uninstall() -> None:
    for base in TARGETS:
        for sub in (rf"{base}\{VERB}\command", rf"{base}\{VERB}"):
            try:
                winreg.DeleteKey(winreg.HKEY_CURRENT_USER, sub)
            except FileNotFoundError:
                pass


if __name__ == "__main__":
    # 也可以在命令行里装/卸：python shell_menu.py install | uninstall
    {"install": install, "uninstall": uninstall}.get(sys.argv[1] if len(sys.argv) > 1 else "", lambda: print(
        "用法：python shell_menu.py install | uninstall"))()
    print("已安装" if is_installed() else "未安装")
