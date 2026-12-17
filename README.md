# Ohm Dash

**Course:** EE Programming 1  
**Project:** Ohm Dash  
**Group:** Group 2  
**Members:** 
- CLEOFE, CHRISTIAN JOSH (Documentation lead, reporter)
- CLAVECILLAS, JHONIEL (Lead Programmer, reporter, video editor)
- DIAZ, JOSEPH IRA D (Project Leader, reporter, ppt maker)
- DICEN, EVANGELINE (programmer, reporter)
- ESPANO, ANDEL JAY(programmer, reporter)
- JERAO, ALLIAH FAITH(programmer, reporter)
- MARAVILLA, MARWIN (tester/verifier, reporter)

## Description

Ohm Dash is an educational arcade game for practicing electrical engineering concepts. Players move a probe between three lanes to catch the falling answer that matches each question, with questions covering topics such as Ohm's law, power, series resistance, and resistor color codes.

## Requirements

- **Python:** [Add the Python version used by your class or project.]
- **Pygame:** Required for the game window and graphics.
- **Pillow:** Optional; required to animate GIF backgrounds. Without Pillow, GIF support may be limited to a still frame.
- **Tkinter:** Used by the launcher in `ohm_dash/gui.py`. It is included with many Python installations; verify it is available with `py -m tkinter` on Windows.

Install the game and optional animated GIF dependency:

```bash
py -m pip install pygame pillow
```

If your system uses `python` instead of the Windows `py` launcher, replace `py` with `python` in the commands below.

## How to Run

1. Download or clone this project and open a terminal in the project folder.
2. Install the dependencies using the command above.
3. Start the Tkinter launcher:

   ```bash
   py ohm_dash/gui.py
   ```

4. Select **Start Game**. The launcher hides while the Pygame game is open and returns after the game closes.

To start the Pygame game directly without the Tkinter launcher:

```bash
py ohm_dash/main.py
```

Use **Left/Right** or **A/D** to change lanes. Press **Space** or **Enter** to start or replay. After a game ends, press **L** to toggle Learn Mode and review missed questions.

## Features

- **Minimum features:** Three-lane gameplay, randomized multiple-choice electrical engineering questions, score and lives tracking, increasing levels, saved high score, and a Learn Mode review of missed questions.
- **Graphical customization:** `ohm_dash/config.json` controls window size, frame rate, title, font sizes, and colors. It can also point to a background image or GIF. Background paths are relative to the `ohm_dash` folder unless absolute. Supported fit modes are `cover`, `contain`, and `stretch`.
- **Tkinter launcher:** `ohm_dash/gui.py` reads the same JSON configuration, displays the saved high score, provides a Learn Mode window, and launches the Pygame game. The game saves missed-question details to `ohm_dash/last_missed.json` when a run ends.
- **Assets:** Place media files in `ohm_dash/assets/` and set the corresponding path in `config.json`.
- **Extensions:** [Add any planned or completed extensions here.]

## Formulas Used

The supplied question data includes these relationships:

| Formula | Variables and units | Use in the game |
| --- | --- | --- |
| `V = I × R`, `I = V / R`, `R = V / I` | `V`: voltage (volts, V); `I`: current (amperes, A); `R`: resistance (ohms, Ω) | Solve for voltage, current, or resistance. |
| `P = V × I` | `P`: power (watts, W); `V`: voltage (V); `I`: current (A) | Calculate electrical power. |
| `R_total = R₁ + R₂ + …` | Each resistance is in ohms (Ω). | Calculate total resistance for series resistors. |
| `R = (10d₁ + d₂) × 10ᵐ` | `d₁`, `d₂`: first two resistor color digits; `m`: multiplier exponent; `R`: resistance (Ω) | Decode the two significant bands and multiplier in a resistor color code. |

**Formula sources:** [Add the textbook, course notes, or authoritative references used, with page/section details. The current question data contains example explanations but does not identify its original sources.]

## Sample Run

Example question from the supplied data:

```text
Input: V = 12 V, R = 4 Ω. What is current I?
Choices: 3 A, 48 A, 0.33 A
Correct choice: 3 A
Explanation: I = V / R = 12 / 4 = 3 A
```

In gameplay, answer choices fall in separate lanes. Catching the correct answer awards `100 × current level` points. Missing the correct answer or catching a wrong answer costs one life. [Add a screenshot of the game and/or a recorded score sequence here if required.]

## Testing

- **Automated tests:** [Add test command, such as `py -m pytest`, if a test suite is added.]
- **Current status:** No test suite or test results are documented in the project files yet. [Run and summarize the checks required by your course before submission.]

## Limitations

- The game currently uses the questions in `ohm_dash/data/ee_questions.json`; question coverage depends on that file.
- Video backgrounds are not implemented. Background support is for image files and GIFs.
- Tkinter provides a separate launcher window; the Pygame game runs in its own window.
- [Add known gameplay, platform, accessibility, or content limitations.]

## References and AI Use Declaration

### References

- [Author or organization]. ([Year]). *[Title of textbook, course notes, or webpage]*. [Publisher or website]. [URL, if applicable]
- [Add any other sources used for formulas, question content, artwork, or code.]

### AI use

- OpenAI. ([Year]). *ChatGPT (Codex)* [AI coding assistant]. Used in this project to assist with the configurable graphics setup, Tkinter launcher, and README draft. [Confirm this description and add any other AI tools, prompts, or uses required by your course's disclosure rules.]
