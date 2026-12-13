import argparse
import atexit
import json
import random
from pathlib import Path
import pygame

try:
    from PIL import Image, ImageSequence
except ImportError:
    Image = None
    ImageSequence = None

# --- Setup & Paths ---
BASE_DIR = Path(__file__).resolve().parent
CONFIG_FILE = BASE_DIR / "config.json"
QUESTIONS_FILE = BASE_DIR / "data" / "ee_questions.json"
HIGH_SCORE_FILE = BASE_DIR / "high_score.json"
MISSED_QUESTIONS_FILE = BASE_DIR / "last_missed.json"

DEFAULT_CONFIG = {
    "window": {"width": 800, "height": 600, "fps": 60, "title": "Ohm Dash - EE Arcade Game"},
    "fonts": {"family": "arial", "title": 44, "large": 26, "medium": 20, "small": 16},
    "colors": {
        "background": [18, 24, 38], "lane_line": [42, 56, 82], "panel": [30, 41, 64],
        "player": [0, 220, 140], "card": [245, 248, 255], "text_dark": [20, 25, 35],
        "text_light": [240, 244, 250], "accent": [255, 200, 60], "danger": [235, 85, 85]
    },
    "media": {"background": "", "background_fit": "cover"}
}


def load_config():
    """Load config.json, filling missing values from built-in defaults."""
    config = json.loads(json.dumps(DEFAULT_CONFIG))
    if CONFIG_FILE.exists():
        try:
            with CONFIG_FILE.open("r", encoding="utf-8") as config_file:
                supplied = json.load(config_file)
            for section, values in supplied.items():
                if isinstance(values, dict) and isinstance(config.get(section), dict):
                    config[section].update(values)
        except (json.JSONDecodeError, OSError) as exc:
            print(f"Could not read {CONFIG_FILE.name}; using defaults ({exc}).")
    return config


CONFIG = load_config()
pygame.init()
WIDTH = max(1, int(CONFIG["window"].get("width", 800)))
HEIGHT = max(1, int(CONFIG["window"].get("height", 600)))
FPS = max(1, int(CONFIG["window"].get("fps", 60)))
BASE_ANSWER_TIME_SECONDS = 10.0
ANSWER_TIME_REDUCTION_PER_LEVEL = 0.25
MIN_ANSWER_TIME_SECONDS = 1.25

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption(str(CONFIG["window"].get("title", "Ohm Dash - EE Arcade Game")))
clock = pygame.time.Clock()

FONTS = CONFIG["fonts"]
FONT_FAMILY = FONTS.get("family", "arial")
FONT_TITLE = pygame.font.SysFont(FONT_FAMILY, int(FONTS.get("title", 44)), bold=True)
FONT_LG = pygame.font.SysFont(FONT_FAMILY, int(FONTS.get("large", 26)), bold=True)
FONT_MD = pygame.font.SysFont(FONT_FAMILY, int(FONTS.get("medium", 20)))
FONT_SM = pygame.font.SysFont(FONT_FAMILY, int(FONTS.get("small", 16)))

# Colors are RGB lists in config.json.
COLORS = CONFIG["colors"]
def color(name, default):
    value = COLORS.get(name, default)
    try:
        return tuple(max(0, min(255, int(channel))) for channel in value[:3])
    except (TypeError, ValueError):
        return default

BG_COLOR = color("background", (18, 24, 38))
LANE_LINE = color("lane_line", (42, 56, 82))
PANEL_COLOR = color("panel", (30, 41, 64))
PLAYER_COLOR = color("player", (0, 220, 140))
CARD_COLOR = color("card", (245, 248, 255))
TEXT_DARK = color("text_dark", (20, 25, 35))
TEXT_LIGHT = color("text_light", (240, 244, 250))
ACCENT_GOLD = color("accent", (255, 200, 60))
DANGER_RED = color("danger", (235, 85, 85))


def load_background_frames():
    """Load a background image or animated GIF. Paths are relative to this file."""
    media_path = str(CONFIG["media"].get("background", "")).strip()
    if not media_path:
        return [], [1000]
    path = Path(media_path)
    if not path.is_absolute():
        path = BASE_DIR / path
    if not path.is_file():
        print(f"Background not found: {path}; using the solid background color.")
        return [], [1000]

    fit = CONFIG["media"].get("background_fit", "cover")
    try:
        if path.suffix.lower() == ".gif" and Image is not None:
            frames, durations = [], []
            with Image.open(path) as gif:
                for frame in ImageSequence.Iterator(gif):
                    rgba = frame.convert("RGBA")
                    frame_surface = pygame.image.fromstring(rgba.tobytes(), rgba.size, "RGBA")
                    frame_surface = fit_background(frame_surface, fit)
                    frames.append(frame_surface)
                    durations.append(max(20, int(frame.info.get("duration", 100))))
            return frames, durations
        image = fit_background(pygame.image.load(str(path)).convert(), fit)
        return [image], [1000]
    except (pygame.error, OSError, ValueError) as exc:
        print(f"Could not load background {path}: {exc}")
        return [], [1000]


def fit_background(image, fit):
    if fit == "stretch":
        return pygame.transform.smoothscale(image, (WIDTH, HEIGHT))
    source_w, source_h = image.get_size()
    scale = min(WIDTH / source_w, HEIGHT / source_h) if fit == "contain" else max(WIDTH / source_w, HEIGHT / source_h)
    scaled = pygame.transform.smoothscale(image, (int(source_w * scale), int(source_h * scale)))
    if fit == "contain":
        canvas = pygame.Surface((WIDTH, HEIGHT))
        canvas.fill(BG_COLOR)
        canvas.blit(scaled, ((WIDTH - scaled.get_width()) // 2, (HEIGHT - scaled.get_height()) // 2))
        return canvas
    crop = pygame.Rect(0, 0, WIDTH, HEIGHT)
    crop.center = scaled.get_rect().center
    return scaled.subsurface(crop).copy()

LANES = [WIDTH // 6, WIDTH // 2, (WIDTH * 5) // 6]
BACKGROUND_FRAMES, BACKGROUND_DURATIONS = load_background_frames()


def load_questions():
    with open(QUESTIONS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def load_high_score():
    if not HIGH_SCORE_FILE.exists():
        return 0
    try:
        with open(HIGH_SCORE_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            return int(data.get("high_score", 0))
    except (ValueError, OSError):
        return 0


def save_high_score(score):
    with open(HIGH_SCORE_FILE, "w", encoding="utf-8") as f:
        json.dump({"high_score": score}, f, indent=2)


def save_missed_questions(items):
    """Save missed question details for the Tkinter Learn Mode screen."""
    review_items = [
        {key: item.get(key, "") for key in ("prompt", "answer", "explanation")}
        for item in items
    ]
    try:
        with open(MISSED_QUESTIONS_FILE, "w", encoding="utf-8") as f:
            json.dump(review_items, f, indent=2, ensure_ascii=False)
    except OSError as exc:
        print(f"Could not save Learn Mode questions: {exc}")


def pick_question(questions, level, recent_ids):
    pool = [q for q in questions if q.get("level", 1) <= level and q["id"] not in recent_ids]
    if not pool:
        pool = [q for q in questions if q.get("level", 1) <= level] or questions
    chosen = random.choice(pool)
    recent_ids.append(chosen["id"])
    if len(recent_ids) > 5:
        recent_ids.pop(0)
    return chosen


def spawn_wave(question, level):
    choices = question["choices"][:]
    random.shuffle(choices)
    answer_time_seconds = max(
        MIN_ANSWER_TIME_SECONDS,
        BASE_ANSWER_TIME_SECONDS - (level - 1) * ANSWER_TIME_REDUCTION_PER_LEVEL,
    )
    player_y = HEIGHT - 75
    collision_y = player_y - 16 - 52 // 2
    fall_distance = collision_y - 150
    speed = fall_distance / answer_time_seconds
    cards = []
    for lane_idx, choice_text in enumerate(choices[:3]):
        cards.append({
            "lane": lane_idx,
            "x": LANES[lane_idx],
            "y": 150.0,
            "w": 170,
            "h": 52,
            "text": choice_text,
            "is_correct": choice_text == question["answer"],
            "speed": speed,
        })
    return cards


def draw_centered_text(surface, text, font, color, center_x, y):
    img = font.render(text, True, color)
    rect = img.get_rect(center=(center_x, y))
    surface.blit(img, rect)
    return rect


def main(start_immediately=False):
    # Runtime score/review data is cleared when the game exits normally.
    def restore_runtime_files():
        with HIGH_SCORE_FILE.open("w", encoding="utf-8") as score_file:
            json.dump({"high_score": 0}, score_file, indent=2)
        with MISSED_QUESTIONS_FILE.open("w", encoding="utf-8") as missed_file:
            json.dump([], missed_file, indent=2)

    atexit.register(restore_runtime_files)

    questions = load_questions()
    high_score = load_high_score()

    state = "PLAYING" if start_immediately else "START"  # "START", "PLAYING", "GAME_OVER"
    player_lane = 1
    score = 0
    lives = 3
    level = 1
    recent_ids = []
    missed_items = []
    learn_mode_view = False
    feedback_text = ""
    feedback_timer = 0.0

    current_q = None
    cards = []
    background_index = 0
    background_elapsed = 0

    def start_new_game():
        nonlocal player_lane, score, lives, level, recent_ids, missed_items
        nonlocal learn_mode_view, feedback_text, feedback_timer, current_q, cards
        player_lane = 1
        score = 0
        lives = 3
        level = 1
        recent_ids = []
        missed_items = []
        learn_mode_view = False
        feedback_text = ""
        feedback_timer = 0.0
        current_q = pick_question(questions, level, recent_ids)
        cards = spawn_wave(current_q, level)

    if start_immediately:
        start_new_game()

    running = True
    while running:
        dt = min(clock.tick(FPS) / 1000.0, 0.05)
        background_elapsed += int(dt * 1000)
        if len(BACKGROUND_FRAMES) > 1:
            while background_elapsed >= BACKGROUND_DURATIONS[background_index]:
                background_elapsed -= BACKGROUND_DURATIONS[background_index]
                background_index = (background_index + 1) % len(BACKGROUND_FRAMES)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            if event.type == pygame.KEYDOWN:
                if state == "START":
                    if event.key in (pygame.K_SPACE, pygame.K_RETURN):
                        start_new_game()
                        state = "PLAYING"

                elif state == "PLAYING":
                    if event.key in (pygame.K_LEFT, pygame.K_a):
                        player_lane = max(0, player_lane - 1)
                    elif event.key in (pygame.K_RIGHT, pygame.K_d):
                        player_lane = min(2, player_lane + 1)

                elif state == "GAME_OVER":
                    if event.key in (pygame.K_SPACE, pygame.K_RETURN):
                        start_new_game()
                        state = "PLAYING"
                    elif event.key == pygame.K_l:
                        learn_mode_view = not learn_mode_view

        # --- Update ---
        if state == "PLAYING":
            new_level = 1 + (score // 300)
            if new_level > level:
                level = new_level
                feedback_text = f"LEVEL UP! Now Level {level}"
                feedback_timer = 1.5

            if feedback_timer > 0:
                feedback_timer = max(0.0, feedback_timer - dt)
                if feedback_timer == 0:
                    feedback_text = ""

            player_y = HEIGHT - 75
            player_rect = pygame.Rect(LANES[player_lane] - 45, player_y - 16, 90, 32)

            wave_cleared = False
            for card in cards:
                card["y"] += card["speed"] * dt
                card_rect = pygame.Rect(
                    card["x"] - card["w"] // 2,
                    card["y"] - card["h"] // 2,
                    card["w"],
                    card["h"],
                )

                # Caught by player
                if card_rect.colliderect(player_rect):
                    if card["is_correct"]:
                        score += 100 * level
                        feedback_text = f"Correct! +{100 * level}"
                        feedback_timer = 1.0
                    else:
                        lives -= 1
                        feedback_text = f"Wrong! Answer: {current_q['answer']}"
                        feedback_timer = 1.5
                        missed_items.append(current_q)
                    wave_cleared = True
                    break

                # Passed bottom of screen
                if card["y"] - card["h"] // 2 > HEIGHT:
                    if card["is_correct"]:
                        lives -= 1
                        feedback_text = f"Missed it! Answer: {current_q['answer']}"
                        feedback_timer = 1.5
                        missed_items.append(current_q)
                        wave_cleared = True
                        break

            # Remove stray wrong cards once off-screen
            cards = [c for c in cards if c["y"] - c["h"] // 2 <= HEIGHT + 20]

            if lives <= 0:
                if score > high_score:
                    high_score = score
                    save_high_score(high_score)
                save_missed_questions(missed_items)
                state = "GAME_OVER"
            elif wave_cleared or not cards:
                current_q = pick_question(questions, level, recent_ids)
                cards = spawn_wave(current_q, level)

        # --- Draw ---
        if BACKGROUND_FRAMES:
            screen.fill(BG_COLOR)
            screen.blit(BACKGROUND_FRAMES[background_index], (0, 0))
        else:
            screen.fill(BG_COLOR)

        if state == "START":
            draw_centered_text(screen, "OHM DASH", FONT_TITLE, ACCENT_GOLD, WIDTH // 2, 130)
            draw_centered_text(
                screen,
                "Catch the right EE answer in the falling lanes!",
                FONT_MD,
                TEXT_LIGHT,
                WIDTH // 2,
                195,
            )
            draw_centered_text(
                screen,
                "Move: LEFT / RIGHT or A / D",
                FONT_MD,
                PLAYER_COLOR,
                WIDTH // 2,
                265,
            )
            draw_centered_text(
                screen,
                f"High Score: {high_score}",
                FONT_LG,
                TEXT_LIGHT,
                WIDTH // 2,
                325,
            )
            draw_centered_text(
                screen,
                "Press SPACE or ENTER to Start",
                FONT_LG,
                ACCENT_GOLD,
                WIDTH // 2,
                420,
            )

        elif state == "PLAYING":
            # Lanes
            for lx in LANES:
                pygame.draw.line(screen, LANE_LINE, (lx, 115), (lx, HEIGHT), 2)

            # Top HUD & Question Banner
            pygame.draw.rect(screen, PANEL_COLOR, (0, 0, WIDTH, 115))
            screen.blit(FONT_MD.render(f"Score: {score}", True, TEXT_LIGHT), (20, 14))
            screen.blit(FONT_MD.render(f"High: {high_score}", True, ACCENT_GOLD), (180, 14))
            screen.blit(FONT_MD.render(f"Level: {level}", True, PLAYER_COLOR), (340, 14))
            screen.blit(
                FONT_MD.render(f"Lives: {lives}", True, DANGER_RED if lives == 1 else TEXT_LIGHT),
                (WIDTH - 120, 14),
            )

            draw_centered_text(screen, current_q["prompt"], FONT_LG, TEXT_LIGHT, WIDTH // 2, 68)

            if feedback_text:
                color = PLAYER_COLOR if "Correct" in feedback_text or "LEVEL" in feedback_text else DANGER_RED
                draw_centered_text(screen, feedback_text, FONT_SM, color, WIDTH // 2, 100)

            # Falling Answer Cards
            for card in cards:
                rect = pygame.Rect(
                    card["x"] - card["w"] // 2,
                    card["y"] - card["h"] // 2,
                    card["w"],
                    card["h"],
                )
                pygame.draw.rect(screen, CARD_COLOR, rect, border_radius=8)
                draw_centered_text(screen, card["text"], FONT_MD, TEXT_DARK, rect.centerx, rect.centery)

            # Player Collector
            player_y = HEIGHT - 75
            player_rect = pygame.Rect(LANES[player_lane] - 45, player_y - 16, 90, 32)
            pygame.draw.rect(screen, PLAYER_COLOR, player_rect, border_radius=8)
            draw_centered_text(screen, "PROBE", FONT_SM, TEXT_DARK, player_rect.centerx, player_rect.centery)

        elif state == "GAME_OVER":
            draw_centered_text(screen, "CIRCUIT OVERLOAD (GAME OVER)", FONT_TITLE, DANGER_RED, WIDTH // 2, 70)
            draw_centered_text(
                screen,
                f"Final Score: {score}   |   High Score: {high_score}   |   Reached Level: {level}",
                FONT_MD,
                TEXT_LIGHT,
                WIDTH // 2,
                125,
            )

            if not learn_mode_view:
                draw_centered_text(
                    screen,
                    f"Missed Questions: {len(missed_items)}  —  Press [L] for Learn Mode",
                    FONT_MD,
                    ACCENT_GOLD,
                    WIDTH // 2,
                    210,
                )
                draw_centered_text(
                    screen,
                    "Press SPACE or ENTER to Play Again",
                    FONT_LG,
                    PLAYER_COLOR,
                    WIDTH // 2,
                    320,
                )
            else:
                draw_centered_text(screen, "LEARN MODE — REVIEW MISSED ITEMS", FONT_LG, ACCENT_GOLD, WIDTH // 2, 175)
                if not missed_items:
                    draw_centered_text(screen, "Zero missed questions! Clean run.", FONT_MD, PLAYER_COLOR, WIDTH // 2, 240)
                else:
                    y_pos = 215
                    for item in missed_items[-4:]:
                        line = f"• {item['prompt']} -> {item['answer']}: {item['explanation']}"
                        draw_centered_text(screen, line[:92], FONT_SM, TEXT_LIGHT, WIDTH // 2, y_pos)
                        y_pos += 38
                draw_centered_text(
                    screen,
                    "Press [L] to hide notes   |   Press SPACE to Play Again",
                    FONT_MD,
                    PLAYER_COLOR,
                    WIDTH // 2,
                    520,
                )

        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Ohm Dash electrical engineering arcade game")
    parser.add_argument(
        "--start-game",
        action="store_true",
        help="skip the Pygame start menu and begin playing immediately",
    )
    args = parser.parse_args()
    main(start_immediately=args.start_game)
