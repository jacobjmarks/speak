"""Paths, defaults, model catalogs, and settings persistence."""
import json
import os
import time

from .platform_utils import TRAY_NAME, app_data_dir

APP_DIR = app_data_dir()
SETTINGS_FILE = APP_DIR / "settings.json"
HISTORY_FILE = APP_DIR / "history.sqlite3"
MODELS_DIR = APP_DIR / "models"
ASR_LOG = APP_DIR / "runtime.log"
CLEANUP_LOG = APP_DIR / "cleanup-runtime.log"

REPO_URL = "https://github.com/jacobjmarks/speak"
COFFEE_URL = "https://buymeacoffee.com/jacobjmarks"
SPONSOR_URL = "https://github.com/sponsors/jacobjmarks"

AUDIO_DIM_STEP = 5


def snap_audio_dim_percent(percent: int) -> int:
    return ((percent + AUDIO_DIM_STEP // 2) // AUDIO_DIM_STEP) * AUDIO_DIM_STEP


# close_action: "ask" until the user answers the first-close prompt, then "tray" or "exit".
DEFAULTS = {
    "hotkey": "right alt",
    "shortcut_mode": "auto",
    "close_action": "ask",
    "history_enabled": False,
    "auto_paste": True,
    "press_enter": False,  # experimental: Enter after pasting, only if the same app is still in front
    "press_enter_before": False,  # experimental: Enter before pasting, same app check
    "audio_dim_enabled": False,
    "audio_dim_percent": 20,
    "expanded_sections": [],  # settings sections whose "More options" are open (ADVANCED_SECTIONS ids)
    "onboarding_done": False,  # first-run setup finished or skipped
    "mic_device": None,  # device name; None = system default
    "overlay_enabled": True,
    "overlay_position": "cursor",
    "live_preview": "line",
    "model": "nemotron-3.5",
    "language": "auto",
    "tidy": "auto",
    "corrections": True,  # large model drops "no wait, ..." originals; False keeps every word
    "cleanup_model": "auto",
    "cleanup_device": "auto",
    "theme": "System",
    "updates": "notify",
    "prereleases": False,
    "unload_after": "5",  # minutes idle before models leave RAM/VRAM; "never" keeps them
}

ASR_MODELS = {"nemotron-3.5": "Nemotron 3.5 ASR (multilingual)"}
TRANSCRIPTION_READY_LANGUAGES = {
    "en-US": "English (US)",
    "en-GB": "English (UK)",
    "es-US": "Spanish (US)",
    "es-ES": "Spanish (Spain)",
    "fr-FR": "French (France)",
    "fr-CA": "French (Canada)",
    "it-IT": "Italian",
    "pt-BR": "Portuguese (Brazil)",
    "pt-PT": "Portuguese (Portugal)",
    "nl-NL": "Dutch",
    "de-DE": "German",
    "tr-TR": "Turkish",
    "ru-RU": "Russian",
    "ar-AR": "Arabic",
    "hi-IN": "Hindi",
    "ja-JP": "Japanese",
    "ko-KR": "Korean",
    "vi-VN": "Vietnamese",
    "uk-UA": "Ukrainian",
}
BROAD_COVERAGE_LANGUAGES = {
    "pl-PL": "Polish",
    "sv-SE": "Swedish",
    "cs-CZ": "Czech",
    "nb-NO": "Norwegian Bokmål",
    "da-DK": "Danish",
    "bg-BG": "Bulgarian",
    "fi-FI": "Finnish",
    "hr-HR": "Croatian",
    "sk-SK": "Slovak",
    "zh-CN": "Mandarin Chinese",
    "hu-HU": "Hungarian",
    "ro-RO": "Romanian",
    "et-EE": "Estonian",
}
LANGUAGES = {"auto": "Detect automatically", **TRANSCRIPTION_READY_LANGUAGES, **BROAD_COVERAGE_LANGUAGES}

# Benchmarks: docs/wayfinder/research/dictation-quality.md. Only Large handles self-corrections.
CLEANUP_MODELS = {
    "qwen25-q4km": {
        "label": "Small · Qwen 2.5 0.5B (0.5 GB)",
        "repo": "Qwen/Qwen2.5-0.5B-Instruct-GGUF",
        "file": "qwen2.5-0.5b-instruct-q4_k_m.gguf",
        "size_mb": 491,
        "runtime_headroom_mb": 512,
    },
    "qwen3-4b-2507": {
        "label": "Large · Qwen3 4B Instruct (2.5 GB)",
        "repo": "bartowski/Qwen_Qwen3-4B-Instruct-2507-GGUF",
        "file": "Qwen_Qwen3-4B-Instruct-2507-Q4_K_M.gguf",
        "size_mb": 2500,
        "runtime_headroom_mb": 1500,
    },
}
SMALL_MODEL, LARGE_MODEL = "qwen25-q4km", "qwen3-4b-2507"

SHORTCUT_MODES = {"auto": "Hold or tap", "hold": "Hold to talk", "toggle": "Tap to start and stop"}
SHORTCUT_MODE_HINTS = {"auto": "Hold while you speak, or tap to start and stop",
                       "hold": "Hold while you speak. Let go to finish",
                       "toggle": "Tap to start. Tap again to stop"}
TIDY_LEVELS = ("off", "fast", "auto", "best")  # stored values (see tidy.py); shown as TIDY_STYLES + model size
# How Settings and first-run setup present tidy-up: a style, then (for Smart) tidy.MODEL_SIZES.
TIDY_STYLES = {"off": ("Off", "Exactly as said"), "fast": ("Quick", "Removes ums, instant"), "ai": ("Smart", "AI tidy-up")}
# Any other saved value is a llama.cpp device id (e.g. "Vulkan1") picked from the detected graphics cards.
CLEANUP_DEVICES = {
    "auto": "Automatic (recommended)",
    "cpu": "CPU: Processor only",
    "gpu": "GPU: Automatic (best available)",
}
CLOSE_ACTIONS = {"ask": "Ask me", "tray": f"Keep running in the {TRAY_NAME}", "exit": "Quit Speak"}
OVERLAY_POSITIONS = {"cursor": "Below my cursor", "top": "Top of screen", "bottom": "Bottom of screen"}
LIVE_PREVIEW_LINES = 3  # the overlay's "full" preview wraps and keeps only this many newest lines
LIVE_PREVIEWS = {"line": "One sliding line", "full": f"Up to {LIVE_PREVIEW_LINES} lines", "off": "Off"}
THEMES = ("System", "Light", "Dark")
# Speech model ~1 GB RAM, large tidy model ~3 GB VRAM. Reloading costs ~2-4 s on the next dictation.
UNLOAD_AFTER = {"0": "Right away (slower start)", "5": "After 5 minutes", "30": "After 30 minutes", "never": "Never"}
UPDATE_MODES = {"auto": "Install automatically", "notify": "Just tell me", "off": "Don't check"}
UPDATE_MODE_HINTS = {"auto": "Checks daily and installs when you restart Speak",
                     "notify": "Checks daily and tells you. Nothing installs by itself",
                     "off": "Never checks. You can check by hand in Settings"}

# Names and hints used by both Settings and first-run setup, so a choice made during setup is easy to find again.
AUDIO_DIM_LABEL, AUDIO_DIM_HINT = "Quiet other sounds while I talk", "Lowers music and videos, then restores them"
PRERELEASES_LABEL, PRERELEASES_HINT = "Try new versions early", "They arrive sooner and may have bugs"
MODEL_SIZE_LABEL = "Model size"
DEVICE_LABEL, DEVICE_HINT = "Runs on", "Your graphics card is faster when you have one"
CORRECTIONS_LABEL, CORRECTIONS_HINT = "Fix changes of mind", "“Tuesday, no wait, Wednesday” becomes “Wednesday”"
CORRECTIONS_NEEDS_LARGE = "Needs the Large model"
TIDY_NOT_USED = "Not used with Off or Quick"
# Settings sections with a "More options" part (ui/pages/settings.py); `expanded_sections` holds the open ones.
ADVANCED_SECTIONS = ("typing",)


READ_RETRY_DELAYS = (0.1, 0.2, 0.4, 0.8)  # seconds; locks from antivirus/indexers at login clear quickly
SAVE_RETRY_DELAYS = (0.05, 0.1, 0.2)
UNREADABLE, DAMAGED = "unreadable", "damaged"  # problems `read_settings` reports


def _retry(action, delays):
    for delay in delays:
        try:
            return action()
        except OSError:
            time.sleep(delay)
    return action()


def _read_settings_file() -> str | None:
    try:
        return SETTINGS_FILE.read_text(encoding="utf-8")
    except FileNotFoundError:  # first run, not an error
        return None


def read_settings() -> tuple[dict, str | None]:
    """Settings plus the problem that made them defaults: `UNREADABLE` (a read still failing after retries; the
    file is untouched and must not be saved over), `DAMAGED` (not a JSON object; kept as settings.json.bak), or
    None. With a problem the user is not new, so setup is skipped."""
    problem = None
    try:
        text = _retry(_read_settings_file, READ_RETRY_DELAYS)
    except OSError:
        stored, problem = {}, UNREADABLE
    else:
        stored = {}
        if text is not None:
            try:
                stored = json.loads(text)
            except json.JSONDecodeError:
                stored = None
            if not isinstance(stored, dict):  # unparseable, or valid JSON but not an object (e.g. [] or null)
                try:
                    SETTINGS_FILE.with_name(SETTINGS_FILE.name + ".bak").write_text(text, encoding="utf-8")
                except OSError:
                    pass
                stored, problem = {}, DAMAGED
    settings = _normalize(stored)
    if problem:
        settings["onboarding_done"] = True
    return settings, problem


def load_settings() -> dict:
    return read_settings()[0]


def _normalize(stored: dict) -> dict:
    settings = {**DEFAULTS, **stored}
    if stored and "tidy" not in stored:  # pre-tidy settings used cleanup_enabled + cleanup_mode
        settings["tidy"] = "auto" if stored.get("cleanup_enabled", True) else "off"
        settings["cleanup_model"] = "auto"
    if settings["tidy"] == "balanced":
        settings["tidy"] = "auto"
    if isinstance(settings["live_preview"], bool):
        settings["live_preview"] = "line" if settings["live_preview"] else "off"
    if not isinstance(settings["onboarding_done"], bool):
        settings["onboarding_done"] = DEFAULTS["onboarding_done"]
    if not isinstance(settings["audio_dim_enabled"], bool):
        settings["audio_dim_enabled"] = DEFAULTS["audio_dim_enabled"]
    if (not isinstance(settings["audio_dim_percent"], int) or isinstance(settings["audio_dim_percent"], bool)
            or not 10 <= settings["audio_dim_percent"] <= 90):
        settings["audio_dim_percent"] = DEFAULTS["audio_dim_percent"]
    else:
        settings["audio_dim_percent"] = snap_audio_dim_percent(settings["audio_dim_percent"])
    if "hold_to_talk" in stored and "shortcut_mode" not in stored:
        settings["shortcut_mode"] = "auto" if stored["hold_to_talk"] else "toggle"
    if "check_updates" in stored and "updates" not in stored:
        settings["updates"] = "auto" if stored["check_updates"] else "off"
    if "expanded_sections" not in stored and stored.get("advanced_settings") is True:  # one global Advanced switch
        settings["expanded_sections"] = list(ADVANCED_SECTIONS)
    if isinstance(settings["expanded_sections"], list):
        settings["expanded_sections"] = [s for s in ADVANCED_SECTIONS if s in settings["expanded_sections"]]
    else:
        settings["expanded_sections"] = []
    for key in ("cleanup_enabled", "cleanup_mode", "check_updates", "hold_to_talk", "advanced_settings"):
        settings.pop(key, None)
    if not isinstance(settings["model"], str) or settings["model"] not in ASR_MODELS:
        settings["model"] = DEFAULTS["model"]
    if not isinstance(settings["language"], str) or settings["language"] not in LANGUAGES:
        settings["language"] = DEFAULTS["language"]
    if not isinstance(settings["cleanup_model"], str) or settings["cleanup_model"] not in CLEANUP_MODELS:
        settings["cleanup_model"] = "auto"
    if not isinstance(settings["cleanup_device"], str) or not settings["cleanup_device"]:
        settings["cleanup_device"] = DEFAULTS["cleanup_device"]
    for key, allowed in (("tidy", TIDY_LEVELS), ("close_action", CLOSE_ACTIONS),
                         ("overlay_position", OVERLAY_POSITIONS), ("live_preview", LIVE_PREVIEWS), ("updates", UPDATE_MODES),
                         ("shortcut_mode", SHORTCUT_MODES), ("unload_after", UNLOAD_AFTER)):
        if settings[key] not in allowed:
            settings[key] = DEFAULTS[key]
    return settings


def save_settings(settings: dict) -> None:
    """Raises OSError if the file still can't be written after retries."""
    def write():
        APP_DIR.mkdir(parents=True, exist_ok=True)
        temp = SETTINGS_FILE.with_name(SETTINGS_FILE.name + ".tmp")
        temp.write_text(json.dumps(settings, indent=2), encoding="utf-8")
        os.replace(temp, SETTINGS_FILE)  # replace, not rewrite: a crash mid-write can't leave a truncated file
    _retry(write, SAVE_RETRY_DELAYS)