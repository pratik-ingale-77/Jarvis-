
import os
import sys
import json
import subprocess
import shutil
import threading
from urllib.parse import quote_plus

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Load local settings before importing the memory module.
try:
    from dotenv import load_dotenv
    load_dotenv(os.path.join(BASE_DIR, ".env"))
except ImportError:
    pass

import sounddevice as sd
import speech_recognition as sr
from vosk import Model, KaldiRecognizer
from openai import OpenAI

from jarvis_memory import save_turn, load_recent_turns, clear_memory
from jarvis_agents import select_agent, agent_prompt, agent_name
from jarvis_skills import describe_skills

from pc_control import control_pc

from whatsapp_control import (
    open_whatsapp,
    parse_message_request,
    prepare_message,
    confirm_pending_message,
    cancel_pending_message,
    has_pending_message,
    close_whatsapp,
)


# ==========================================
# JARVIS CONFIGURATION
# ==========================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Optional .env support. JARVIS works without python-dotenv if variables
# are configured directly in the shell.
try:
    from dotenv import load_dotenv
    load_dotenv(os.path.join(BASE_DIR, ".env"))
except ImportError:
    pass

MODEL_PATH = os.path.join(
    BASE_DIR,
    "vosk-model-small-en-us-0.15"
)

LOG_PATH = os.path.join(BASE_DIR, "jarvis.log")

LM_STUDIO_URL = os.getenv("JARVIS_LM_STUDIO_URL", "http://127.0.0.1:1234/v1")
AI_MODEL = os.getenv("JARVIS_MODEL", "qwen/qwen3-vl-4b")

SAMPLE_RATE = 16000

# Built-in AMD microphone (MME device 1; verified at 16 kHz)
MIC_DEVICE = int(os.getenv("JARVIS_MIC_DEVICE", "1"))

reactor_process = None
speech_process = None

speech_lock = threading.Lock()
speech_done = threading.Event()
listener_ready = threading.Event()

conversation = [
    {
        "role": "system",
        "content": (
            "You are JARVIS, a smart personal AI assistant. "
            "Answer naturally, intelligently and concisely. "
            "Understand the user's intent. "
            "If you do not know something, say so honestly. "
            "You cannot claim to have performed computer actions "
            "unless the program actually performed them."
        )
    }
]


# ==========================================
# LOGGING
# ==========================================

log_file = open(
    LOG_PATH,
    "a",
    encoding="utf-8",
    buffering=1
)

sys.stdout = log_file
sys.stderr = log_file


# ==========================================
# LM STUDIO
# ==========================================

client = OpenAI(
    base_url=LM_STUDIO_URL,
    api_key="lm-studio"
)


# ==========================================
# LOAD VOSK
# ==========================================

print("Loading JARVIS speech recognition...")

if not os.path.isdir(MODEL_PATH):
    raise FileNotFoundError(
        "Vosk model folder not found: " + MODEL_PATH
    )

vosk_model = Model(MODEL_PATH)

print("Speech recognition loaded.")


# ==========================================
# STOP SPEAKING
# ==========================================

def stop_speaking():

    global speech_process

    with speech_lock:

        process = speech_process

        if process and process.poll() is None:

            try:
                process.terminate()
                process.wait(timeout=1)

            except subprocess.TimeoutExpired:

                process.kill()

            except Exception as error:

                print("Stop speech error:", error)

                try:
                    process.kill()
                except Exception:
                    pass

    print("Speech interrupted.")


# ==========================================
# DEDICATED OFFLINE STOP LISTENER
# ==========================================

def stop_word_listener():

    stop_words = {
        "stop",
        "quiet",
        "silence",
        "cancel"
    }

    # Restricted grammar makes short stop commands
    # easier for Vosk to recognize.

    grammar = json.dumps([
        "stop",
        "quiet",
        "silence",
        "cancel",
        "[unk]"
    ])

    recognizer = KaldiRecognizer(
        vosk_model,
        SAMPLE_RATE,
        grammar
    )

    recognizer.SetWords(False)

    try:

        with sd.RawInputStream(
            device=MIC_DEVICE,
            samplerate=SAMPLE_RATE,
            blocksize=800,
            dtype="int16",
            channels=1
        ) as stream:

            print("Dedicated offline stop listener ready.")

            # Tell speak() that the microphone is ready.
            listener_ready.set()

            while not speech_done.is_set():

                audio_data, overflowed = stream.read(800)

                audio_bytes = bytes(audio_data)

                if recognizer.AcceptWaveform(audio_bytes):

                    result = json.loads(
                        recognizer.Result()
                    )

                    heard = result.get(
                        "text",
                        ""
                    ).lower().strip()

                else:

                    result = json.loads(
                        recognizer.PartialResult()
                    )

                    heard = result.get(
                        "partial",
                        ""
                    ).lower().strip()

                if not heard:
                    continue

                print("Stop listener heard:", heard)

                words = set(heard.split())

                if words.intersection(stop_words):

                    print("STOP COMMAND DETECTED:", heard)

                    stop_speaking()

                    break

    except Exception as error:

        print("Stop listener error:", error)

        listener_ready.set()


# ==========================================
# INTERRUPTIBLE TEXT TO SPEECH
# ==========================================

def speak(text):

    global speech_process

    if not text:
        return

    print("JARVIS:", text)

    speech_code = """
import pyttsx3
import sys

text = sys.argv[1]

engine = pyttsx3.init("sapi5")

engine.setProperty("rate", 165)
engine.setProperty("volume", 1.0)

engine.say(text)
engine.runAndWait()
engine.stop()
"""

    speech_done.clear()
    listener_ready.clear()

    listener_thread = threading.Thread(
        target=stop_word_listener,
        daemon=True
    )

    process = None

    try:

        # Start microphone listener first.
        listener_thread.start()

        # Wait until microphone is initialized.
        listener_ready.wait(timeout=3)

        # Now start JARVIS speech.
        with speech_lock:

            process = subprocess.Popen(
                [
                    sys.executable,
                    "-c",
                    speech_code,
                    str(text)
                ],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL
            )

            speech_process = process

        # Wait until speech finishes or is interrupted.
        process.wait()

    except Exception as error:

        print("Voice error:", error)

    finally:

        speech_done.set()

        if listener_thread.is_alive():

            listener_thread.join(timeout=2)

        with speech_lock:

            if speech_process is process:
                speech_process = None

        print("Speech finished.")


# ==========================================
# LOCAL AI BRAIN - QWEN
# ==========================================
# LOCAL AI BRAIN - QWEN + MEMORY + AGENTS
# ==========================================

memory_loaded = False


def ask_qwen(question):

    global memory_loaded

    if not memory_loaded:
        conversation.extend(load_recent_turns(limit=6))
        memory_loaded = True

    conversation.append({"role": "user", "content": question})
    selected_agent = select_agent(question)

    messages = [
        conversation[0],
        {
            "role": "system",
            "content": "Active specialist: " + agent_name(selected_agent) + ". " + agent_prompt(selected_agent)
        }
    ] + conversation[1:]

    try:
        response = client.chat.completions.create(
            model=AI_MODEL,
            messages=messages,
            temperature=0.7,
            max_tokens=700
        )
        answer = response.choices[0].message.content or "I could not generate a response."

        conversation.append({"role": "assistant", "content": answer})
        save_turn(question, answer)

        if len(conversation) > 13:
            conversation[:] = [conversation[0]] + conversation[-12:]

        print("AGENT:", agent_name(selected_agent))
        print("AI:", answer)
        return answer

    except Exception as error:
        print("LM Studio error:", error)
        return (
            "I cannot connect to my local AI brain. "
            "Please check whether LM Studio is running "
            "and the Qwen model is loaded."
        )


# ==========================================
# GOOGLE CHROME
# ==========================================

def get_chrome_path():

    chrome_paths = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",

        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",

        os.path.expandvars(
            r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"
        )
    ]

    for path in chrome_paths:

        if os.path.exists(path):
            return path

    return shutil.which("chrome")


def open_in_chrome(url):

    chrome = get_chrome_path()

    if chrome:

        subprocess.Popen([chrome, url])

        return True

    speak("Google Chrome was not found.")

    return False


# ==========================================
# OPEN APPLICATIONS
# ==========================================

def open_application(app):

    app = app.lower().strip()

    aliases = {
        "you tube": "youtube",
        "google chrome": "chrome",
        "visual studio code": "vscode",
        "vs code": "vscode",
        "chat gpt": "chatgpt",
        "files": "file explorer",
        "explorer": "file explorer"
    }

    app = aliases.get(app, app)

    if app == "youtube":

        if open_in_chrome("https://www.youtube.com"):

            speak("Opening YouTube in Google Chrome.")

        return True

    if app == "chrome":

        chrome = get_chrome_path()

        if chrome:

            subprocess.Popen([chrome])

            speak("Opening Google Chrome.")

        else:

            speak("Google Chrome was not found.")

        return True

    applications = {
        "notepad": "notepad.exe",
        "calculator": "calc.exe",
        "paint": "mspaint.exe",
        "file explorer": "explorer.exe"
    }

    if app in applications:

        try:

            subprocess.Popen(applications[app])

            speak("Opening " + app)

        except Exception as error:

            print("Application error:", error)

            speak("I could not open " + app)

        return True

    if app == "vscode":

        code_path = shutil.which("code")

        possible_paths = [
            os.path.expandvars(
                r"%LOCALAPPDATA%\Programs\Microsoft VS Code\Code.exe"
            ),

            r"C:\Program Files\Microsoft VS Code\Code.exe"
        ]

        if code_path:

            subprocess.Popen([code_path])

            speak("Opening Visual Studio Code.")

            return True

        for path in possible_paths:

            if os.path.exists(path):

                subprocess.Popen([path])

                speak("Opening Visual Studio Code.")

                return True

        speak("Visual Studio Code was not found.")

        return True

    websites = {
        "google": "https://www.google.com",
        "chatgpt": "https://chatgpt.com"
    }

    if app in websites:

        if open_in_chrome(websites[app]):

            speak("Opening " + app)

        return True

    return False


# ==========================================
# GOOGLE AND YOUTUBE SEARCH
# ==========================================

def search_website(command):

    command = command.lower().strip()

    youtube_prefixes = [
        "open youtube and search for ",
        "open youtube and search ",
        "search on youtube for ",
        "search youtube for ",
        "search youtube ",
        "youtube search for ",
        "find on youtube ",
        "find on youtube for "
    ]

    for prefix in youtube_prefixes:

        if command.startswith(prefix):

            query = command[len(prefix):].strip()

            if query:

                url = (
                    "https://www.youtube.com/results?search_query="
                    + quote_plus(query)
                )

                if open_in_chrome(url):

                    speak("Searching YouTube for " + query)

            else:

                speak("What should I search for?")

            return True

    chrome_prefixes = [
        "open chrome and search for ",
        "open chrome and search ",
        "open browser and search for ",
        "open browser and search "
    ]

    for prefix in chrome_prefixes:

        if command.startswith(prefix):

            query = command[len(prefix):].strip()

            if query:

                url = (
                    "https://www.google.com/search?q="
                    + quote_plus(query)
                )

                if open_in_chrome(url):

                    speak("Searching for " + query)

            else:

                speak("What should I search for?")

            return True

    google_prefixes = [
        "search google for ",
        "search on google for ",
        "google search for ",
        "search google ",
        "find on google "
    ]

    for prefix in google_prefixes:

        if command.startswith(prefix):

            query = command[len(prefix):].strip()

            if query:

                url = (
                    "https://www.google.com/search?q="
                    + quote_plus(query)
                )

                if open_in_chrome(url):

                    speak("Searching Google for " + query)

            else:

                speak("What should I search for?")

            return True

    return False


# ==========================================
# HANDLE LAPTOP COMMANDS
# ==========================================

def handle_laptop_command(text):

    command = text.lower().strip()

    prefixes = [
        "jarvis ",
        "please ",
        "can you ",
        "could you "
    ]

    for prefix in prefixes:

        if command.startswith(prefix):

            command = command[len(prefix):].strip()

    command = command.replace(
        "please ",
        "",
        1
    ).strip()

    # BUILT-IN SKILL DIRECTORY AND LOCAL MEMORY CONTROLS

    if command in {"what can you do", "list skills", "show skills", "show your systems"}:
        speak(describe_skills())
        return True

    if command in {"clear jarvis memory", "clear my jarvis memory", "forget our conversation"}:
        if clear_memory():
            conversation[:] = [conversation[0]]
            speak("Local conversation memory cleared.")
        else:
            speak("I could not clear the local memory database.")
        return True

    # WHATSAPP WEB COMMANDS

    if command in {"open whatsapp", "open whatsapp web", "launch whatsapp", "whatsapp"}:

        speak(open_whatsapp())

        return True

    message_request = parse_message_request(command)

    if message_request:

        contact, message = message_request

        speak(prepare_message(contact, message))

        return True

    if search_website(command):

        return True

    try:

        result = control_pc(command)

        if result:

            speak(result)

            return True

    except Exception as error:

        print("PC control error:", error)

        speak("I encountered an error performing that action.")

        return True

    if command.startswith("open up "):

        app = command.replace(
            "open up ",
            "",
            1
        ).strip()

    elif command.startswith("open "):

        app = command.replace(
            "open ",
            "",
            1
        ).strip()

    else:

        return False

    if open_application(app):

        return True

    speak("I don't know how to open " + app)

    return True


# ==========================================
# ARC REACTOR UI
# ==========================================

def open_reactor():

    global reactor_process

    ui_path = os.path.join(
        BASE_DIR,
        "jarvis_ui.py"
    )

    if not os.path.exists(ui_path):

        print("JARVIS UI file not found.")

        return

    try:

        reactor_process = subprocess.Popen([
            sys.executable,
            ui_path
        ])

    except Exception as error:

        print("UI error:", error)


def close_reactor():

    global reactor_process

    if reactor_process:

        try:

            reactor_process.terminate()

            reactor_process.wait(timeout=3)

        except Exception:

            try:

                reactor_process.kill()

            except Exception:

                pass

        reactor_process = None


# ==========================================
# OFFLINE WAKE WORD DETECTION
# ==========================================

def wait_for_wake_word():

    print("Sleeping. Waiting for Jarvis...")

    recognizer = KaldiRecognizer(
        vosk_model,
        SAMPLE_RATE
    )

    try:

        with sd.RawInputStream(
            device=MIC_DEVICE,
            samplerate=SAMPLE_RATE,
            blocksize=4000,
            dtype="int16",
            channels=1
        ) as stream:

            while True:

                data, overflowed = stream.read(4000)

                if recognizer.AcceptWaveform(bytes(data)):

                    result = json.loads(
                        recognizer.Result()
                    )

                    heard = result.get(
                        "text",
                        ""
                    ).lower()

                    if heard:

                        print("Heard:", heard)

                    if "jarvis" in heard.split():

                        print("Wake word detected!")

                        return

    except Exception as error:

        print("Wake word microphone error:", error)

        speak("Microphone error. Please check your microphone.")

        raise


# ==========================================
# GOOGLE SPEECH RECOGNITION
# ==========================================

def listen_to_google():

    recognizer = sr.Recognizer()

    try:

        with sr.Microphone() as source:

            print("Listening for your command...")

            recognizer.adjust_for_ambient_noise(
                source,
                duration=0.4
            )

            audio = recognizer.listen(
                source,
                timeout=7,
                phrase_time_limit=9
            )

        text = recognizer.recognize_google(
            audio,
            language="en-IN"
        )

        text = text.lower().strip()

        print("YOU:", text)

        return text

    except sr.WaitTimeoutError:

        print("No speech detected.")

        return ""

    except sr.UnknownValueError:

        speak("Sorry, I did not understand that.")

        return ""

    except sr.RequestError as error:

        print("Google recognition error:", error)

        speak("Speech recognition internet connection problem.")

        return ""

    except Exception as error:

        print("Microphone error:", error)

        return ""


# ==========================================
# MAIN JARVIS SYSTEM
# ==========================================

def main():

    print("==============================")

    print("       JARVIS IS ONLINE")

    print("==============================")

    speak("JARVIS system online.")

    while True:

        # WAIT FOR WAKE WORD

        wait_for_wake_word()

        # ACTIVATE ARC REACTOR

        open_reactor()

        speak("Yes sir. I'm listening.")

        activated = True

        while activated:

            text = listen_to_google()

            if not text:

                continue

            # SLEEP COMMANDS

            if any(command in text for command in [
                "go to sleep",
                "stop listening",
                "goodbye jarvis"
            ]):

                speak(
                    "Going to sleep. "
                    "Say Jarvis when you need me."
                )

                close_reactor()

                activated = False

                break

            # DEACTIVATION COMMANDS

            if any(command in text for command in [
                "exit jarvis",
                "shutdown jarvis"
            ]):

                speak(
                    "JARVIS deactivated. "
                    "Say Jarvis whenever you need me."
                )

                close_reactor()

                activated = False

                break

            # WHATSAPP MESSAGE CONFIRMATION

            if has_pending_message():

                confirmation = text.strip().lower()

                if confirmation in {"confirm", "yes", "send", "yes send", "send it", "go ahead"}:

                    speak(confirm_pending_message())

                elif confirmation in {"cancel", "no", "do not send", "don't send", "never mind"}:

                    speak(cancel_pending_message())

                else:

                    speak("A WhatsApp message is waiting. Say confirm to send it, or cancel.")

                continue

            # PC COMMANDS

            if handle_laptop_command(text):

                continue

            # AI RESPONSE

            answer = ask_qwen(text)

            speak(answer)

        close_reactor()


# ==========================================
# START JARVIS
# ==========================================

try:

    main()

except KeyboardInterrupt:

    print("JARVIS manually stopped.")

    speak("Goodbye sir.")

finally:

    close_reactor()

    close_whatsapp()

    try:

        log_file.close()

    except Exception:

        pass
