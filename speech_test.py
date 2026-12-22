
import pyttsx3

engine = pyttsx3.init()
engine.setProperty("rate", 165)
engine.setProperty("volume", 1.0)

print("Testing JARVIS voice...")

engine.say("Hello sir. Your artificial intelligence system is working.")
engine.runAndWait()

print("Voice test completed.")
