# json reads and writes question and high-score data in JSON files.
import json
# random shuffles answer choices and selects the next question.
import random
# Path builds file locations relative to this Python file.
from pathlib import Path
# pygame creates the game window, draws the game, and reads player input.
import pygame

# --- Game setup and file locations ---
pygame.init()  # Initialize Pygame's display, font, input, and timing systems.
WIDTH, HEIGHT = 800, 600  # Pixel dimensions of the game window.
FPS = 60  # Target number of game-loop updates per second.

BASE_DIR = Path(__file__).resolve().parent  # Folder containing this main.py file.
QUESTIONS_FILE = BASE_DIR / "data" / "ee_questions.json"  # Location of the question bank.
HIGH_SCORE_FILE = BASE_DIR / "high_score.json"  # Location where the best score is saved.

screen = pygame.display.set_mode((WIDTH, HEIGHT))  # Create the window surface that the game draws on.
pygame.display.set_caption("Ohm Dash - EE Arcade Game")  # Set the window title-bar text.
clock = pygame.time.Clock()  # Clock used to limit FPS and measure elapsed time.

FONT_TITLE = pygame.font.SysFont("arial", 44, bold=True)  # Large font for screen headings.
FONT_LG = pygame.font.SysFont("arial", 26, bold=True)  # Large font for questions and main prompts.
FONT_MD = pygame.font.SysFont("arial", 20)  # Medium font for scores and answer cards.
FONT_SM = pygame.font.SysFont("arial", 16)  # Small font for feedback and labels.

# RGB color constants: each tuple stores red, green, and blue values from 0 to 255.
BG_COLOR = (18, 24, 38)  # Dark background color.
LANE_LINE = (42, 56, 82)  # Color of the vertical lane separators.
PANEL_COLOR = (30, 41, 64)  # Background color for the top HUD panel.
PLAYER_COLOR = (0, 220, 140)  # Green color used for the player and correct feedback.
CARD_COLOR = (245, 248, 255)  # Light background color for falling answer cards.
TEXT_DARK = (20, 25, 35)  # Dark text printed on light answer cards.
TEXT_LIGHT = (240, 244, 250)  # Light text printed on dark backgrounds.
ACCENT_GOLD = (255, 200, 60)  # Gold accent color for highlighted information.
DANGER_RED = (235, 85, 85)  # Red color used for warnings and low lives.

LANES = [WIDTH // 6, WIDTH // 2, (WIDTH * 5) // 6]  # Horizontal center of each of the three answer lanes.


def load_questions():
    """Load every quiz question from the JSON question bank.

    The result is a Python list. Each item in that list is a dictionary with
    fields such as id, level, prompt, choices, answer, and explanation.
    """
    with open(QUESTIONS_FILE, "r", encoding="utf-8") as f:  # Open the question file for reading as UTF-8.
        return json.load(f)  # Parse the JSON array into a list of Python dictionaries.


def load_high_score():
    """Return the best score saved from an earlier run.

    The function returns an integer. A missing, unreadable, or invalid file is
    treated as a score of zero so it does not prevent the game from starting.
    """
    if not HIGH_SCORE_FILE.exists():  # Check whether a high-score file exists yet.
        return 0  # No saved score means the starting high score is zero.
    try:
        with open(HIGH_SCORE_FILE, "r", encoding="utf-8") as f:  # Open the saved score file.
            data = json.load(f)  # Parse its JSON object into a dictionary.
            return int(data.get("high_score", 0))  # Return the score as an integer; default to zero if absent.
    except (ValueError, OSError):
        return 0  # Use zero if the file is unreadable or the score is not a valid number.


def save_high_score(score):
    """Save score as the new high score in high_score.json.

    score is the integer value the game wants to keep for future runs. This
    function writes a JSON object to disk and does not return a value.
    """
    with open(HIGH_SCORE_FILE, "w", encoding="utf-8") as f:  # Open the file for writing, replacing its old contents.
        json.dump({"high_score": score}, f, indent=2)  # Save the score under the high_score key in readable JSON.


def pick_question(questions, level, recent_ids):
    """Choose and return one random question that is available at the current level.

    questions is the full question list; level is the player's current
    difficulty; recent_ids is a list of IDs to avoid repeating. The selected
    question's ID is added to recent_ids, which is kept to the last five IDs.
    """
    # pool contains eligible questions that were not used in the recent question history.
    pool = [q for q in questions if q.get("level", 1) <= level and q["id"] not in recent_ids]
    if not pool:
        # If all eligible questions were used recently, allow them again; fall back to all questions if needed.
        pool = [q for q in questions if q.get("level", 1) <= level] or questions
    chosen = random.choice(pool)  # Pick one eligible question at random.
    recent_ids.append(chosen["id"])  # Add its ID so it is not selected again immediately.
    if len(recent_ids) > 5:
        recent_ids.pop(0)  # Keep only the five most recently selected question IDs.
    return chosen  # Give the selected question dictionary back to the caller.


def spawn_wave(question, level):
    """Build and return the falling answer cards for one question.

    question supplies the three answer choices and correct answer. level sets
    their falling speed. Each returned card dictionary stores its lane and
    position, dimensions, displayed text, correctness flag, and speed.
    """
    choices = question["choices"][:]  # Copy choices so shuffling does not modify the question bank.
    random.shuffle(choices)  # Randomize which lane each answer appears in.
    speed = 115 + (level - 1) * 45  # Increase falling speed by 45 pixels/second per level.
    cards = []  # List of dictionaries that store each falling card's state.
    for lane_idx, choice_text in enumerate(choices[:3]):  # Pair up to three choices with the three lanes.
        cards.append({
            "lane": lane_idx,  # Zero-based lane number where this answer falls.
            "x": LANES[lane_idx],  # Horizontal center of this lane in pixels.
            "y": 150.0,  # Starting vertical position of the card in pixels.
            "w": 170,  # Card width in pixels.
            "h": 52,  # Card height in pixels.
            "text": choice_text,  # Answer text drawn on this card.
            "is_correct": choice_text == question["answer"],  # True only for the correct answer.
            "speed": speed,  # Vertical movement speed in pixels per second.
        })
    return cards  # Return the new wave of falling answer cards.


def draw_centered_text(surface, text, font, color, center_x, y):
    """Render text, center it on the requested point, draw it, and return its bounds.

    surface is the destination (usually the game window); text is the string to
    show; font controls typeface and size; color is an RGB tuple; center_x and y
    are the pixel coordinates of the text's center. Returning rect can help
    other code check where the rendered text sits.
    """
    img = font.render(text, True, color)  # Render the string as an image using the chosen font and color.
    rect = img.get_rect(center=(center_x, y))  # Position the image so its center matches the requested point.
    surface.blit(img, rect)  # Copy the rendered text onto the destination surface.
    return rect  # Return the text bounds in case the caller needs them.


def main():
    """Set up a run and repeatedly process input, game rules, and drawing.

    The loop continues until the window-close event sets running to False.
    Variables created here hold the current run's score, lives, level,
    question, cards, screen state, feedback, and Learn Mode data.
    """
    questions = load_questions()  # All question dictionaries loaded from the JSON bank.
    high_score = load_high_score()  # Best score loaded from the previous game session.

    # These are the main changing values for one play session (also called game state).
    state = "START"  # Current screen: START, PLAYING, or GAME_OVER.
    player_lane = 1  # Player's current lane index; 0 is left, 1 middle, and 2 right.
    score = 0  # Points earned during this run.
    lives = 3  # Number of mistakes the player can make before game over.
    level = 1  # Difficulty level, which controls question eligibility and card speed.
    recent_ids = []  # IDs of the last five selected questions, used to avoid repeats.
    missed_items = []  # Full question dictionaries missed during this run for review mode.
    learn_mode_view = False  # Whether the game-over screen is showing review notes.
    feedback_text = ""  # Temporary message such as Correct!, Wrong!, or LEVEL UP.
    feedback_timer = 0.0  # Seconds remaining before the feedback message is cleared.

    current_q = None  # Question currently displayed above the falling choices.
    cards = []  # Answer cards currently falling through the lanes.

    def start_new_game():
        """Reset run-specific values, then create the first question and answer wave."""
        # nonlocal lets this nested function reset variables created inside main().
        nonlocal player_lane, score, lives, level, recent_ids, missed_items
        nonlocal learn_mode_view, feedback_text, feedback_timer, current_q, cards
        player_lane = 1  # Start the player in the middle lane.
        score = 0  # Reset the run's score.
        lives = 3  # Give the player three lives again.
        level = 1  # Start at the first difficulty level.
        recent_ids = []  # Clear question history for a fresh run.
        missed_items = []  # Clear review items from the previous run.
        learn_mode_view = False  # Show the normal game-over view if this run ends.
        feedback_text = ""  # Remove any message from the previous run.
        feedback_timer = 0.0  # Reset the message countdown.
        current_q = pick_question(questions, level, recent_ids)  # Select the first question.
        cards = spawn_wave(current_q, level)  # Create its three falling answer cards.

    running = True  # Main-loop switch; set False when the user closes the window.
    while running:
        dt = min(clock.tick(FPS) / 1000.0, 0.05)  # Elapsed seconds since last frame, capped to avoid large jumps.

        for event in pygame.event.get():  # Process keyboard and window events queued since the last frame.
            if event.type == pygame.QUIT:
                running = False  # Stop the main loop when the window's close button is clicked.

            if event.type == pygame.KEYDOWN:
                if state == "START":
                    if event.key in (pygame.K_SPACE, pygame.K_RETURN):
                        start_new_game()  # Initialize all run values and create the first question.
                        state = "PLAYING"  # Switch from the title screen to gameplay.

                elif state == "PLAYING":
                    if event.key in (pygame.K_LEFT, pygame.K_a):
                        player_lane = max(0, player_lane - 1)  # Move left but stop at lane 0.
                    elif event.key in (pygame.K_RIGHT, pygame.K_d):
                        player_lane = min(2, player_lane + 1)  # Move right but stop at lane 2.

                elif state == "GAME_OVER":
                    if event.key in (pygame.K_SPACE, pygame.K_RETURN):
                        start_new_game()  # Reset the run when the player chooses to replay.
                        state = "PLAYING"  # Return to the active game screen.
                    elif event.key == pygame.K_l:
                        learn_mode_view = not learn_mode_view  # Toggle the missed-question review screen.

        # --- Update: apply the rules that change game values during an active run ---
        if state == "PLAYING":  # Do not move cards or change the score on the title or game-over screen.
            new_level = 1 + (score // 300)  # Each full 300 points adds one level: 0-299 => 1, 300-599 => 2, etc.
            if new_level > level:  # Detect the frame when the score first reaches the next level.
                level = new_level  # Store the new difficulty level for future questions and cards.
                feedback_text = f"LEVEL UP! Now Level {level}"  # Prepare text that the draw section will show.
                feedback_timer = 1.5  # Keep the level-up message visible for one and a half seconds.

            if feedback_timer > 0:  # Only count down when there is a temporary message to display.
                feedback_timer = max(0.0, feedback_timer - dt)  # Subtract elapsed seconds; max prevents negative time.
                if feedback_timer == 0:  # The message duration has finished.
                    feedback_text = ""  # Empty text tells the draw section not to show feedback.

            player_y = HEIGHT - 75  # Place the player's vertical center 75 pixels above the bottom of the window.
            player_rect = pygame.Rect(LANES[player_lane] - 45, player_y - 16, 90, 32)  # Create the player hitbox: x, y, width, height.

            wave_cleared = False  # Tracks whether the current question has been answered or missed this frame.
            for card in cards:  # Process each answer-card dictionary in the current three-card wave.
                card["y"] += card["speed"] * dt  # Move down by pixels-per-second multiplied by elapsed seconds.
                card_rect = pygame.Rect(
                    card["x"] - card["w"] // 2,  # Convert the card's horizontal center to its left edge.
                    card["y"] - card["h"] // 2,  # Convert the card's vertical center to its top edge.
                    card["w"],  # Use the card dictionary's width for the collision rectangle.
                    card["h"],  # Use the card dictionary's height for the collision rectangle.
                )

                # Catch rule: two rectangles collide when they overlap on screen.
                if card_rect.colliderect(player_rect):  # True means the player has caught this answer card.
                    if card["is_correct"]:  # The is_correct flag was set when spawn_wave made the card.
                        score += 100 * level  # Award 100 points per level; higher levels give larger rewards.
                        feedback_text = f"Correct! +{100 * level}"  # Store a message showing the points earned.
                        feedback_timer = 1.0  # Show the correct-answer message for one second.
                    else:
                        lives -= 1  # A wrong catch removes one of the player's three lives.
                        feedback_text = f"Wrong! Answer: {current_q['answer']}"  # Tell the player the correct answer.
                        feedback_timer = 1.5  # Keep the correction on screen long enough to read.
                        missed_items.append(current_q)  # Save the full question dictionary for Learn Mode.
                    wave_cleared = True  # Mark this question resolved so another can be selected.
                    break  # Stop checking cards; only one answer can be caught in this wave.

                # Miss rule: wrong cards can be ignored, but letting the correct card pass costs a life.
                if card["y"] - card["h"] // 2 > HEIGHT:  # The card's top edge is now below the bottom of the window.
                    if card["is_correct"]:  # Only the correct answer passing the player is counted as a miss.
                        lives -= 1  # Subtract one life for failing to catch the correct answer.
                        feedback_text = f"Missed it! Answer: {current_q['answer']}"  # Reveal the right answer.
                        feedback_timer = 1.5  # Display the answer long enough for the player to read it.
                        missed_items.append(current_q)  # Add the question to the in-game review list.
                        wave_cleared = True  # Finish this question wave and prepare the next one.
                        break  # Stop checking cards after the correct answer has passed.

            # Keep visible cards and discard cards that have fallen far enough past the window.
            cards = [c for c in cards if c["y"] - c["h"] // 2 <= HEIGHT + 20]  # c is one card dictionary; this is a filtered copy of cards.

            if lives <= 0:  # No lives left means the active run has ended.
                if score > high_score:  # Only update the record if this run beat the old one.
                    high_score = score  # Update the in-memory score displayed by the game.
                    save_high_score(high_score)  # Write the new record to high_score.json for future runs.
                state = "GAME_OVER"  # The draw section will now render the game-over screen.
            elif wave_cleared or not cards:  # Continue if answered, missed, or all cards have left the screen.
                current_q = pick_question(questions, level, recent_ids)  # Select the next question for this run.
                cards = spawn_wave(current_q, level)  # Create and randomize its three falling answer cards.

        # --- Draw: repaint the current frame after the update phase ---
        screen.fill(BG_COLOR)  # Clear last frame so old card/text images do not leave trails.

        if state == "START":  # Select the title-screen drawing instructions.
            # Each draw_centered_text call supplies: target surface, message, font, color, center x, and center y.
            draw_centered_text(screen, "OHM DASH", FONT_TITLE, ACCENT_GOLD, WIDTH // 2, 130)  # Draw the title, centered horizontally at y=130.
            draw_centered_text(
                screen,
                "Catch the right EE answer in the falling lanes!",  # Introductory description shown to the player.
                FONT_MD,  # Medium font keeps the longer sentence readable.
                TEXT_LIGHT,  # Light foreground color against the dark background.
                WIDTH // 2,  # Center the text horizontally in the 800-pixel window.
                195,  # Set the text's vertical center to pixel 195.
            )
            draw_centered_text(
                screen,
                "Move: LEFT / RIGHT or A / D",  # Tell the player which keys move between lanes.
                FONT_MD,  # Reuse the medium-sized instruction font.
                PLAYER_COLOR,  # Color the movement instruction with the player's green color.
                WIDTH // 2,  # Center the instruction horizontally.
                265,  # Place it below the introductory description.
            )
            draw_centered_text(
                screen,
                f"High Score: {high_score}",  # Insert the saved record number into this f-string.
                FONT_LG,  # Use a larger font to emphasize the record.
                TEXT_LIGHT,  # Use light text for contrast.
                WIDTH // 2,  # Center the score line horizontally.
                325,  # Position the score under the movement instructions.
            )
            draw_centered_text(
                screen,
                "Press SPACE or ENTER to Start",  # Explain how to leave the title screen and begin.
                FONT_LG,  # Make the primary action prompt large.
                ACCENT_GOLD,  # Use gold to draw attention to the action.
                WIDTH // 2,  # Center the prompt horizontally.
                420,  # Place the prompt near the bottom of the title screen.
            )

        elif state == "PLAYING":  # Select the drawing instructions for active gameplay.
            # Draw vertical boundaries so the player can see the three answer lanes.
            for lx in LANES:  # lx is one lane's horizontal center coordinate from the LANES list.
                pygame.draw.line(screen, LANE_LINE, (lx, 115), (lx, HEIGHT), 2)  # Draw from below the HUD to the window bottom.

            # Draw the HUD (heads-up display) at the top of the game window.
            pygame.draw.rect(screen, PANEL_COLOR, (0, 0, WIDTH, 115))  # x=0, y=0, full window width, 115 pixels tall.
            screen.blit(FONT_MD.render(f"Score: {score}", True, TEXT_LIGHT), (20, 14))  # Show this run's points at x=20, y=14.
            screen.blit(FONT_MD.render(f"High: {high_score}", True, ACCENT_GOLD), (180, 14))  # Show the saved record in gold.
            screen.blit(FONT_MD.render(f"Level: {level}", True, PLAYER_COLOR), (340, 14))  # Show the current difficulty level.
            screen.blit(
                FONT_MD.render(f"Lives: {lives}", True, DANGER_RED if lives == 1 else TEXT_LIGHT),  # Turn red when only one life remains.
                (WIDTH - 120, 14),  # Position the lives counter near the top-right corner.
            )

            draw_centered_text(screen, current_q["prompt"], FONT_LG, TEXT_LIGHT, WIDTH // 2, 68)  # Display the active question prompt.

            if feedback_text:  # Empty string is false, so this skips drawing when there is no message.
                color = PLAYER_COLOR if "Correct" in feedback_text or "LEVEL" in feedback_text else DANGER_RED  # Green for success, red otherwise.
                draw_centered_text(screen, feedback_text, FONT_SM, color, WIDTH // 2, 100)  # Draw the short result below the prompt.

            # Draw each answer card using its dictionary values, which were set by spawn_wave().
            for card in cards:  # card represents one of the possible answers in the current wave.
                rect = pygame.Rect(
                    card["x"] - card["w"] // 2,  # Left edge: center x minus half the card width.
                    card["y"] - card["h"] // 2,  # Top edge: center y minus half the card height.
                    card["w"],  # Rectangle width copied from the card dictionary.
                    card["h"],  # Rectangle height copied from the card dictionary.
                )
                pygame.draw.rect(screen, CARD_COLOR, rect, border_radius=8)  # Draw the card's rounded light-colored body.
                draw_centered_text(screen, card["text"], FONT_MD, TEXT_DARK, rect.centerx, rect.centery)  # Center the answer label on the card.

            # Draw the collector the player moves to catch answers.
            player_y = HEIGHT - 75  # Keep the player close to the bottom of the window.
            player_rect = pygame.Rect(LANES[player_lane] - 45, player_y - 16, 90, 32)  # Shape also serves as the collision hitbox.
            pygame.draw.rect(screen, PLAYER_COLOR, player_rect, border_radius=8)  # Draw the player as a rounded green rectangle.
            draw_centered_text(screen, "PROBE", FONT_SM, TEXT_DARK, player_rect.centerx, player_rect.centery)  # Label the collector inside its shape.

        elif state == "GAME_OVER":  # Draw results after all lives are used.
            draw_centered_text(screen, "CIRCUIT OVERLOAD (GAME OVER)", FONT_TITLE, DANGER_RED, WIDTH // 2, 70)  # Red heading identifies the ended run.
            draw_centered_text(
                screen,
                f"Final Score: {score}   |   High Score: {high_score}   |   Reached Level: {level}",  # Build a summary with this run's results.
                FONT_MD,  # Use the medium font for the summary line.
                TEXT_LIGHT,  # Light text is readable against the dark background.
                WIDTH // 2,  # Center the summary across the window.
                125,  # Put the summary below the title.
            )

            if not learn_mode_view:  # False means show the normal game-over instructions.
                draw_centered_text(
                    screen,
                    f"Missed Questions: {len(missed_items)}  —  Press [L] for Learn Mode",
                    FONT_MD,  # Medium font keeps this full instruction readable.
                    ACCENT_GOLD,  # Gold highlights the missed-question count and review key.
                    WIDTH // 2,  # Center the instruction horizontally.
                    210,  # Position the instruction below the score summary.
                )
                draw_centered_text(
                    screen,
                    "Press SPACE or ENTER to Play Again",  # Tell the player how to start another run.
                    FONT_LG,  # Larger font emphasizes the replay action.
                    PLAYER_COLOR,  # Green matches the player/probe color.
                    WIDTH // 2,  # Center the prompt horizontally.
                    320,  # Place the prompt in the lower half of the screen.
                )
            else:  # True means the player pressed L and wants to inspect missed questions.
                draw_centered_text(screen, "LEARN MODE — REVIEW MISSED ITEMS", FONT_LG, ACCENT_GOLD, WIDTH // 2, 175)  # Label the review view.
                if not missed_items:  # An empty list means every question was answered correctly.
                    draw_centered_text(screen, "Zero missed questions! Clean run.", FONT_MD, PLAYER_COLOR, WIDTH // 2, 240)  # Show a congratulatory message.
                else:
                    y_pos = 215  # First review entry's vertical center; later entries are drawn lower.
                    for item in missed_items[-4:]:  # item is a missed question dictionary; show up to the latest four.
                        line = f"• {item['prompt']} -> {item['answer']}: {item['explanation']}"  # Combine prompt, answer, and explanation for display.
                        draw_centered_text(screen, line[:92], FONT_SM, TEXT_LIGHT, WIDTH // 2, y_pos)  # Limit length, then center this review line.
                        y_pos += 38  # Move the next review entry down by 38 pixels.
                draw_centered_text(
                    screen,
                    "Press [L] to hide notes   |   Press SPACE to Play Again",  # Show the keys for leaving review or replaying.
                    FONT_MD,  # Medium-size footer text.
                    PLAYER_COLOR,  # Green matches other player instructions.
                    WIDTH // 2,  # Center the help text horizontally.
                    520,  # Place it near the bottom edge of the 600-pixel window.
                )

        pygame.display.flip()  # Update the actual window with everything drawn in this loop iteration.

    pygame.quit()  # Shut down Pygame cleanly after running becomes False.


if __name__ == "__main__":
    main()  # Call main() only when this file is run directly, not when imported by another file.
