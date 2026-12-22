
import pyttsx3

jarvis = pyttsx3.init()

jarvis.setProperty("rate", 175)
jarvis.setProperty("volume", 1.0)

voices = jarvis.getProperty("voices")

# Select an available voice
jarvis.setProperty("voice", voices[0].id)

print("JARVIS: Voice system activated.")

jarvis.say("Hello. I am Jarvis, your personal artificial intelligence assistant.")
jarvis.say("All systems are ready. How may I help you today?")

jarvis.runAndWait()
