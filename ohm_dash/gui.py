"""Tkinter launcher menu for Ohm Dash.

Edit config.json to change the window, fonts, and colors. This file is also
structured as a simple Tkinter app that can be opened in PyUIBuilder.
"""

import json
import subprocess
import sys
import tkinter as tk
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
CONFIG_FILE = BASE_DIR / "config.json"
GAME_FILE = BASE_DIR / "main.py"
HIGH_SCORE_FILE = BASE_DIR / "high_score.json"
MISSED_QUESTIONS_FILE = BASE_DIR / "last_missed.json"

DEFAULT_CONFIG = {
    "window": {"width": 800, "height": 600, "title": "Ohm Dash - EE Arcade Game"},
    "fonts": {"family": "arial", "title": 44, "large": 26, "medium": 20, "small": 16},
    "colors": {
        "background": [18, 24, 38], "panel": [30, 41, 64], "player": [0, 220, 140],
        "text_light": [240, 244, 250], "accent": [255, 200, 60], "danger": [235, 85, 85]
    },
}


def load_config():
    """Read config.json and fill any omitted settings with defaults."""
    config = json.loads(json.dumps(DEFAULT_CONFIG))
    try:
        with CONFIG_FILE.open("r", encoding="utf-8") as config_file:
            supplied = json.load(config_file)
        for section, values in supplied.items():
            if isinstance(values, dict) and isinstance(config.get(section), dict):
                config[section].update(values)
    except (OSError, json.JSONDecodeError) as error:
        print(f"Could not read config.json; using defaults: {error}")
    return config


CONFIG = load_config()
WINDOW = CONFIG["window"]
FONTS = CONFIG["fonts"]
COLORS = CONFIG["colors"]


def rgb_to_hex(rgb):
    """Convert an RGB list from config.json to a Tkinter color string."""
    try:
        channels = [max(0, min(255, int(channel))) for channel in rgb[:3]]
        if len(channels) == 3:
            return "#{:02X}{:02X}{:02X}".format(*channels)
    except (TypeError, ValueError):
        pass
    return "#121826"


THEME = {name: rgb_to_hex(value) for name, value in COLORS.items()}
BG_COLOR = THEME.get("background", "#121826")
PANEL_COLOR = THEME.get("panel", "#1E2940")
GREEN = THEME.get("player", "#00DC8C")
TEXT_COLOR = THEME.get("text_light", "#F0F4FA")
GOLD = THEME.get("accent", "#FFC83C")
RED = THEME.get("danger", "#EB5555")
FONT_FAMILY = FONTS.get("family", "arial")

root = tk.Tk()
root.title(str(WINDOW.get("title", "Ohm Dash - EE Arcade Game")))
root.geometry(f"{int(WINDOW.get('width', 800))}x{int(WINDOW.get('height', 600))}")
root.configure(bg=BG_COLOR)
root.minsize(500, 400)

game_process = None
status_text = tk.StringVar(value="Catch the right EE answer in the falling lanes!")
high_score_text = tk.StringVar(value="High Score: 0")


def load_high_score():
    try:
        with HIGH_SCORE_FILE.open("r", encoding="utf-8") as score_file:
            return int(json.load(score_file).get("high_score", 0))
    except (OSError, TypeError, ValueError, json.JSONDecodeError):
        return 0


def load_missed_questions():
    try:
        with MISSED_QUESTIONS_FILE.open("r", encoding="utf-8") as missed_file:
            data = json.load(missed_file)
        return data if isinstance(data, list) else []
    except (OSError, json.JSONDecodeError):
        return []


high_score_text.set(f"High Score: {load_high_score()}")


def show_learn_mode():
    """Show the questions missed in the most recently completed game."""
    learn_window = tk.Toplevel(root)
    learn_window.title("Ohm Dash - Learn Mode")
    learn_window.geometry("650x480")
    learn_window.configure(bg=BG_COLOR)

    tk.Label(
        learn_window,
        text="LEARN MODE - MISSED QUESTIONS",
        font=(FONT_FAMILY, int(FONTS.get("large", 26)), "bold"),
        fg=GOLD,
        bg=BG_COLOR,
    ).pack(pady=(22, 12))

    text_area = tk.Text(
        learn_window,
        wrap="word",
        font=(FONT_FAMILY, int(FONTS.get("medium", 20))),
        fg=TEXT_COLOR,
        bg=PANEL_COLOR,
        padx=16,
        pady=12,
        relief="flat",
    )
    text_area.pack(expand=True, fill="both", padx=24, pady=12)

    missed = load_missed_questions()
    if not missed:
        text_area.insert("end", "No missed questions saved yet. Finish a game to review the questions you missed.")
    else:
        for index, item in enumerate(missed, start=1):
            text_area.insert("end", f"{index}. {item.get('prompt', 'Question unavailable')}\n")
            text_area.insert("end", f"Answer: {item.get('answer', 'Unavailable')}\n")
            text_area.insert("end", f"Explanation: {item.get('explanation', 'No explanation available.')}\n\n")
    text_area.configure(state="disabled")


def start_game():
    """Launch the existing Pygame game and return to this menu when it closes."""
    global game_process
    if game_process is not None and game_process.poll() is None:
        return
    if not GAME_FILE.is_file():
        status_text.set("Could not find main.py in the game folder.")
        return
    try:
        game_process = subprocess.Popen(
            [sys.executable, str(GAME_FILE), "--start-game"],
            cwd=str(BASE_DIR),
        )
        root.withdraw()
        check_game_finished()
    except OSError as error:
        status_text.set(f"Could not start the game: {error}")


def check_game_finished():
    if game_process is not None and game_process.poll() is None:
        root.after(250, check_game_finished)
    else:
        root.deiconify()
        root.lift()
        high_score_text.set(f"High Score: {load_high_score()}")
        status_text.set("Game closed. Ready for another round?")


def make_label(parent, text, size, color, bold=False):
    return tk.Label(
        parent,
        text=text,
        font=(FONT_FAMILY, size, "bold" if bold else "normal"),
        fg=color,
        bg=parent.cget("bg"),
    )


main_frame = tk.Frame(root, bg=BG_COLOR)
main_frame.pack(expand=True, fill="both", padx=30, pady=25)

make_label(main_frame, "OHM DASH", int(FONTS.get("title", 44)), GOLD, bold=True).pack(pady=(45, 18))
make_label(
    main_frame,
    "Catch the right EE answer in the falling lanes!",
    int(FONTS.get("medium", 20)),
    TEXT_COLOR,
).pack(pady=8)
make_label(
    main_frame,
    "Move: LEFT / RIGHT or A / D",
    int(FONTS.get("medium", 20)),
    GREEN,
).pack(pady=(8, 28))

menu_panel = tk.Frame(main_frame, bg=PANEL_COLOR, padx=35, pady=28)
menu_panel.pack(pady=8)

tk.Label(
    menu_panel,
    text="Ready to play?",
    font=(FONT_FAMILY, int(FONTS.get("large", 26)), "bold"),
    fg=TEXT_COLOR,
    bg=PANEL_COLOR,
).pack(pady=(0, 18))

tk.Label(
    menu_panel,
    textvariable=high_score_text,
    font=(FONT_FAMILY, int(FONTS.get("medium", 20)), "bold"),
    fg=GOLD,
    bg=PANEL_COLOR,
).pack(pady=(0, 14))

tk.Button(
    menu_panel,
    text="Start Game",
    font=(FONT_FAMILY, int(FONTS.get("large", 26)), "bold"),
    fg=BG_COLOR,
    bg=GOLD,
    activebackground=GREEN,
    relief="flat",
    padx=30,
    pady=10,
    command=start_game,
).pack(pady=8)

tk.Button(
    menu_panel,
    text="Learn Mode",
    font=(FONT_FAMILY, int(FONTS.get("medium", 20))),
    fg=BG_COLOR,
    bg=GREEN,
    activebackground=GOLD,
    relief="flat",
    padx=24,
    pady=7,
    command=show_learn_mode,
).pack(pady=8)

tk.Button(
    menu_panel,
    text="Exit",
    font=(FONT_FAMILY, int(FONTS.get("medium", 20))),
    fg=TEXT_COLOR,
    bg=PANEL_COLOR,
    activebackground=RED,
    activeforeground=TEXT_COLOR,
    relief="flat",
    command=root.destroy,
).pack(pady=(8, 0))

tk.Label(
    main_frame,
    textvariable=status_text,
    font=(FONT_FAMILY, int(FONTS.get("small", 16))),
    fg=TEXT_COLOR,
    bg=BG_COLOR,
).pack(pady=(25, 0))

root.mainloop()
