"""JARVIS skill catalogue.

This is a descriptive allow-list, not an arbitrary code execution system.
Sensitive actions must keep their own confirmation flow.
"""

SKILLS = [
    {"name": "Desktop Control", "commands": "Open supported apps, adjust volume, take screenshots, lock the PC", "safety": "Allow-listed actions only"},
    {"name": "Web Navigator", "commands": "Open YouTube and Google, or search YouTube by voice", "safety": "Opens pages; does not bypass sign-ins"},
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
