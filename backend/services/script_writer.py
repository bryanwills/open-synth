"""
AI Script Writer service using Anthropic's Claude API.
Generates, varies, and improves video scripts.
"""
import os
from typing import List, Optional

import anthropic

TONE_DESCRIPTIONS = {
    "professional": "clear, confident, and authoritative",
    "casual": "friendly, conversational, and relaxed",
    "enthusiastic": "energetic, upbeat, and inspiring",
    "warm": "approachable, sincere, and personable",
}

LENGTH_DESCRIPTIONS = {
    "short": "60-90 seconds",
    "medium": "2-3 minutes",
    "long": "4-6 minutes",
}

SYSTEM_INSTRUCTIONS = """
You are a professional scriptwriter for short-form video content.
You write clear, engaging scripts that are spoken aloud by presenters.
Your scripts include natural pauses, emphasis, and a conversational tone.
Keep sentences relatively short and easy to speak.
Avoid jargon unless it fits the topic and audience.
The script should sound like someone is genuinely talking to the viewer.
"""

def _get_client() -> anthropic.Anthropic:
    """Return an Anthropic client, reading the API key from the environment."""
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        raise RuntimeError("ANTHROPIC_API_KEY environment variable not set")
    return anthropic.Anthropic(api_key=api_key)

def generate_script(topic: str, tone: str = "professional", length: str = "medium") -> str:
    """
    Generate a video script on a given topic.

    topic: The subject of the video
    tone: "professional", "casual", "enthusiastic", or "warm"
    length: "short", "medium", or "long"

    Returns the script text.
    """
    client = _get_client()

    tone_text = TONE_DESCRIPTIONS.get(tone, "clear and engaging")
    length_text = LENGTH_DESCRIPTIONS.get(length, "2 minutes")

    user_message = f"""
Write a video script about: {topic}

Tone: {tone} ({tone_text})
Target length: {length} ({length_text})

The script should be written as the presenter speaking directly to the viewer.
Include natural pacing and occasional pauses.
End with a natural conclusion, not a cliffhanger.
Do not include stage directions or camera notes—just what the presenter says.
"""

    response = client.messages.create(
        model="claude-3-haiku-20240307",
        system=SYSTEM_INSTRUCTIONS,
        messages=[{"role": "user", "content": user_message}],
        max_tokens=2000,
    )

    return response.content[0].text.strip()

def vary_script(script: str, style: str = "slightly shorter") -> str:
    """
    Generate a variation of an existing script.

    script: The original script
    style: Describes how the variation should differ
    """
    client = _get_client()

    user_message = f"""
Here is a video script:

{script}

Produce a variant that is {style}. Preserve the core message and structure but
rephrase it differently. Return only the new script text, no explanations.
"""

    response = client.messages.create(
        model="claude-3-haiku-20240307",
        system=SYSTEM_INSTRUCTIONS,
        messages=[{"role": "user", "content": user_message}],
        max_tokens=2000,
    )

    return response.content[0].text.strip()

def improve_script(script: str, feedback: str = "") -> str:
    """
    Improve an existing script based on optional feedback.

    script: The original script
    feedback: Specific feedback (if any) to address (default: general polish)
    """
    client = _get_client()

    if feedback:
        user_message = f"""
Here is a draft video script:

{script}

Improve it specifically in response to this feedback: "{feedback}"
Return only the improved script.
"""
    else:
        user_message = f"""
Here is a video script:

{script}

Polish it for clarity, flow, and natural pacing. Keep the message and structure
the same but improve word choice and phrasing. Return only the improved script.
"""

    response = client.messages.create(
        model="claude-3-haiku-20240307",
        system=SYSTEM_INSTRUCTIONS,
        messages=[{"role": "user", "content": user_message}],
        max_tokens=2000,
    )

    return response.content[0].text.strip()
