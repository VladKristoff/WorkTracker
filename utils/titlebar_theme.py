"""Тёмный или светлый системный заголовок окна (Windows 10 1809+ и Windows 11)."""
import sys


def set_title_bar_theme(window, dark: bool) -> None:
    """
    window - tk.Tk или tk.Toplevel; dark=True делает заголовок тёмным.
    На других системах и старых версиях Windows ничего не делает.
    """
    if sys.platform != "win32":
        return

    try:
        import ctypes
        from ctypes import wintypes

        # Свои экземпляры библиотек, чтобы argtypes не влияли на чужой код
        user32 = ctypes.WinDLL("user32")
        dwmapi = ctypes.WinDLL("dwmapi")

        user32.GetParent.argtypes = [wintypes.HWND]
        user32.GetParent.restype = wintypes.HWND
        user32.GetForegroundWindow.restype = wintypes.HWND
        user32.SendMessageW.argtypes = [wintypes.HWND, wintypes.UINT,
                                        wintypes.WPARAM, wintypes.LPARAM]
        dwmapi.DwmSetWindowAttribute.argtypes = [wintypes.HWND, wintypes.DWORD,
                                                 ctypes.c_void_p, wintypes.DWORD]
        dwmapi.DwmSetWindowAttribute.restype = ctypes.c_long

        window.update_idletasks()  # окно должно быть уже создано
        hwnd = user32.GetParent(window.winfo_id())  # рамка окна, а не его содержимое
        if not hwnd:
            return

        value = ctypes.c_int(1 if dark else 0)
        # 20 - DWMWA_USE_IMMERSIVE_DARK_MODE; 19 - тот же атрибут в сборках до 2004
        for attribute in (20, 19):
            if dwmapi.DwmSetWindowAttribute(hwnd, attribute, ctypes.byref(value),
                                            ctypes.sizeof(value)) == 0:
                break
        else:
            return

        # Windows 10 не перерисовывает заголовок сразу: имитируем смену активности
        wm_ncactivate = 0x0086
        active = user32.GetForegroundWindow() == hwnd
        user32.SendMessageW(hwnd, wm_ncactivate, int(not active), 0)
        user32.SendMessageW(hwnd, wm_ncactivate, int(active), 0)
    except (OSError, AttributeError):
        pass  # заголовок останется стандартным, приложение работает дальше