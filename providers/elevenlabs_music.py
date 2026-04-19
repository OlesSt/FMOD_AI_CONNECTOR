import requests


def generate(prompt: str, duration: float, api_key: str) -> tuple[bytes, str]:
    """
    Returns (audio_bytes, extension) — "wav" if account is Pro+, "mp3" otherwise.
    """

    url = "https://api.elevenlabs.io/v1/music"

    headers = {
        "xi-api-key": api_key,
        "Content-Type": "application/json"
    }

    payload = {"prompt": prompt}

    if duration and duration > 0:
        duration_ms = max(3000, min(int(duration * 1000), 600000))
        payload["music_length_ms"] = duration_ms

    # Try PCM/WAV first — requires Pro tier
    response = requests.post(
        url,
        headers=headers,
        json=payload,
        params={"output_format": "pcm_44100"},
        stream=True
    )

    if response.status_code == 200:
        print("[music] PCM/WAV received")
        return b"".join(response.iter_content(chunk_size=4096)), "wav"

    # Fall back to MP3
    print(f"[music] PCM not available ({response.status_code}), falling back to MP3")

    response = requests.post(
        url,
        headers=headers,
        json=payload,
        params={"output_format": "mp3_44100_128"},
        stream=True
    )

    if response.status_code != 200:
        raise Exception(f"ElevenLabs Music error {response.status_code}: {response.text}")

    return b"".join(response.iter_content(chunk_size=4096)), "mp3"