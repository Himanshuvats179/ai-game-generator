import json
import logging
from pathlib import Path
from typing import Any, Dict

from src.llm import LLMRouter


class Planner:
    def __init__(self):
        self.llm = LLMRouter()

        self.logs_dir = Path("artifacts/logs")
        self.logs_dir.mkdir(parents=True, exist_ok=True)

        self.logger = logging.getLogger("Planner")
        self.logger.setLevel(logging.INFO)

        if not self.logger.handlers:
            handler = logging.FileHandler(self.logs_dir / "planner.log", encoding="utf-8")
            formatter = logging.Formatter("%(asctime)s | %(levelname)s | %(message)s")
            handler.setFormatter(formatter)
            self.logger.addHandler(handler)

    def run(self, game_brief: str) -> Dict[str, Any]:
        base_prompt = f"""
Return ONLY valid JSON.

Task: planning
Create a compact plan for a playable game system.

Input brief:
{game_brief}

Output JSON schema:
{{
  "request_id": "string",
  "genre": "string",
  "mechanic": "string",
  "core_loop": ["string"],
  "controls": {{"keyboard": ["string"], "mouse": ["string"]}},
  "entities": ["string"],
  "win_condition": "string",
  "lose_condition": "string",
  "asset_requirements": ["string"],
  "technical_targets": {{"js": "string", "python": "string"}},
  "notes": ["string"]
}}

STRICT RULES:
- Return strict JSON only
- Use ONLY these assets: player.png, enemy.png, background.png, ui_panel.png
- Do NOT invent new asset names
- Keep game simple
"""

        self.logger.info("Planner started")
        self.logger.info("Input brief: %s", game_brief)

        required_keys = [
            "genre",
            "mechanic",
            "core_loop",
            "controls",
            "entities",
            "win_condition",
            "lose_condition",
            "asset_requirements",
            "technical_targets",
            "notes",
        ]

        fallback_plan = {
            "genre": "arcade",
            "mechanic": "collect and avoid",
            "core_loop": ["move", "collect", "avoid"],
            "controls": {
                "keyboard": ["left", "right", "up", "down"],
                "mouse": [],
            },
            "entities": ["player", "enemy"],
            "win_condition": "score >= 10",
            "lose_condition": "hit enemy",
            "asset_requirements": [
                "player.png",
                "enemy.png",
                "background.png",
                "ui_panel.png",
            ],
            "technical_targets": {
                "js": "canvas",
                "python": "pygame",
            },
            "notes": ["fallback plan"],
        }

        for attempt in range(2):
            try:
                self.logger.info("Attempt %s generating plan", attempt + 1)

                plan = self.llm.generate_json("planning", base_prompt)

                if not isinstance(plan, dict):
                    raise ValueError("Output is not a valid JSON object")

                missing_keys = [k for k in required_keys if k not in plan]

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

                safe_plan = fallback_plan.copy()
                safe_plan.update(plan)

                safe_plan["asset_requirements"] = fallback_plan["asset_requirements"]
                safe_plan.pop("request_id", None)

                self.logger.info("Planner success")
                self.logger.info("Output: %s", json.dumps(safe_plan, indent=2))

                return safe_plan

            except Exception as e:
                self.logger.error("Attempt %s failed: %s", attempt + 1, e)

                base_prompt += f"""

ERROR:
Previous output was INVALID.

Issue:
{str(e)}

Fix the problem and return COMPLETE valid JSON.
Make sure ALL required keys are present.
"""

        self.logger.error("All attempts failed. Using fallback plan")
        return fallback_plan