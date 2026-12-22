"""Voice-controlled Chrome UI actions for JARVIS.

Uses the user's existing Chrome profile. It does not read passwords,
cookies, saved payment data, or page contents.
"""

import ctypes
import os
import subprocess
import time
from urllib.parse import urlsplit

import pyautogui

PROFILE_DIRECTORY = os.getenv("JARVIS_CHROME_PROFILE", "Profile 1")
CHROME_PATHS = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"),
]


def _chrome_executable():
    for path in CHROME_PATHS:
        if os.path.isfile(path):
            return path
    from shutil import which
    return which("chrome")


def _focus_chrome():
    """Bring a visible Chrome window to the foreground on Windows."""
    user32 = ctypes.windll.user32
    found = {"handle": None}
    enum_windows = user32.EnumWindows
    enum_windows.argtypes = [ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p), ctypes.c_void_p]
    enum_windows.restype = ctypes.c_bool

    @ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
    def callback(hwnd, _):
        if not user32.IsWindowVisible(hwnd):
            return True
        length = user32.GetWindowTextLengthW(hwnd)
        if not length:
            return True
        title = ctypes.create_unicode_buffer(length + 1)
        user32.GetWindowTextW(hwnd, title, length + 1)
        if "chrome" in title.value.lower():
            found["handle"] = hwnd
            return False
        return True

    enum_windows(callback, None)
    hwnd = found["handle"]
    if hwnd:
        user32.ShowWindow(hwnd, 9)  # SW_RESTORE
        user32.SetForegroundWindow(hwnd)
        time.sleep(0.25)
        return True
    return False


def open_chrome():
    """Open the configured existing Chrome profile."""
    executable = _chrome_executable()
    if not executable:
        return False
    subprocess.Popen([executable, f"--profile-directory={PROFILE_DIRECTORY}"])
    time.sleep(1.0)
    _focus_chrome()
    return True


def open_chrome_url(url):
    """Open a normal web URL in the configured Chrome profile."""
    parsed = urlsplit(url)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError("Only standard HTTP and HTTPS websites are allowed.")
    executable = _chrome_executable()
    if not executable:
        return False
    subprocess.Popen([
        executable,
        f"--profile-directory={PROFILE_DIRECTORY}",
        url,
    ])
    time.sleep(1.0)
    _focus_chrome()
    return True


def _browser_ready():
    if _focus_chrome():
        return True
    return open_chrome()


def handle_chrome_command(command):
    """Handle a small, explicit allow-list of Chrome navigation commands."""
    text = command.strip().lower()
    if not text:
        return False

    actions = {
        "new tab": ("hotkey", ("ctrl", "t"), "Opening a new Chrome tab."),
        "open new tab": ("hotkey", ("ctrl", "t"), "Opening a new Chrome tab."),
        "close tab": ("hotkey", ("ctrl", "w"), "Closing the current tab."),
        "close this tab": ("hotkey", ("ctrl", "w"), "Closing the current tab."),
        "next tab": ("hotkey", ("ctrl", "tab"), "Switching to the next tab."),
        "previous tab": ("hotkey", ("ctrl", "shift", "tab"), "Switching to the previous tab."),
        "reopen closed tab": ("hotkey", ("ctrl", "shift", "t"), "Reopening the last closed tab."),
        "refresh page": ("press", ("f5",), "Refreshing the page."),
        "reload page": ("press", ("f5",), "Refreshing the page."),
        "go back": ("hotkey", ("alt", "left"), "Going back."),
        "go forward": ("hotkey", ("alt", "right"), "Going forward."),
        "scroll down": ("press", ("pagedown",), "Scrolling down."),
        "scroll up": ("press", ("pageup",), "Scrolling up."),
    }

    if text in actions:
        if not _browser_ready():
            return True
        method, keys, response = actions[text]
        if method == "hotkey":
            pyautogui.hotkey(*keys)
        else:
            pyautogui.press(*keys)
        print("Chrome action:", text)
        # Voice response is handled by the main assistant.
        return response

    if text.startswith("switch to tab "):
        number = text.removeprefix("switch to tab ").strip()
        if number.isdigit() and 1 <= int(number) <= 9:
            if _browser_ready():
                pyautogui.hotkey("ctrl", str(int(number)))
                return f"Switching to Chrome tab {number}."
            return "I could not find a Chrome window."
        return "Please say a tab number from 1 to 9."

    if text.startswith("go to "):
        address = text.removeprefix("go to ").strip()
        if " " in address or not address:
            return False
        if "://" not in address:
            address = "https://" + address
        try:
            if open_chrome_url(address):
                return f"Opening {address} in Chrome."
            return "Google Chrome was not found."
        except ValueError:
            return "I can only open regular HTTP or HTTPS website addresses."

    return False
