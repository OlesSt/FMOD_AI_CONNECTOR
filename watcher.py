import json
import os
import sys
import time
import socket
import threading
import logging

_path_lock = threading.Lock()

from dsp import process_audio
from providers import elevenlabs
from providers import elevenlabs_music


def get_watcher_dir() -> str:
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    else:
        return os.path.dirname(os.path.abspath(__file__))


# ─────────────────────────────────────────────
#  Logging — writes to watcher.log next to the executable
# ─────────────────────────────────────────────

log_path = os.path.join(get_watcher_dir(), "watcher.log")
logging.basicConfig(
    filename=log_path,
    level=logging.DEBUG,
    format="%(asctime)s %(message)s"
)

def log(msg: str):
    logging.info(msg)
    print(msg)


# ─────────────────────────────────────────────
#  Config
# ─────────────────────────────────────────────

def load_config() -> dict:
    config_path = os.path.join(get_watcher_dir(), "config.json")
    with open(config_path, "r") as f:
        return json.load(f)


def get_active_assets_path(config: dict):
    active = config["active_profile"]
    if not active:
        return None
    for profile in config["profiles"]:
        if profile["name"] == active:
            return profile["assets_path"]
    return None


# ─────────────────────────────────────────────
#  Helpers
# ─────────────────────────────────────────────

def build_output_path(assets_path: str, prompt: str, provider_name: str, ext: str = "wav") -> str:
    with _path_lock:
        clean = prompt.strip().lower()
        clean = "".join(c if c.isalnum() or c == " " else "" for c in clean)
        clean = "_".join(clean.split())[:40]

        base = f"{clean}_{provider_name}"
        output_path = os.path.join(assets_path, f"{base}.{ext}")

        counter = 1
        while os.path.exists(output_path):
            output_path = os.path.join(assets_path, f"{base}_{counter}.{ext}")
            counter += 1

        # Reserve the filename immediately so other threads don't claim it
        open(output_path, "w").close()

        return output_path


def send_to_fmod(js_command: str, port: int):
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.connect(("127.0.0.1", port))
        sock.sendall((js_command + "\n").encode("utf-8"))
        response = sock.recv(4096).decode("utf-8")
        sock.close()
        log(f"FMOD response: {response}")
    except Exception as e:
        log(f"FMOD TCP error: {e}")


# ─────────────────────────────────────────────
#  SFX generation
# ─────────────────────────────────────────────

def process_provider(provider_name: str, prompt: str, duration: float,
                     make_mono: bool, assets_path: str,
                     api_keys: dict, fmod_port: int, normalize_db: float):
    try:
        log(f"[{provider_name}] Generating...")

        if provider_name == "elevenlabs":
            audio_bytes, credit_info = elevenlabs.generate(prompt, duration, api_keys.get("elevenlabs", ""))
            log(f"[elevenlabs] Credits remaining: {credit_info['remaining']}")
        else:
            log(f"[{provider_name}] Unknown provider, skipping")
            return

        temp_path = os.path.join(assets_path, f"_temp_{provider_name}_{threading.get_ident()}.wav")
        with open(temp_path, "wb") as f:
            f.write(audio_bytes)

        output_path = build_output_path(assets_path, prompt, provider_name)
        process_audio(temp_path, output_path, make_mono, normalize_db)
        os.remove(temp_path)

        log(f"[{provider_name}] Saved: {output_path}")
        send_to_fmod(f'studio.project.importAudioFile("{output_path}");', fmod_port)

    except Exception as e:
        log(f"[{provider_name}] Error: {e}")


# ─────────────────────────────────────────────
#  Music generation
# ─────────────────────────────────────────────

def process_music(prompt: str, duration: float,
                  assets_path: str, api_keys: dict, fmod_port: int):
    try:
        log("[music] Generating...")

        audio_bytes, ext = elevenlabs_music.generate(
            prompt, duration, api_keys.get("elevenlabs", "")
        )

        temp_path = os.path.join(assets_path, f"_temp_music.{ext}")
        with open(temp_path, "wb") as f:
            f.write(audio_bytes)

        output_path = build_output_path(assets_path, prompt, "music", "wav")
        process_audio(temp_path, output_path, make_mono=False, target_db=-9.0)

        if os.path.exists(temp_path):
            os.remove(temp_path)

        log(f"[music] Saved: {output_path}")
        send_to_fmod(f'studio.project.importAudioFile("{output_path}");', fmod_port)

    except Exception as e:
        log(f"[music] Error: {e}")


# ─────────────────────────────────────────────
#  Main watcher loop
# ─────────────────────────────────────────────

def watch():
    log("Watcher started")

    while True:
        config = load_config()
        assets_path = get_active_assets_path(config)
        if not assets_path:
            time.sleep(1)
            continue

        fmod_port    = config["fmod_tcp_port"]
        api_keys     = config["api_keys"]
        normalize_db = config["normalize_db"]

        trigger_dir        = os.path.dirname(assets_path)
        trigger_path       = os.path.join(trigger_dir, "fmod_ai_trigger.json")
        trigger_music_path = os.path.join(trigger_dir, "fmod_ai_trigger_music.json")

        os.makedirs(assets_path, exist_ok=True)

        # ── SFX trigger ──
        if os.path.exists(trigger_path):
            try:
                with open(trigger_path, "r") as f:
                    trigger = json.load(f)

                prompt = trigger.get("prompt", "")
                duration = float(trigger.get("duration", 2.0))
                make_mono = trigger.get("mono", False)
                providers = trigger.get("providers", ["elevenlabs"])

                # variations = 4
                #
                # log(f"Trigger [SFX]: '{prompt}' | {duration}s | mono={make_mono} | variations={variations}")
                #
                # os.remove(trigger_path)
                #
                # for provider_name in providers:
                #     for i in range(variations):
                #         t = threading.Thread(
                #             target=process_provider,
                #             args=(provider_name, prompt, duration,
                #                   make_mono, assets_path,
                #                   api_keys, fmod_port, normalize_db)
                #         )
                #         t.start()

                log(f"Trigger [SFX]: '{prompt}' | {duration}s | mono={make_mono} | providers={providers}")

                os.remove(trigger_path)

                for provider_name in providers:
                    t = threading.Thread(
                        target=process_provider,
                        args=(provider_name, prompt, duration,
                              make_mono, assets_path,
                              api_keys, fmod_port, normalize_db)
                    )
                    t.start()

            except Exception as e:
                log(f"Watcher error (sfx): {e}")

        # ── Music trigger — disabled until corporate Music API access confirmed ──
        # if os.path.exists(trigger_music_path):
        #     try:
        #         with open(trigger_music_path, "r") as f:
        #             trigger = json.load(f)
        #         prompt   = trigger.get("prompt", "")
        #         duration = float(trigger.get("duration", 0))
        #         log(f"Trigger [MUSIC]: '{prompt}' | {duration}s")
        #         os.remove(trigger_music_path)
        #         t = threading.Thread(
        #             target=process_music,
        #             args=(prompt, duration, assets_path, api_keys, fmod_port)
        #         )
        #         t.start()
        #     except Exception as e:
        #         log(f"Watcher error (music): {e}")

        time.sleep(1)


if __name__ == "__main__":
    watch()