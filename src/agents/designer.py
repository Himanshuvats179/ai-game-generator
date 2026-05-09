import json
import logging
from pathlib import Path
from typing import Any, Dict

from src.llm import LLMRouter


class Designer:
    def __init__(self):
        self.llm = LLMRouter()

        self.logs_dir = Path("artifacts/logs")
        self.logs_dir.mkdir(parents=True, exist_ok=True)

        self.logger = logging.getLogger("Designer")
        self.logger.setLevel(logging.INFO)

        if not self.logger.handlers:
            handler = logging.FileHandler(self.logs_dir / "designer.log", encoding="utf-8")
            formatter = logging.Formatter("%(asctime)s | %(levelname)s | %(message)s")
            handler.setFormatter(formatter)
            self.logger.addHandler(handler)

    def run(self, plan: Dict[str, Any]) -> Dict[str, Any]:
        base_prompt = f"""
Return ONLY valid JSON.

Task: design
Convert the plan into a detailed build-ready design spec.

Plan JSON:
{json.dumps(plan, indent=2)}

STRICT REQUIREMENTS:
- Asset filenames MUST be EXACTLY:
  player.png, enemy.png, background.png, ui_panel.png
- Do NOT invent new filenames
- Keep game simple and playable
- Max 3 entities

Output JSON schema:
{{
  "title": "string",
  "summary": "string",
  "core_loop": ["string"],
  "controls": ["string"],
  "entities": [
    {{"name": "string", "role": "string", "behavior": "string"}}
  ],
  "ui": ["string"],
  "assets": [
    {{"name": "string", "type": "string", "prompt": "string", "filename": "string"}}
  ],
  "build_rules": ["string"]
}}

Rules:
- Return strict JSON only
"""

        self.logger.info("Designer started")
        self.logger.info("Input plan: %s", json.dumps(plan, indent=2))

        required_keys = [
            "title",
            "summary",
            "core_loop",
            "controls",
            "entities",
            "ui",
            "assets",
            "build_rules",
        ]

        fallback_design = {
            "title": "Fallback Game",
            "summary": "Simple fallback game",
            "core_loop": ["move", "avoid", "score"],
            "controls": ["arrow keys"],
            "entities": [
                {"name": "player", "role": "main", "behavior": "move"},
                {"name": "enemy", "role": "obstacle", "behavior": "chase"},
            ],
            "ui": ["score", "timer"],
            "assets": [
                {"name": "player", "type": "image", "prompt": "player", "filename": "player.png"},
                {"name": "enemy", "type": "image", "prompt": "enemy", "filename": "enemy.png"},
                {"name": "background", "type": "image", "prompt": "background", "filename": "background.png"},
                {"name": "ui_panel", "type": "image", "prompt": "ui panel", "filename": "ui_panel.png"},
            ],
            "build_rules": ["simple game"],
        }

        for attempt in range(2):
            try:
                self.logger.info("Attempt %s generating design", attempt + 1)

                design = self.llm.generate_json("design", base_prompt)

                if not isinstance(design, dict):
                    raise ValueError("Output is not a valid JSON object")

                missing_keys = [k for k in required_keys if k not in design]

                if missing_keys:
                    self.logger.warning("Missing keys: %s", missing_keys)

                    base_prompt += f"""

ERROR:
Previous output was incomplete.

Missing keys:
{missing_keys}

Fix the problem and return COMPLETE valid JSON.
Make sure ALL required keys are present.
"""
                    continue

                design["assets"] = [
                    {"name": "player", "type": "image", "prompt": "player character", "filename": "player.png"},
                    {"name": "enemy", "type": "image", "prompt": "enemy character", "filename": "enemy.png"},
                    {"name": "background", "type": "image", "prompt": "game background", "filename": "background.png"},
                    {"name": "ui_panel", "type": "image", "prompt": "UI panel", "filename": "ui_panel.png"},
                ]

                self.logger.info("Design generated successfully")
                self.logger.info("Output: %s", json.dumps(design, indent=2))

                return design

            except Exception as e:
                self.logger.error("Attempt %s failed: %s", attempt + 1, e)

                base_prompt += f"""

ERROR:
Previous output was INVALID or incomplete.

Issue:
{str(e)}

Fix the problem and return COMPLETE valid JSON.
Make sure ALL required keys are present.
"""

        self.logger.error("All attempts failed. Using fallback design.")
        return fallback_design