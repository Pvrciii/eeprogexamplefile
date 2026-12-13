"""Tkinter launcher menu for Ohm Dash.

Edit config.json to change the window, fonts, and colors. This file is also
structured as a simple Tkinter app that can be opened in PyUIBuilder.
"""

# json reads the game's configuration and saved score/review data.
import json
# ctypes registers the bundled font privately on Windows, without installing it system-wide.
import ctypes
# math calculates the rounded corners for the custom menu buttons.
import math
# subprocess starts the Pygame game as a separate process.
import subprocess
# sys gives this launcher the same Python interpreter when starting the game.
import sys
# tkinter builds the launcher window and its controls.
import tkinter as tk
# Path builds file paths relative to this script's folder.
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent  # Folder that contains gui.py and the game files.
CONFIG_FILE = BASE_DIR / "config.json"  # User-editable window, font, and color settings.
GAME_FILE = BASE_DIR / "main.py"  # Pygame game that the Start Game button launches.
HIGH_SCORE_FILE = BASE_DIR / "high_score.json"  # File where the game saves its high score.
MISSED_QUESTIONS_FILE = BASE_DIR / "last_missed.json"  # File where the game saves Learn Mode items.

# Fallback settings used when config.json is missing or omits a value.
DEFAULT_CONFIG = {
    "window": {"width": 800, "height": 600, "title": "Ohm Dash - EE Arcade Game"},  # Launcher dimensions and title.
    "fonts": {"family": "Bahnschrift", "title": 44, "large": 26, "medium": 20, "small": 16},  # Font family and sizes.
    "colors": {
        "background": [18, 24, 38], "panel": [30, 41, 64], "player": [0, 220, 140],  # Background, card, and green accent.
        "text_light": [240, 244, 250], "accent": [255, 200, 60], "danger": [235, 85, 85]  # Text, gold, and red colors.
    },
}


def load_config():
    """Read config.json and fill any omitted settings with defaults."""
    config = json.loads(json.dumps(DEFAULT_CONFIG))  # Copy defaults so updates do not change the original.
    try:
        with CONFIG_FILE.open("r", encoding="utf-8") as config_file:  # Open settings as UTF-8 text.
            supplied = json.load(config_file)  # Turn the JSON text into Python dictionaries.
        for section, values in supplied.items():  # Merge each supplied settings section into the defaults.
            if isinstance(values, dict) and isinstance(config.get(section), dict):
                config[section].update(values)  # Keep defaults for options that were not supplied.
    except (OSError, json.JSONDecodeError) as error:
        print(f"Could not read config.json; using defaults: {error}")  # Explain why fallback settings are used.
    return config  # Give the completed settings dictionary to the rest of this file.


CONFIG = load_config()  # Load settings once when the launcher starts.
WINDOW = CONFIG["window"]  # Shortcut to the window settings.
FONTS = CONFIG["fonts"]  # Shortcut to the font family and size settings.
COLORS = CONFIG["colors"]  # Shortcut to the RGB color settings.


def rgb_to_hex(rgb):
    """Convert an RGB list from config.json to a Tkinter color string."""
    try:
        channels = [max(0, min(255, int(channel))) for channel in rgb[:3]]  # Limit each channel to valid RGB values.
        if len(channels) == 3:
            return "#{:02X}{:02X}{:02X}".format(*channels)  # Tkinter expects colors in #RRGGBB format.
    except (TypeError, ValueError):
        pass  # Use the fallback below if the config value is not a valid RGB list.
    return "#121826"  # Default dark background color.


THEME = {name: rgb_to_hex(value) for name, value in COLORS.items()}  # Convert configured colors for Tkinter widgets.
BG_COLOR = THEME.get("background", "#121826")  # Window background color.
PANEL_COLOR = THEME.get("panel", "#1E2940")  # Background color for the menu card.
GREEN = THEME.get("player", "#00DC8C")  # Accent green used for Learn Mode and instructions.
TEXT_COLOR = THEME.get("text_light", "#F0F4FA")  # Main light text color.
GOLD = THEME.get("accent", "#FFC83C")  # Gold accent used for the title and Start Game button.
RED = THEME.get("danger", "#EB5555")  # Red hover color for the Exit button.
FONT_FAMILY = FONTS.get("family", "Race Sport")  # Font family used by the menu labels and buttons.
FONT_FILE = BASE_DIR / "assets" / "fonts" / "Race Sport.ttf"  # Bundled font file used when available.
if sys.platform == "win32" and FONT_FILE.is_file():
    try:
        add_private_font = ctypes.windll.gdi32.AddFontResourceExW  # Windows API for loading a font into this process.
        add_private_font.argtypes = [ctypes.c_wchar_p, ctypes.c_uint, ctypes.c_void_p]  # Describe the API arguments.
        add_private_font.restype = ctypes.c_int  # The API returns a number of fonts loaded.
        if add_private_font(str(FONT_FILE), 0x10, None):
            FONT_FAMILY = "Race Sport"  # Tell Tkinter to use the newly registered bundled font.
    except (AttributeError, OSError):
        pass  # Continue with the configured fallback font if Windows cannot register the font.

# Create and configure the main launcher window.
root = tk.Tk()
root.title(str(WINDOW.get("title", "Ohm Dash - EE Arcade Game")))  # Set the title-bar text.
root.geometry(f"{int(WINDOW.get('width', 800))}x{int(WINDOW.get('height', 600))}")  # Set the starting size.
root.configure(bg=BG_COLOR)  # Apply the configured window background.
root.minsize(500, 400)  # Prevent the window from shrinking until controls overlap.

game_process = None  # Holds the running game process, or None if no game was started.
status_text = tk.StringVar(value="Catch the right EE answer in the falling lanes!")  # Text shown at the bottom of the menu.
high_score_text = tk.StringVar(value="High Score: 0")  # Text variable updated with the saved high score.


def load_high_score():
    try:
        with HIGH_SCORE_FILE.open("r", encoding="utf-8") as score_file:  # Open the saved score file.
            return int(json.load(score_file).get("high_score", 0))  # Return its number, or 0 if the key is missing.
    except (OSError, TypeError, ValueError, json.JSONDecodeError):
        return 0  # Treat a missing or invalid score file as a score of zero.


def load_missed_questions():
    try:
        with MISSED_QUESTIONS_FILE.open("r", encoding="utf-8") as missed_file:  # Open the saved review file.
            data = json.load(missed_file)  # Convert its JSON array into Python question dictionaries.
        return data if isinstance(data, list) else []  # Only return a list; otherwise use an empty review list.
    except (OSError, json.JSONDecodeError):
        return []  # Missing or invalid review data means there are no saved questions.


high_score_text.set(f"High Score: {load_high_score()}")  # Display the saved score as soon as the menu opens.


def show_learn_mode():
    """Show the questions missed in the most recently completed game."""
    learn_window = tk.Toplevel(root)  # Create a second window without closing the main menu.
    learn_window.title("Ohm Dash - Learn Mode")  # Name the review window.
    learn_window.geometry("650x480")  # Choose a readable starting size for the review text.
    learn_window.configure(bg=BG_COLOR)  # Match the launcher background color.

    # Heading that identifies this window as the missed-question review.
    tk.Label(
        learn_window,
        text="LEARN MODE - MISSED QUESTIONS",  # Heading shown at the top of the review window.
        font=(FONT_FAMILY, int(FONTS.get("large", 26)), "bold"),  # Use the configured large bold font.
        fg=GOLD,  # Draw the heading in the gold accent color.
        bg=BG_COLOR,  # Keep the heading background consistent with the window.
    ).pack(pady=(22, 12))  # Add the heading and leave vertical spacing around it.

    # Text box where each missed prompt, answer, and explanation is displayed.
    text_area = tk.Text(
        learn_window,
        wrap="word",  # Wrap long question text at word boundaries.
        font=(FONT_FAMILY, int(FONTS.get("medium", 20))),  # Use the configured body text size.
        fg=TEXT_COLOR,  # Set the review text color.
        bg=PANEL_COLOR,  # Set the text box's dark panel background.
        padx=16,  # Add horizontal space inside the text box.
        pady=12,  # Add vertical space inside the text box.
        relief="flat",  # Remove the default sunken text-box border.
    )
    text_area.pack(expand=True, fill="both", padx=24, pady=12)  # Let the box grow with the review window.

    missed = load_missed_questions()  # Read the questions saved by the last game run.
    if not missed:
        text_area.insert("end", "No missed questions saved yet. Finish a game to review the questions you missed.")  # Empty-state message.
    else:
        for index, item in enumerate(missed, start=1):  # Number each review item starting at 1.
            text_area.insert("end", f"{index}. {item.get('prompt', 'Question unavailable')}\n")  # Add its prompt.
            text_area.insert("end", f"Answer: {item.get('answer', 'Unavailable')}\n")  # Add its correct answer.
            text_area.insert("end", f"Explanation: {item.get('explanation', 'No explanation available.')}\n\n")  # Add why it is correct.
    text_area.configure(state="disabled")  # Make the review read-only after it is filled.


def start_game():
    """Launch the existing Pygame game and return to this menu when it closes."""
    global game_process  # This function updates the process variable defined above.
    if game_process is not None and game_process.poll() is None:
        return  # Do not launch a second copy while one is already running.
    if not GAME_FILE.is_file():
        status_text.set("Could not find main.py in the game folder.")  # Show a useful error in the menu.
        return  # Stop because there is no game file to launch.
    try:
        game_process = subprocess.Popen(
            [sys.executable, str(GAME_FILE), "--start-game"],  # Use this Python and ask the game to skip its own intro.
            cwd=str(BASE_DIR),  # Run from the game folder so relative asset paths work.
        )
        root.withdraw()  # Hide the launcher while the Pygame window is open.
        check_game_finished()  # Begin checking until the Pygame process exits.
    except OSError as error:
        status_text.set(f"Could not start the game: {error}")  # Display startup errors instead of crashing the menu.


def check_game_finished():
    if game_process is not None and game_process.poll() is None:
        root.after(250, check_game_finished)  # Check again in 250 ms without freezing Tkinter.
    else:
        root.deiconify()  # Show the launcher again now that the game has exited.
        root.lift()  # Bring the launcher in front of other windows.
        high_score_text.set(f"High Score: {load_high_score()}")  # Refresh the score in case the game changed it.
        status_text.set("Game closed. Ready for another round?")  # Tell the player the menu is ready again.


def make_label(parent, text, size, color, bold=False):
    """Create a label that inherits the background color of its parent widget."""
    return tk.Label(
        parent,
        text=text,  # Words shown by this label.
        font=(FONT_FAMILY, size, "bold" if bold else "normal"),  # Font family, size, and weight.
        fg=color,  # Text color.
        bg=parent.cget("bg"),  # Match the label background to its container.
    )


def make_rounded_button(parent, text, font, text_color, color, hover_color, command, width=220, height=52):
    """Create a rounded, keyboard-focusable button using a Tkinter canvas."""
    # A Canvas lets us draw the rounded shape that a standard Tkinter Button cannot provide.
    canvas = tk.Canvas(
        parent,
        width=width,  # Button drawing area width.
        height=height,  # Button drawing area height.
        bg=parent.cget("bg"),  # Canvas outside the button uses the parent's background.
        highlightthickness=0,  # Remove Tkinter's default focus border around the canvas.
        bd=0,  # Remove the canvas's default border.
        cursor="hand2",  # Show a hand cursor to indicate that it can be clicked.
        takefocus=True,  # Include this custom button in keyboard focus navigation.
    )
    radius = min(16, height // 2)  # Keep the corner radius within the button's height.
    points = []  # Canvas polygon coordinates used to draw the rounded rectangle.
    for center_x, center_y, start_angle in (
        (radius, radius, 180),
        (width - radius, radius, 270),
        (width - radius, height - radius, 0),
        (radius, height - radius, 90),
    ):
        for step in range(7):  # Sample points along each rounded corner.
            angle = start_angle + step * 15  # Move 15 degrees around the corner each step.
            radians = angle * math.pi / 180  # Convert the angle to radians for sine and cosine.
            points.extend((center_x + radius * math.cos(radians),
                           center_y + radius * math.sin(radians)))

    shape = canvas.create_polygon(*points, fill=color, outline="")  # Draw the rounded button background.
    label = canvas.create_text(
        width // 2,  # Center the button label horizontally.
        height // 2,  # Center the button label vertically.
        text=text,  # Label displayed on the button.
        font=font,  # Font family, size, and weight for the label.
        fill=text_color,  # Label color.
    )

    def set_color(new_color):
        canvas.itemconfigure(shape, fill=new_color)  # Change the button background for hover feedback.

    def on_click(_event=None):
        command()  # Run the action provided when this button was created.

    canvas.bind("<Button-1>", on_click)  # Run the action when the user left-clicks the canvas.
    canvas.bind("<Enter>", lambda _event: set_color(hover_color))  # Highlight it when the pointer enters.
    canvas.bind("<Leave>", lambda _event: set_color(color))  # Restore its normal color when the pointer leaves.
    canvas.bind("<Return>", on_click)  # Allow Enter to activate it when focused.
    canvas.bind("<space>", on_click)  # Allow Space to activate it when focused.
    return canvas  # Return the finished widget so the caller can place it in the layout.


main_frame = tk.Frame(root, bg=BG_COLOR)  # Main container for the launcher controls.
main_frame.pack(expand=True, fill="both", padx=30, pady=25)  # Center the container and let it fill the window.

make_label(main_frame, "OHM DASH", int(FONTS.get("title", 44)), GOLD, bold=True).pack(pady=(45, 18))  # Game title.
make_label(
    main_frame,
    "Catch the right EE answer in the falling lanes!",
    int(FONTS.get("medium", 20)),
    TEXT_COLOR,
).pack(pady=8)  # Short description of the game.
make_label(
    main_frame,
    "Move: LEFT / RIGHT or A / D",
    int(FONTS.get("medium", 20)),
    GREEN,
).pack(pady=(8, 28))  # Show the movement keys below the description.

menu_panel = tk.Frame(main_frame, bg=PANEL_COLOR, padx=35, pady=28)  # Card that groups the main actions.
menu_panel.pack(pady=8)  # Add vertical space around the card.

# Prompt above the buttons.
tk.Label(
    menu_panel,
        text="Ready to play?",  # Short prompt above the menu actions.
        font=(FONT_FAMILY, int(FONTS.get("large", 26)), "bold"),  # Configured large bold font.
        fg=TEXT_COLOR,  # Light text color.
        bg=PANEL_COLOR,  # Match the surrounding menu card.
).pack(pady=(0, 18))  # Leave space between the prompt and high score.

# High score that updates after the game process closes.
tk.Label(
    menu_panel,
    textvariable=high_score_text,
    font=(FONT_FAMILY, int(FONTS.get("medium", 20)), "bold"),  # Medium bold font for the score.
    fg=GOLD,  # Highlight the score in gold.
    bg=PANEL_COLOR,  # Match the surrounding menu card.
).pack(pady=(0, 14))  # Leave space between the score and Start Game.

# Start Game hides this menu and opens the Pygame game.
make_rounded_button(
    menu_panel,
    "Start Game",
    (FONT_FAMILY, int(FONTS.get("large", 26)), "bold"),
    BG_COLOR,
    GOLD,
    GREEN,
    start_game,
    width=250,
    height=58,
).pack(pady=8)  # Place the Start Game button in the panel.

# Learn Mode opens a window with answers and explanations from the latest run.
make_rounded_button(
    menu_panel,
    "Learn Mode",
    (FONT_FAMILY, int(FONTS.get("medium", 20))),
    BG_COLOR,
    GREEN,
    GOLD,
    show_learn_mode,
    width=220,
    height=50,
).pack(pady=8)  # Place the Learn Mode button below Start Game.

# Exit closes the Tkinter launcher.
make_rounded_button(
    menu_panel,
    "Exit",
    (FONT_FAMILY, int(FONTS.get("medium", 20))),
    TEXT_COLOR,
    PANEL_COLOR,
    RED,
    root.destroy,
    width=150,
    height=48,
).pack(pady=(8, 0))  # Place the Exit button last in the panel.

# Status line for startup errors and game-exit messages.
tk.Label(
    main_frame,
    textvariable=status_text,
    font=(FONT_FAMILY, int(FONTS.get("small", 16))),  # Small font for status and error messages.
    fg=TEXT_COLOR,  # Use the normal light text color.
    bg=BG_COLOR,  # Match the main window background.
).pack(pady=(25, 0))  # Keep the status message below the menu panel.

root.mainloop()  # Start Tkinter's event loop so the window responds to input.
