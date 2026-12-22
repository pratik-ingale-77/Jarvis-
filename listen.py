
import json
import sounddevice as sd
import pyttsx3
import subprocess
import sys
import threading
from vosk import Model, KaldiRecognizer

MODEL_PATH = "vosk-model-small-en-us-0.15"

print("Loading JARVIS systems...")

model = Model(MODEL_PATH)
recognizer = KaldiRecognizer(model, 16000)

jarvis = pyttsx3.init()
jarvis.setProperty("rate", 175)
jarvis.setProperty("volume", 1.0)

activated = threading.Event()

def callback(indata, frames, time, status):
    if status:
        print(status)

    if recognizer.AcceptWaveform(bytes(indata)):
        result = json.loads(recognizer.Result())
        text = result.get("text", "").lower()

        if text:
            print("You said:", text)

            if "hey jarvis" in text and not activated.is_set():
                activated.set()

print("JARVIS is ONLINE.")
print("Say: Hey Jarvis")

with sd.RawInputStream(
    samplerate=16000,
    blocksize=8000,
    dtype="int16",
    channels=1,
    callback=callback
):
    while True:
        if activated.is_set():
            print("Activating Arc Reactor...")

            subprocess.Popen([
                sys.executable,
                "jarvis_ui.py"
            ])

            jarvis.say("Yes sir. I am listening.")
            jarvis.runAndWait()

            print("JARVIS ACTIVATED.")
            break

        sd.sleep(100)
