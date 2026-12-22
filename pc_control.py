
import os
import subprocess
import webbrowser
import pyautogui

def control_pc(command):
    command = command.lower().strip()

    # Open applications
    apps = {
        "calculator": "calc.exe",
        "notepad": "notepad.exe",
        "paint": "mspaint.exe",
        "file explorer": "explorer.exe",
        "explorer": "explorer.exe",
        "command prompt": "cmd.exe",
        "cmd": "cmd.exe",
        "task manager": "taskmgr.exe",
    }

    for app in apps:
        if f"open {app}" in command:
            subprocess.Popen(apps[app])
            return f"Opening {app}"

    # Websites
    if "open youtube" in command:
        webbrowser.open("https://www.youtube.com")
        return "Opening YouTube"

    if "open google" in command:
        webbrowser.open("https://www.google.com")
        return "Opening Google"

    if "open gmail" in command:
        webbrowser.open("https://mail.google.com")
        return "Opening Gmail"

    # Volume
    if "volume up" in command or "increase volume" in command:
        pyautogui.press("volumeup", presses=5)
        return "Increasing volume"

    if "volume down" in command or "decrease volume" in command:
        pyautogui.press("volumedown", presses=5)
        return "Decreasing volume"

    if "mute" in command:
        pyautogui.press("volumemute")
        return "Toggling mute"

    # Keyboard shortcuts
    if "take screenshot" in command or "screenshot" in command:
        pyautogui.screenshot().save("jarvis_screenshot.png")
        return "Screenshot saved in the JARVIS folder"

    # Lock PC
    if "lock computer" in command or "lock pc" in command:
        os.system("rundll32.exe user32.dll,LockWorkStation")
        return "Locking your computer"

    # Minimize all windows
    if "minimize all windows" in command:
        pyautogui.hotkey("win", "d")
        return "Minimizing all windows"

    # Show desktop
    if "show desktop" in command:
        pyautogui.hotkey("win", "d")
        return "Showing desktop"

    return None
