from __future__ import annotations

from pathlib import Path
import logging
import subprocess
import sys
from typing import Callable, Tuple

from src.llm import LLMRouter


class CodeBuilder:
    def __init__(self):
        self.llm = LLMRouter()

        self.project_root = Path(__file__).resolve().parents[2]

        self.logs_dir = self.project_root / "artifacts" / "logs"

        self.logs_dir.mkdir(parents=True, exist_ok=True)

        self.logger = logging.getLogger("CodeBuilder")
        self.logger.setLevel(logging.INFO)

        if not self.logger.handlers:
            handler = logging.FileHandler(self.logs_dir / "code_builder.log", encoding="utf-8")
            formatter = logging.Formatter("%(asctime)s | %(levelname)s | %(message)s")
            handler.setFormatter(formatter)
            self.logger.addHandler(handler)

    def _save_code(self, file_path: Path, code: str) -> str:
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_text(code, encoding="utf-8")
        return str(file_path)

    def _run_python_smoke_test(self, file_path: str) -> Tuple[bool, str]:
        try:
            result = subprocess.run(
                [sys.executable, file_path, "--smoke-test"],
                capture_output=True,
                text=True,
                timeout=15,
            )

            if result.returncode != 0:
                stderr = (result.stderr or "").strip()
                stdout = (result.stdout or "").strip()
                details = stderr or stdout or f"non-zero exit status {result.returncode}"
                return False, f"Smoke test failed: {details}"

            return True, ""

        except subprocess.TimeoutExpired:
            return False, "Smoke test timed out"
        except Exception as exc:
            return False, f"Smoke test runner error: {exc}"

    def _generate_with_retry(
        self,
        stage_name: str,
        base_prompt: str,
        out_file: Path,
        fallback_code: str,
        validator: Callable[[str], Tuple[bool, str]],
        runtime_runner: Callable[[str], Tuple[bool, str]] | None = None,
        max_attempts: int = 3,
    ) -> str:
        prompt = base_prompt
        last_error = "Unknown error"

        for attempt in range(max_attempts):
            try:
                self.logger.info("%s attempt %s started", stage_name, attempt + 1)

                raw = self.llm.generate("code", prompt)
                code = self.llm.clean_text_response(raw)

                ok, reason = validator(code)
                if not ok:
                    raise ValueError(reason)

                saved_path = self._save_code(out_file, code)

                if runtime_runner is not None:
                    runtime_ok, runtime_reason = runtime_runner(saved_path)
                    if not runtime_ok:
                        raise ValueError(runtime_reason)

                self.logger.info("%s attempt %s succeeded", stage_name, attempt + 1)
                return saved_path

            except Exception as exc:
                last_error = str(exc)
                self.logger.error("%s attempt %s failed: %s", stage_name, attempt + 1, exc)

                prompt += f"""

ERROR:
Previous output was invalid.

Issue:
{last_error}

Fix the problem and return ONLY valid code.
"""

        self.logger.error("%s failed after %s attempts. Using fallback.", stage_name, max_attempts)
        return self._save_code(out_file, fallback_code)

    def build_js(self, design: dict, out_dir: str) -> str:
        prompt = f"""
Write a complete playable HTML5 Canvas game in one self-contained HTML file.
Return ONLY code. No markdown. No explanation.

Design spec:
{design}

STRICT REQUIREMENTS:
- Visible game scene
- User input handling
- Win/lose or score loop
- Stable and simple
- Use local asset filenames if available, otherwise draw fallback shapes
- Put the game inside a full HTML file with a canvas and embedded JavaScript
- Game should start immediately on page load
- If asset loading fails, draw fallback shapes instead of crashing
- Use only these asset filenames if referenced:
  player.png, enemy.png, background.png, ui_panel.png
"""

        def validate_js(code: str) -> Tuple[bool, str]:
            lowered = code.lower()

            if "<html" not in lowered:
                return False, "JS output missing HTML document structure."
            if "<canvas" not in lowered:
                return False, "JS output missing a canvas element."
            if "requestanimationframe" not in lowered:
                return False, "JS output missing an animation loop."
            if "addeventlistener" not in lowered and "keydown" not in lowered and "keyup" not in lowered:
                return False, "JS output missing input handling."
            if "getcontext(" not in lowered:
                return False, "JS output missing canvas context setup."

            return True, ""

        fallback_js = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width,initial-scale=1" />
  <title>Fallback Game</title>
  <style>
    html, body { margin: 0; padding: 0; background: #111; overflow: hidden; }
    canvas { display: block; margin: 0 auto; background: #222; }
  </style>
</head>
<body>
<canvas id="game" width="800" height="600"></canvas>
<script>
const canvas = document.getElementById("game");
const ctx = canvas.getContext("2d");
const keys = {};
let x = 100, y = 100;

window.addEventListener("keydown", e => keys[e.key] = true);
window.addEventListener("keyup", e => keys[e.key] = false);

function loop() {
  if (keys["ArrowLeft"]) x -= 3;
  if (keys["ArrowRight"]) x += 3;
  if (keys["ArrowUp"]) y -= 3;
  if (keys["ArrowDown"]) y += 3;

  ctx.clearRect(0, 0, canvas.width, canvas.height);
  ctx.fillStyle = "#4caf50";
  ctx.fillRect(x, y, 40, 40);
  ctx.fillStyle = "#fff";
  ctx.fillText("Fallback Game", 20, 30);
  requestAnimationFrame(loop);
}
loop();
</script>
</body>
</html>
"""

        out_path = Path(out_dir)
        return self._generate_with_retry(
            stage_name="JS builder",
            base_prompt=prompt,
            out_file=out_path / "index.html",
            fallback_code=fallback_js,
            validator=validate_js,
            runtime_runner=None,
        )

    def build_python(self, design: dict, out_dir: str) -> str:
        prompt = f"""
Write a complete playable Python Pygame game in one .py file.
Return ONLY code. No markdown. No explanation.

Design spec:
{design}

STRICT REQUIREMENTS:

1. Asset Paths:
- All assets are stored in the project assets folder.
- Use this exact path logic in the generated code:

    import os
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    ASSETS_DIR = os.path.join(BASE_DIR, "..", "..", "assets")

- Load assets like this:
    os.path.join(ASSETS_DIR, "player.png")
    os.path.join(ASSETS_DIR, "enemy.png")
    os.path.join(ASSETS_DIR, "background.png")
    os.path.join(ASSETS_DIR, "ui_panel.png")

- Do NOT use plain filenames like "player.png" alone.
- Do NOT assume the working directory contains the assets.

2. Available asset filenames:
- player.png
- enemy.png
- background.png
- ui_panel.png

3. Fallback:
- If an image cannot be loaded, draw a simple fallback shape instead of crashing.

4. Game requirements:
- Visible game scene
- User input handling
- Win/lose or score loop
- Stable and simple
- No missing imports
- No crashes

5. Smoke Test:
- Support a '--smoke-test' argument.
- When '--smoke-test' is present, run briefly and exit cleanly with no error.

6. Normal mode:
- The game should remain fully playable.
- Keep the code self-contained in one .py file.
"""

        def validate_python(code: str) -> Tuple[bool, str]:
            required_snippets = [
                "ASSETS_DIR",
                "os.path.join",
                "--smoke-test",
                "player.png",
                "enemy.png",
                "background.png",
                "ui_panel.png",
            ]
            missing = [snippet for snippet in required_snippets if snippet not in code]
            if missing:
                return False, f"Python output missing required snippets: {missing}"
            return True, ""

        fallback_python = """import os
import sys
import pygame

pygame.init()

SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
FPS = 60

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR = os.path.join(BASE_DIR, "..", "..", "assets")

def load_image(path, size):
    try:
        img = pygame.image.load(path).convert_alpha()
        return pygame.transform.scale(img, size)
    except Exception:
        surf = pygame.Surface(size, pygame.SRCALPHA)
        surf.fill((180, 180, 180))
        return surf

def main():
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    clock = pygame.time.Clock()
    running = True
    smoke = "--smoke-test" in sys.argv

    player = pygame.Rect(100, 100, 40, 40)
    speed = 4

    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

        keys = pygame.key.get_pressed()
        if keys[pygame.K_LEFT]:
            player.x -= speed
        if keys[pygame.K_RIGHT]:
            player.x += speed
        if keys[pygame.K_UP]:
            player.y -= speed
        if keys[pygame.K_DOWN]:
            player.y += speed

        screen.fill((30, 30, 30))
        pygame.draw.rect(screen, (0, 200, 0), player)
        pygame.display.flip()

        if smoke:
            pygame.time.delay(1500)
            running = False

        clock.tick(FPS)

    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()
"""

        out_path = Path(out_dir)
        return self._generate_with_retry(
            stage_name="Python builder",
            base_prompt=prompt,
            out_file=out_path / "game.py",
            fallback_code=fallback_python,
            validator=validate_python,
            runtime_runner=self._run_python_smoke_test,
        )