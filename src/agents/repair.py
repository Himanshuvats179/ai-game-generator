import json
import logging
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, Tuple

from src.llm import LLMRouter


class RepairAgent:
    def __init__(self):
        self.llm = LLMRouter()
        self.logs_dir = Path("artifacts/logs")
        self.logs_dir.mkdir(parents=True, exist_ok=True)

        self.logger = logging.getLogger("RepairAgent")
        self.logger.setLevel(logging.INFO)

        if not self.logger.handlers:
            handler = logging.FileHandler(self.logs_dir / "repair_agent.log", encoding="utf-8")
            formatter = logging.Formatter("%(asctime)s | %(levelname)s | %(message)s")
            handler.setFormatter(formatter)
            self.logger.addHandler(handler)

    def _load_relevant_logs(self) -> Dict[str, Any]:
        collected: Dict[str, Any] = {}

        for name in [
            "plan.json",
            "design.json",
            "assets.json",
            "validation.json",
            "repair_history.json",
            "final_result.json",
            "repair_runtime.json",
        ]:
            path = self.logs_dir / name
            if path.exists():
                try:
                    collected[name] = json.loads(path.read_text(encoding="utf-8"))
                except Exception:
                    try:
                        collected[name] = path.read_text(encoding="utf-8")
                    except Exception:
                        collected[name] = ""

        return collected

    def _run_python(self, file_path: str) -> Tuple[bool, str]:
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
                return False, details

            return True, "OK"

        except subprocess.TimeoutExpired:
            return False, "Python smoke test timed out"
        except Exception as e:
            return False, str(e)

    def _run_js(self, file_path: str) -> Tuple[bool, str]:
        path = Path(file_path)

        if not path.exists():
            return False, f"JS file not found: {file_path}"

        content = path.read_text(encoding="utf-8", errors="ignore").lower()

        if "<canvas" not in content:
            return False, "Missing canvas element"
        if "requestanimationframe" not in content:
            return False, "Missing game loop"
        if "addeventlistener" not in content and "keydown" not in content and "keyup" not in content:
            return False, "Missing input handling"

        try:
            from playwright.sync_api import sync_playwright
        except Exception:
            return True, "Playwright not installed, static validation only"

        errors = []
        page_errors = []

        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True)
                page = browser.new_page()

                def on_console(msg):
                    if msg.type == "error":
                        errors.append(msg.text)

                def on_page_error(exc):
                    page_errors.append(str(exc))

                page.on("console", on_console)
                page.on("pageerror", on_page_error)

                page.goto(path.resolve().as_uri(), wait_until="load", timeout=15000)
                page.wait_for_timeout(2500)

                browser.close()

            if errors or page_errors:
                combined = "\n".join(errors + page_errors)
                return False, combined

            return True, "OK"

        except Exception as e:
            return False, str(e)

    def _log(self, data: Dict[str, Any]):
        path = self.logs_dir / "repair_runtime.json"

        if path.exists():
            try:
                existing = json.loads(path.read_text(encoding="utf-8"))
                if not isinstance(existing, list):
                    existing = [existing]
            except Exception:
                existing = []
        else:
            existing = []

        existing.append(data)
        path.write_text(json.dumps(existing, indent=2), encoding="utf-8")

    def run(self, design: dict, failure_report: dict, target: str, file_path: str, brief: str = "") -> str:
        logs = self._load_relevant_logs()
        max_attempts = 5
        current_path = Path(file_path)
        last_error = "Unknown"

        for attempt in range(max_attempts):
            self.logger.info("Repair attempt %s for target=%s", attempt + 1, target)

            if target == "python":
                ok, error = self._run_python(str(current_path))
            else:
                ok, error = self._run_js(str(current_path))

            if ok:
                self._log({
                    "attempt": attempt + 1,
                    "target": target,
                    "status": "success",
                    "message": "Code runs successfully",
                    "file_path": str(current_path),
                })
                self.logger.info("Repair succeeded on attempt %s", attempt + 1)
                return current_path.read_text(encoding="utf-8")

            last_error = error
            self._log({
                "attempt": attempt + 1,
                "target": target,
                "status": "failed",
                "error": error,
                "file_path": str(current_path),
            })

            self.logger.error("Repair attempt %s failed: %s", attempt + 1, error)

            prompt = f"""
Return ONLY valid code.

Task: repair
Fix the generated {target} game.

Original brief:
{brief}

Design:
{json.dumps(design, indent=2)}

Failure report:
{json.dumps(failure_report, indent=2)}

Runtime error:
{error}

Relevant logs:
{json.dumps(logs, indent=2)[:20000]}

STRICT REQUIREMENTS:
- Fix the error
- Keep working logic intact
- Do not break asset paths
- Ensure smoke-test passes
- Return FULL corrected file
"""

            raw = self.llm.generate("repair", prompt)
            fixed_code = self.llm.clean_text_response(raw)

            current_path.write_text(fixed_code, encoding="utf-8")

        self._log({
            "attempt": max_attempts,
            "target": target,
            "status": "failed_final",
            "error": last_error,
            "file_path": str(current_path),
        })

        self.logger.error("All repair attempts failed for target=%s", target)
        return current_path.read_text(encoding="utf-8")