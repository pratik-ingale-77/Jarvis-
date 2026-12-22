"""Small, transparent specialist routing for the local JARVIS brain."""

AGENTS = {
    "general": {
        "name": "CORE",
        "prompt": "Be a capable, concise personal assistant. Ask a focused follow-up if needed."
    },
    "coding": {
        "name": "CODE",
        "prompt": "Act as a careful senior programming mentor. Explain assumptions, give runnable examples, and never claim code was tested unless it was."
    },
    "study": {
        "name": "STUDY",
        "prompt": "Act as a patient tutor. Explain step by step, use a small example, and help the learner understand rather than merely memorise."
    },
    "planning": {
        "name": "MISSION PLANNER",
        "prompt": "Turn the request into a practical plan with ordered steps, dependencies, and realistic checkpoints. Do not claim to execute the plan."
    },
}


def select_agent(message):
    text = (message or "").lower()
    if any(word in text for word in ("python", "code", "program", "debug", "error", "html", "javascript", "github", "api")):
        return "coding"
    if any(word in text for word in ("explain", "teach me", "homework", "exam", "formula", "algorithm", "study", "definition")):
        return "study"
    if any(word in text for word in ("plan", "roadmap", "schedule", "steps", "organise", "organize", "strategy")):
        return "planning"
    return "general"


def agent_prompt(agent_key):
    return AGENTS.get(agent_key, AGENTS["general"])["prompt"]


def agent_name(agent_key):
    return AGENTS.get(agent_key, AGENTS["general"])["name"]
