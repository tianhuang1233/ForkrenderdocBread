"""Read current-user Windows Agent installation hints without starting a shell."""

from __future__ import annotations

import ctypes
from pathlib import Path


def installed_path() -> str:
    """Explorer and long-running GUI processes can predate a PATH update."""
    import winreg

    paths = []
    for hive, key in (
        (winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment"),
        (winreg.HKEY_CURRENT_USER, "Environment"),
    ):
        try:
            with winreg.OpenKey(hive, key) as environment:
                value, kind = winreg.QueryValueEx(environment, "Path")
            if kind in (winreg.REG_SZ, winreg.REG_EXPAND_SZ):
                paths.append(winreg.ExpandEnvironmentStrings(value))
        except OSError:
            continue
    return ";".join(paths)


def codex_package_roots() -> list[Path]:
    """Ask Windows for the current user's Codex package, including non-system drives."""

    try:
        kernel = ctypes.WinDLL("kernel32")
        packages = kernel.GetPackagesByPackageFamily
        package_path = kernel.GetPackagePathByFullName
    except (AttributeError, OSError):
        return []

    family = "OpenAI.Codex_2p2nqsd0c76g0"
    count, length = ctypes.c_uint32(), ctypes.c_uint32()
    result = packages(family, ctypes.byref(count), None, ctypes.byref(length), None)
    if result != 122 or not (0 < count.value <= 32 and 0 < length.value <= 32768):
        return []  # Only ERROR_INSUFFICIENT_BUFFER means there are names to read.
    names = (ctypes.c_wchar_p * count.value)()
    buffer = ctypes.create_unicode_buffer(length.value)
    if packages(family, ctypes.byref(count), names, ctypes.byref(length), buffer):
        return []

    roots = []
    for name in names[:count.value]:
        path = ctypes.create_unicode_buffer(32768)
        size = ctypes.c_uint32(len(path))
        if name and package_path(name, ctypes.byref(size), path) == 0 and path.value:
            roots.append(Path(path.value))
    return roots
