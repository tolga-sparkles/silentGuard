"""Small platform hooks for native window chrome."""

from __future__ import annotations

import ctypes
import os
import sys


def apply_native_title_bar_theme(widget, theme: str) -> None:
    """Match macOS' native title bar to the app theme when possible.

    Qt stylesheets do not affect the NSWindow title bar. This function is a
    best-effort macOS bridge and intentionally no-ops on other platforms.
    """
    if sys.platform != "darwin":
        return
    if os.environ.get("QT_QPA_PLATFORM") in {"offscreen", "minimal"}:
        return

    try:
        view = int(widget.winId())
        if not view:
            return

        objc = ctypes.cdll.LoadLibrary("/usr/lib/libobjc.A.dylib")
        objc.objc_getClass.restype = ctypes.c_void_p
        objc.objc_getClass.argtypes = [ctypes.c_char_p]
        objc.sel_registerName.restype = ctypes.c_void_p
        objc.sel_registerName.argtypes = [ctypes.c_char_p]

        def selector(name: str) -> int:
            return objc.sel_registerName(name.encode("utf-8"))

        def send_id(receiver: int, name: str, *args, argtypes=()) -> int:
            objc.objc_msgSend.restype = ctypes.c_void_p
            objc.objc_msgSend.argtypes = [ctypes.c_void_p, ctypes.c_void_p, *argtypes]
            return objc.objc_msgSend(receiver, selector(name), *args)

        def send_void(receiver: int, name: str, *args, argtypes=()) -> None:
            objc.objc_msgSend.restype = None
            objc.objc_msgSend.argtypes = [ctypes.c_void_p, ctypes.c_void_p, *argtypes]
            objc.objc_msgSend(receiver, selector(name), *args)

        window = send_id(view, "window")
        if not window:
            return

        ns_string = objc.objc_getClass(b"NSString")
        ns_appearance = objc.objc_getClass(b"NSAppearance")
        appearance_name = (
            "NSAppearanceNameDarkAqua" if theme == "dark" else "NSAppearanceNameAqua"
        )
        name = send_id(
            ns_string,
            "stringWithUTF8String:",
            appearance_name.encode("utf-8"),
            argtypes=[ctypes.c_char_p],
        )
        appearance = send_id(
            ns_appearance,
            "appearanceNamed:",
            name,
            argtypes=[ctypes.c_void_p],
        )
        if appearance:
            send_void(window, "setAppearance:", appearance, argtypes=[ctypes.c_void_p])
    except Exception:
        return
