# Beginner Guide to main.py

This guide explains the code in this folder's main.py. It is written for a beginner preparing to describe the program in a presentation. It covers what the important statements do, where they are used, and what the player sees or what files they change.

## How to run it

Open a terminal in the ohm_dash folder, the folder that contains main.py, and run:

    python main.py

The Python interpreter reads main.py from top to bottom and starts the game. Pygame must be installed. The question bank is in data/ee_questions.json. The saved high score is read from or written to high_score.json. The program builds those paths relative to main.py, so it can find them even if launched from another current directory.

## Game flow

1. Pygame initializes a window, fonts, and a clock.
2. main() loads questions and the saved high score, then starts in the START state.
3. Space or Enter starts a run. The game selects a question, shuffles its choices, and makes three answer cards.
4. The cards fall through three lanes. Left/Right or A/D moves the player between lanes.
5. Catching the correct answer awards 100 times the current level. A wrong catch or missing the correct card costs one life.
6. The level increases once per 300 points. Answer cards move faster at higher levels.
7. When lives reach zero, the game saves a new high score if the run beat the old record, then shows GAME_OVER. Space/Enter replays; L shows or hides the missed-question review.

## Important variables

| Variable | Meaning | Effect on the game |
|---|---|---|
| WIDTH, HEIGHT | Window width and height in pixels: 800 by 600. | Set the size and coordinate space used for drawing. |
| FPS | Target frames per second, set to 60. | Controls how often the loop updates and draws. |
| BASE_DIR | Folder path containing this main.py. | Used to locate the question and score files. |
| QUESTIONS_FILE | Path to the question JSON file. | Determines which prompts and answers can appear. |
| HIGH_SCORE_FILE | Path to the saved score JSON file. | Stores the best score between runs. |
| screen | Pygame surface representing the game window. | All visible text and shapes are drawn here. |
| clock | Pygame clock object. | Limits the frame rate and measures elapsed time. |
| FONT_TITLE, FONT_LG, FONT_MD, FONT_SM | Font objects in decreasing sizes. | Control the size and weight of headings, prompts, scores, and labels. |
| BG_COLOR, PLAYER_COLOR, TEXT_LIGHT, etc. | RGB color tuples. | Set the visible colors of backgrounds, cards, player, and text. |
| LANES | Three x-coordinate positions for lane centers. | Set the horizontal positions of answer cards and the player. |
| state | START, PLAYING, or GAME_OVER. | Selects which screen is drawn and which keyboard controls apply. |
| player_lane | Player lane index: 0 left, 1 middle, 2 right. | Controls the player's horizontal location. |
| score | Points earned in the current run. | Shown on screen and used to calculate level. |
| high_score | Best score loaded from file or achieved this run. | Shown in the HUD and saved when improved. |
| lives | Mistakes remaining, starting at 3. | When it reaches zero, state changes to GAME_OVER. |
| level | Current difficulty level, starting at 1. | Affects question eligibility, points, and falling speed. |
| recent_ids | IDs of up to five recently selected questions. | Helps prevent immediate question repetition. |
| missed_items | Question dictionaries missed during this run. | Used to show explanations in Learn Mode. |
| current_q | Dictionary for the active question. | Supplies the prompt, choices, correct answer, and explanation. |
| cards | List of answer-card dictionaries for the active question. | Holds each card's lane, x/y position, size, text, correctness, and speed. |
| dt | Time since the previous frame, in seconds. | Keeps card movement and timers consistent even when frame rate varies. |
| feedback_text, feedback_timer | Temporary result message and its remaining time. | Display Correct, Wrong, Missed, or Level Up messages. |

## Functions in main.py

### load_questions()

Opens QUESTIONS_FILE and calls json.load. It returns a Python list. Each list item is a question dictionary with keys such as id, level, prompt, choices, answer, and explanation. The result feeds question selection and card creation.

### load_high_score()

Checks whether HIGH_SCORE_FILE exists. If present, it reads its JSON and converts high_score to an integer. It returns zero if the file is absent, malformed, or unreadable so the game can still start.

### save_high_score(score)

Receives a score number and writes it to HIGH_SCORE_FILE as a JSON object. It is called only when the current score is greater than the previously loaded high score. Its effect is that future game runs can display the new record.

### pick_question(questions, level, recent_ids)

Receives the full list of questions, the current level, and a list of recently used IDs. It creates a pool of questions whose required level is available and whose IDs are not recent. If that pool is empty, it permits repeats; if needed, it falls back to all questions. random.choice selects one dictionary. The function adds its ID to recent_ids, keeps that list to five IDs, and returns the chosen dictionary.

### spawn_wave(question, level)

Receives one question and the current level. It copies and shuffles the answer choices, then builds one card dictionary per lane. Each dictionary contains lane, x, y, w, h, text, is_correct, and speed. The returned list determines what cards appear and how they fall. Speed is 115 + (level - 1) * 45 pixels per second.

### draw_centered_text(surface, text, font, color, center_x, y)

Receives a destination surface, a string, a font, an RGB color, and the center coordinates. font.render creates an image from the text; get_rect positions its center; blit draws it. The returned rectangle describes the drawn text's bounds.

### main() and start_new_game()

main() owns the run variables and contains the game loop. The nested start_new_game() resets run-specific variables, picks the first question, and creates its answer cards. The nonlocal statements allow the nested function to update variables belonging to main() instead of creating new local copies.

## Python and Pygame commands used

| Command or syntax | Location | Meaning and effect |
|---|---|---|
| import json, import random, from pathlib import Path, import pygame | Top of main.py. | Loads libraries so the program can read JSON, choose random items, locate files, and create the game. |
| pygame.init() | Setup section. | Initializes Pygame display, font, input, and timing subsystems. It prepares the program to open a window. |
| Path(__file__).resolve().parent | File-path setup. | Finds the folder containing this file. The data paths are built from this location. |
| pygame.display.set_mode((WIDTH, HEIGHT)) | Setup section. | Creates the game window and returns the screen surface. |
| pygame.display.set_caption(...) | Setup section. | Sets the text shown in the window's title bar. |
| pygame.time.Clock() and clock.tick(FPS) | Setup and main loop. | Creates a timer. tick limits the loop to the target frame rate and returns elapsed milliseconds. |
| pygame.font.SysFont(...) | Font setup. | Creates a font object used to render visible text. The number is the font size in pixels. |
| open(path, mode, encoding=...) | File helper functions. | Opens a file. Mode r means read; mode w means write and replace old contents. with automatically closes the file afterward. |
| json.load(file) | load_questions and load_high_score. | Reads JSON text and converts it to Python dictionaries, lists, and numbers. |
| json.dump(data, file, indent=2) | save_high_score. | Converts Python data to JSON and writes it to a file. indent=2 makes the saved file easier to read. |
| random.shuffle(list) | spawn_wave. | Randomizes the order of answer choices, so the correct answer can appear in a different lane. |
| random.choice(list) | pick_question. | Selects and returns one random question from the eligible pool. |
| def name(parameters): | Function definitions. | Defines reusable code. Parameters are inputs that the caller provides. Indented statements are the function body. |
| return value | Helper functions. | Stops the function and sends a result back to the caller. Examples are the question list and selected question. |
| if, elif, else | Input handling, game rules, and screen drawing. | Chooses which indented code runs based on a condition. This creates decisions such as correct versus wrong and start versus play. |
| for item in list: | Event processing, card updates, and drawing. | Repeats its indented block once for each item in the list. |
| while running: | Main game loop. | Repeats the game until the close event changes running to False. |
| // | Lane and level calculations. | Integer division drops the fractional part. score // 300 is 0 below 300 points, 1 from 300 to 599, 2 from 600 to 899, and so on. |
| f-string, such as f"Score: {score}" | Feedback and screen text. | Inserts the current value of a variable into a string shown to the player. |
| list.append(value), list.pop(0) | Question history, cards, and missed questions. | append adds a value at the end; pop(0) removes the first, oldest value. |
| pygame.event.get() | Input part of the loop. | Retrieves queued events such as key presses and the window-close action. |
| pygame.Rect(...) | Player/card setup and collision checks. | Creates a rectangle from position, width, and height. The game uses it for drawing and overlap detection. |
| rect.colliderect(other_rect) | Card collision rule. | Returns True if two rectangles overlap. This tells the game that the player caught a card. |
| pygame.draw.line(...) and pygame.draw.rect(...) | Drawing part of the loop. | Draws lane dividers, cards, and the player onto screen. |
| font.render(text, True, color) | draw_centered_text and HUD drawing. | Converts text into a drawable image. True enables smoother text edges. |
| surface.blit(image, position) | Text and HUD drawing. | Copies an image onto screen at a location so it appears in the frame. |
| pygame.display.flip() | End of each loop. | Presents the finished frame in the window. Without it, newly drawn objects may not become visible. |
| pygame.quit() | After the loop ends. | Releases Pygame resources when the player closes the game. |

## Main loop explained by processing phase

### Input phase

The event loop reads all events waiting in Pygame's queue. A QUIT event means the player closed the window, so running becomes False. A KEYDOWN event means a key was pressed. The state variable determines what each key does: Space/Enter starts or replays; Left/Right or A/D changes lanes while playing; L toggles Learn Mode after a run.

### Update phase

dt is the elapsed time in seconds. clock.tick returns milliseconds, so the code divides by 1000. The min function caps dt at 0.05 seconds so a long pause cannot make cards jump a large distance.

The level formula is 1 + (score // 300), so each 300 points raises the level. feedback_timer loses dt every frame and clears feedback_text when it reaches zero.

For every card, card y increases by speed multiplied by dt, moving it downward. pygame.Rect builds a card collision area. colliderect checks whether that area touches the player's rectangle. Catching a correct card adds 100 times level to score. Catching a wrong card, or allowing the correct card to fall past the bottom, removes a life and adds current_q to missed_items. Once lives are zero, state becomes GAME_OVER. Otherwise a finished wave causes pick_question and spawn_wave to prepare the next prompt and cards.

### Draw phase

screen.fill first paints over the previous frame. The state if/elif section then draws only the current screen. START draws the title and controls; PLAYING draws lanes, score HUD, prompt, cards, and player; GAME_OVER draws final results and replay or review text. pygame.display.flip then displays this completed frame.

## How code edits change what people see

- Changing prompts or choices in data/ee_questions.json changes the questions and falling answer cards.
- Changing WIDTH or HEIGHT changes the window size and the coordinate space for drawing.
- Changing color tuples changes backgrounds, text, cards, or player colors.
- Changing values in LANES moves the three answer columns.
- Changing the speed formula in spawn_wave changes how quickly cards fall.
- Changing score += 100 * level changes points for a correct catch.
- Changing lives = 3 or the lives -= 1 rules changes how many mistakes are allowed.
- Changing coordinates in draw_centered_text or pygame.Rect moves text or shapes on screen.
- high_score.json changes only when the run beats the saved high score.

For a presentation, explain each function with three points: what inputs it receives, what processing it performs, and what result or visible change it produces. For example: pick_question receives the question list, current level, and recent IDs; filters questions; randomly chooses one; and returns its dictionary for the next wave.
