
import speech_recognition as sr

recognizer = sr.Recognizer()

print("JARVIS: Checking microphone...")

try:
    with sr.Microphone() as source:
        print("JARVIS: Speak something!")
        recognizer.adjust_for_ambient_noise(source, duration=1)
        audio = recognizer.listen(source, timeout=5)

    print("JARVIS: Processing your voice...")

    text = recognizer.recognize_google(audio)
    print("You said:", text)

except sr.WaitTimeoutError:
    print("No speech detected.")

except sr.UnknownValueError:
    print("Could not understand your voice.")

except Exception as e:
    print("Microphone error:", e)
