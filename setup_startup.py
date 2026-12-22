import os
import sys

folder = os.path.dirname(os.path.abspath(__file__))
jarvis_file = os.path.join(folder, "jarvis_voice.py")

pythonw = os.path.join(
    os.path.dirname(sys.executable),
    "pythonw.exe"
)

if not os.path.isfile(pythonw):
    print("ERROR: pythonw.exe not found.")
    input("Press Enter to close.")
    sys.exit()

if not os.path.isfile(jarvis_file):
    print("ERROR: jarvis_voice.py not found.")
    input("Press Enter to close.")
    sys.exit()

startup_folder = os.path.join(
    os.environ["APPDATA"],
    r"Microsoft\Windows\Start Menu\Programs\Startup"
)

os.makedirs(startup_folder, exist_ok=True)

vbs_file = os.path.join(startup_folder, "JARVIS.vbs")

vbs_content = f'''
Set WshShell = CreateObject("WScript.Shell")
WshShell.CurrentDirectory = "{folder}"
WshShell.Run """{pythonw}"" ""{jarvis_file}""", 0, False
'''

with open(vbs_file, "w", encoding="utf-8") as file:
    file.write(vbs_content)

print("JARVIS automatic startup enabled!")
print("JARVIS will start when you sign in to Windows.")
input("Press Enter to close.")