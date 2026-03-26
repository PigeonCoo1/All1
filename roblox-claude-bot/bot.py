import anthropic
import pyautogui
import mss
import base64
import time
import json
from PIL import Image
import io

# =============================================
# Claude Roblox Bot
# Uses Claude API vision to see and play Roblox
# WARNING: Bots may violate Roblox ToS
# =============================================

CLAUDE_API_KEY = "your-api-key-here"  # Replace with your key
GAME_REGION = None  # None = full screen, or {"top": 0, "left": 0, "width": 1920, "height": 1080}

client = anthropic.Anthropic(api_key=CLAUDE_API_KEY)


def capture_screen() -> str:
    """Capture screen and return as base64 string for Claude API."""
    with mss.mss() as sct:
        region = GAME_REGION or sct.monitors[1]
        screenshot = sct.grab(region)
        img = Image.frombytes("RGB", screenshot.size, screenshot.bgra, "raw", "BGRX")

        buffer = io.BytesIO()
        img.save(buffer, format="PNG")
        return base64.standard_b64encode(buffer.getvalue()).decode("utf-8")


def ask_claude(screenshot_b64: str, game_context: str) -> dict:
    """
    Send screenshot to Claude and get back an action to perform.
    Returns a dict like: {"action": "press", "key": "w", "reason": "moving forward"}
    """
    response = client.messages.create(
        model="claude-opus-4-6",
        max_tokens=300,
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "image",
                        "source": {
                            "type": "base64",
                            "media_type": "image/png",
                            "data": screenshot_b64,
                        },
                    },
                    {
                        "type": "text",
                        "text": f"""You are playing a Roblox game. Game context: {game_context}

Look at the screenshot and decide the SINGLE best action to take right now.

Respond ONLY with valid JSON in this exact format:
{{
  "action": "press" | "hold" | "move_mouse" | "click" | "wait",
  "key": "w/a/s/d/space/e/etc" (for press/hold actions),
  "x": 960, "y": 540 (for move_mouse/click actions, screen coords),
  "duration": 0.5 (seconds, for hold actions),
  "reason": "short explanation"
}}

Common Roblox controls: WASD=move, Space=jump, E=interact, mouse=camera""",
                    },
                ],
            }
        ],
    )

    raw = response.content[0].text.strip()
    # Strip markdown code blocks if present
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
    return json.loads(raw.strip())


def execute_action(action: dict):
    """Execute the action Claude decided on."""
    act = action.get("action")
    reason = action.get("reason", "")
    print(f"  Action: {act} | Reason: {reason}")

    if act == "press":
        pyautogui.press(action["key"])

    elif act == "hold":
        duration = action.get("duration", 0.5)
        pyautogui.keyDown(action["key"])
        time.sleep(duration)
        pyautogui.keyUp(action["key"])

    elif act == "move_mouse":
        pyautogui.moveTo(action["x"], action["y"], duration=0.2)

    elif act == "click":
        pyautogui.click(action.get("x", pyautogui.position()[0]),
                        action.get("y", pyautogui.position()[1]))

    elif act == "wait":
        time.sleep(action.get("duration", 1.0))


def run(game_context: str = "Play the game, explore, survive, and have fun!",
        delay_between_actions: float = 2.0,
        max_actions: int = 100):
    """
    Main loop: see → think → act → repeat.

    Args:
        game_context: Tell Claude what game/goal it's playing
        delay_between_actions: Seconds between each Claude decision
        max_actions: Stop after this many actions (safety limit)
    """
    print("=== Claude Roblox Bot Starting ===")
    print(f"Game context: {game_context}")
    print("Make sure Roblox is open and focused!")
    print("Starting in 5 seconds... (switch to Roblox now)")
    time.sleep(5)

    for i in range(max_actions):
        print(f"\n[Step {i+1}/{max_actions}]")

        # 1. See
        print("  Capturing screen...")
        screenshot = capture_screen()

        # 2. Think (ask Claude)
        print("  Asking Claude what to do...")
        try:
            action = ask_claude(screenshot, game_context)
        except (json.JSONDecodeError, KeyError) as e:
            print(f"  Claude response parse error: {e}, skipping...")
            time.sleep(delay_between_actions)
            continue

        # 3. Act
        execute_action(action)

        # Wait before next decision
        time.sleep(delay_between_actions)

    print("\n=== Bot finished ===")


if __name__ == "__main__":
    run(
        game_context="I'm playing a Roblox obby (obstacle course). Help me get through obstacles by jumping and moving.",
        delay_between_actions=2.0,
        max_actions=50,
    )
