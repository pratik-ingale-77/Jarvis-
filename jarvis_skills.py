"""JARVIS skill catalogue.

This is a descriptive allow-list, not an arbitrary code execution system.
Sensitive actions must keep their own confirmation flow.
"""

SKILLS = [
    {"name": "Desktop Control", "commands": "Open supported apps, adjust volume, take screenshots, lock the PC", "safety": "Allow-listed actions only"},
    {"name": "Chrome Control", "commands": "Open your configured Chrome profile, navigate to websites, search, manage tabs, refresh, and move through page history by voice", "safety": "Uses visible browser controls; does not read passwords, cookies, or saved payment data"},
    {"name": "WhatsApp", "commands": "Open WhatsApp Web and prepare messages using natural voice phrases", "safety": "JARVIS reads back the contact and message; explicit confirmation is required before sending"},
    {"name": "Voice Interface", "commands": "Offline wake word and interruptible spoken replies", "safety": "Microphone access while JARVIS is running"},
    {"name": "Local AI", "commands": "Chat through the model loaded in LM Studio", "safety": "Prompts are sent to the configured local model endpoint"},
    {"name": "Persistent Memory", "commands": "Recall recent conversation context across restarts", "safety": "Stored locally; disable with JARVIS_MEMORY=off"},
]


def describe_skills():
    return "Here are my current systems:\n" + "\n".join(
        f"{index}. {skill['name']}: {skill['commands']}. {skill['safety']}."
        for index, skill in enumerate(SKILLS, start=1)
    )
