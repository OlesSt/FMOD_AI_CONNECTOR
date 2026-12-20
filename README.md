# FMOD AI Connector

Generate sound effects from a text prompt and get them straight into your FMOD Studio project.

Type *"heavy wooden door creaking open"*, and a few seconds later the sound is generated with the ElevenLabs API, normalized, saved to your Assets folder and imported into FMOD Studio.

![Demo](docs/demo.gif)

## How it works

```
FMOD Studio script  →  writes a trigger file with your prompt
        ↓
Watcher app         →  sends the prompt to ElevenLabs
        ↓
ElevenLabs API      →  returns the generated sound
        ↓
Watcher app         →  normalizes, makes mono, saves WAV to Assets
        ↓
FMOD Studio         →  imports the file automatically (TCP 3663)
```

## Features

- Text-to-SFX without leaving FMOD Studio
- Automatic import into the Audio Bin
- Peak normalization (−9 dBFS by default) and optional mono
- Files named after the prompt, never overwritten
- Several FMOD projects, switchable in the app
- Remaining ElevenLabs credits shown in the app

## Quick start

```bash
git clone https://github.com/OlesSt/FMOD_AI_CONNECTOR.git
cd FMOD_AI_CONNECTOR
pip install customtkinter requests numpy soundfile pydub
python app.py
```

1. Paste your ElevenLabs API key and click **Save**.
2. Click **+ Register Project** and pick your FMOD project's **Assets** folder.
3. Add the FMOD Studio script to FMOD's scripts folder and choose **Scripts → Reload**.
4. Run the script in FMOD Studio and type a prompt. The sound appears in the Audio Bin.

Your API key is saved only in a local `config.json`, which git ignores.

**Requirements:** Python 3.9+, FMOD Studio 2.x, an ElevenLabs API key. Tested on macOS and Windows.

---

Made by **Oles Stepanov**, sound designer and composer · [Showreel](https://youtube.com/playlist?list=PL4IStH-UN-GEp6yS96b5D2NDGqeA_GDhe) · [GitHub](https://github.com/OlesSt)
