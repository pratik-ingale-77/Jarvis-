
import sys
import pyttsx3

message = sys.stdin.read().strip()

if message:
    engine = pyttsx3.init("sapi5")
    engine.setProperty("rate", 165)
    engine.setProperty("volume", 1.0)
    engine.say(message)
    engine.runAndWait()
    engine.stop()
