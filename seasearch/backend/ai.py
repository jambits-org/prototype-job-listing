import json
from openai import OpenAI
from config import get_settings

settings = get_settings()

client = OpenAI(api_key=settings.openai_api_key)


def call_gpt(prompt: str, temperature: float = 0.3) -> dict | list | str:
    """Call GPT and return parsed JSON or raw string."""
    response = client.chat.completions.create(
        model=settings.openai_model,
        messages=[{"role": "user", "content": prompt}],
        temperature=temperature,
        response_format={"type": "json_object"}
        if "Return ONLY valid JSON" in prompt and "array" not in prompt.lower()
        else None,
    )
    content = response.choices[0].message.content.strip()
    try:
        return json.loads(content)
    except json.JSONDecodeError:
        # Strip markdown code fences if present
        if content.startswith("```"):
            content = content.split("```")[1]
            if content.startswith("json"):
                content = content[4:]
        try:
            return json.loads(content.strip())
        except Exception:
            return content


def call_gpt_text(prompt: str, temperature: float = 0.5) -> str:
    """Call GPT and return plain text."""
    response = client.chat.completions.create(
        model=settings.openai_model,
        messages=[{"role": "user", "content": prompt}],
        temperature=temperature,
    )
    return response.choices[0].message.content.strip()
