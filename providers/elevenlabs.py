import requests


def get_credits_remaining(api_key: str) -> str:
    url = "https://api.elevenlabs.io/v1/user/subscription"
    headers = {"xi-api-key": api_key}

    try:
        response = requests.get(url, headers=headers)
        if response.status_code == 200:
            data = response.json()
            used = data.get("character_count", 0)
            limit = data.get("character_limit", 0)
            remaining = limit - used
            return str(remaining)
    except Exception:
        pass

    return "unknown"


def generate(prompt: str, duration: float, api_key: str) -> tuple[bytes, dict]:

    url = "https://api.elevenlabs.io/v1/sound-generation"

    headers = {
        "xi-api-key": api_key,
        "Content-Type": "application/json"
    }

    payload = {
        "text": prompt,
        "duration_seconds": duration,
        "prompt_influence": 0.3
    }

    response = requests.post(url, headers=headers, json=payload)

    if response.status_code != 200:
        raise Exception(f"ElevenLabs error {response.status_code}: {response.text}")

    # Fetch remaining credits after generation
    remaining = get_credits_remaining(api_key)

    credit_info = {
        "remaining": remaining
    }

    return response.content, credit_info