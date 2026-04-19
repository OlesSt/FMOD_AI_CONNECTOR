import customtkinter as ctk
from tkinter import filedialog
import json
import os
import sys
import threading

from providers.elevenlabs import get_credits_remaining


def get_app_dir() -> str:
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    else:
        return os.path.dirname(os.path.abspath(__file__))


def get_config_path() -> str:
    return os.path.join(get_app_dir(), "config.json")


def save_config(config: dict):
    with open(get_config_path(), "w") as f:
        json.dump(config, f, indent=2)


DEFAULT_CONFIG = {
    "api_keys": {
        "elevenlabs": ""
    },
    "active_profile": "",
    "profiles": [],
    "fmod_tcp_port": 3663,
    "normalize_db": -9.0
}

def load_config() -> dict:
    path = get_config_path()
    if not os.path.exists(path):
        save_config(DEFAULT_CONFIG)
        return DEFAULT_CONFIG.copy()
    with open(path, "r") as f:
        return json.load(f)


class App(ctk.CTk):

    def __init__(self):
        super().__init__()

        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        self.title("FMOD SFX Generator")
        self.geometry("460x560")
        self.resizable(False, False)

        self.config_data = load_config()

        self._build_ui()
        self._refresh_projects()
        self._fetch_credits()
        self._start_connection()

    def _build_ui(self):

        ctk.CTkLabel(
            self,
            text="FMOD SFX Generator",
            font=ctk.CTkFont(size=20, weight="bold")
        ).pack(pady=(22, 2))

        # Credits row
        credits_row = ctk.CTkFrame(self, fg_color="transparent")
        credits_row.pack(pady=(0, 4))

        self.credits_label = ctk.CTkLabel(
            credits_row,
            text="Credits remaining: …",
            font=ctk.CTkFont(size=12),
            text_color="gray"
        )
        self.credits_label.pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            credits_row,
            text="↻",
            width=28, height=22,
            font=ctk.CTkFont(size=13),
            command=self._fetch_credits
        ).pack(side="left")

        # Connection status
        self.status_label = ctk.CTkLabel(
            self,
            text="● Connecting…",
            font=ctk.CTkFont(size=12),
            text_color="gray"
        )
        self.status_label.pack(pady=(0, 12))

        # API Key card — only shown if key is missing from config
        self.api_card = ctk.CTkFrame(self)
        existing_key = self.config_data["api_keys"].get("elevenlabs", "")
        if not existing_key:
            self._build_api_card()

        # Projects card
        card = ctk.CTkFrame(self)
        card.pack(fill="x", padx=20, pady=(0, 8))

        ctk.CTkLabel(
            card,
            text="Projects",
            font=ctk.CTkFont(size=13, weight="bold")
        ).pack(anchor="w", padx=16, pady=(12, 4))

        self.radio_frame = ctk.CTkFrame(card, fg_color="transparent")
        self.radio_frame.pack(fill="x", padx=16, pady=(0, 4))

        self.selected_project = ctk.StringVar()

        ctk.CTkButton(
            card,
            text="+ Register Project",
            width=160, height=30,
            command=self._add_project
        ).pack(anchor="w", padx=16, pady=(6, 12))

        # Warning label
        self.warning_label = ctk.CTkLabel(
            self,
            text="",
            font=ctk.CTkFont(size=11),
            text_color="orange"
        )
        self.warning_label.pack(pady=(4, 0))

    def _build_api_card(self):
        self.api_card.pack(fill="x", padx=20, pady=(0, 8))

        ctk.CTkLabel(
            self.api_card,
            text="ElevenLabs API Key",
            font=ctk.CTkFont(size=13, weight="bold")
        ).pack(anchor="w", padx=16, pady=(12, 4))

        key_row = ctk.CTkFrame(self.api_card, fg_color="transparent")
        key_row.pack(fill="x", padx=16, pady=(0, 12))

        self.api_key_entry = ctk.CTkEntry(
            key_row,
            placeholder_text="Paste API key here…",
            show="•",
            height=32,
            width=280
        )
        self.api_key_entry.pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            key_row,
            text="Save",
            width=70, height=32,
            command=self._save_api_key
        ).pack(side="left")

    def _save_api_key(self):
        key = self.api_key_entry.get().strip()
        if not key:
            self._show_warning("⚠️  Please enter an API key.")
            return
        self.config_data["api_keys"]["elevenlabs"] = key
        save_config(self.config_data)
        self.api_card.pack_forget()
        self._show_warning("✓  API key saved.", color="green")
        self._fetch_credits()

    def _refresh_projects(self):
        for widget in self.radio_frame.winfo_children():
            widget.destroy()

        profiles = self.config_data.get("profiles", [])

        if not profiles:
            ctk.CTkLabel(
                self.radio_frame,
                text="No projects registered yet.",
                text_color="gray"
            ).pack(anchor="w")
            return

        for profile in profiles:
            name = profile["name"]

            row = ctk.CTkFrame(self.radio_frame, fg_color="transparent")
            row.pack(fill="x", pady=2)

            ctk.CTkRadioButton(
                row,
                text=name,
                variable=self.selected_project,
                value=name,
                command=self._on_project_selected
            ).pack(side="left")

            ctk.CTkButton(
                row,
                text="✕",
                width=24, height=22,
                font=ctk.CTkFont(size=11),
                fg_color="transparent",
                hover_color="#3a1a1a",
                text_color="#cc4444",
                command=lambda n=name: self._delete_project(n)
            ).pack(side="right")

        active = self.config_data.get("active_profile", "")
        if active:
            self.selected_project.set(active)

    def _on_project_selected(self):
        selected = self.selected_project.get()
        self.config_data["active_profile"] = selected
        save_config(self.config_data)
        self._show_warning(f"⚠️  Make sure {selected} is open in FMOD")

    def _add_project(self):
        folder = filedialog.askdirectory(title="Select FMOD Assets Folder")
        if not folder:
            return

        project_name = os.path.basename(os.path.dirname(folder))

        for profile in self.config_data["profiles"]:
            if profile["assets_path"] == folder:
                self._show_warning("⚠️  This folder is already registered.")
                return

        self.config_data["profiles"].append({
            "name": project_name,
            "assets_path": folder
        })
        self.config_data["active_profile"] = project_name
        save_config(self.config_data)
        self._refresh_projects()

    def _delete_project(self, name: str):
        self.config_data["profiles"] = [
            p for p in self.config_data["profiles"] if p["name"] != name
        ]
        if self.config_data.get("active_profile") == name:
            remaining = self.config_data["profiles"]
            self.config_data["active_profile"] = remaining[0]["name"] if remaining else ""
        save_config(self.config_data)
        self._refresh_projects()

    def _show_warning(self, message: str, duration_ms: int = 5000, color: str = "orange"):
        self.warning_label.configure(text=message, text_color=color)
        self.after(duration_ms, lambda: self.warning_label.configure(text=""))

    def _fetch_credits(self):
        self.credits_label.configure(text="Credits remaining: …", text_color="gray")

        def fetch():
            api_key = self.config_data["api_keys"].get("elevenlabs", "")
            remaining = get_credits_remaining(api_key)
            self.after(0, lambda: self.credits_label.configure(
                text=f"Credits remaining: {remaining}",
                text_color="gray"
            ))

        threading.Thread(target=fetch, daemon=True).start()

    def _start_connection(self):
        import watcher as w
        thread = threading.Thread(target=w.watch, daemon=True)
        thread.start()
        self.status_label.configure(text="● Connected", text_color="green")
        print("Connection started.")


if __name__ == "__main__":
    app = App()
    app.mainloop()