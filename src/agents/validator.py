import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import List, Dict, Any


class Validator:
    def __init__(self):
        self.python_exe = sys.executable

    # =====================
    # ASSET VALIDATION
    # =====================
    def validate_assets(self, assets_manifest: List[Dict[str, Any]], assets_dir: str) -> dict:
        base = Path(assets_dir)
        checks = []

        for asset in assets_manifest:
            filename = asset.get("filename") or asset.get("path") or ""
            path = base / filename if filename else base

            checks.append({
                "name": asset.get("name", filename),
                "filename": filename,
                "exists": path.exists(),
                "path": str(path),
            })

        all_ok = all(item["exists"] for item in checks) if checks else False

        return {
            "target": "assets",
            "exists": base.exists(),
            "checks": checks,
            "runtime_ok": all_ok,
            "error": None if all_ok else "Missing assets",
        }

    # =====================
    # JS VALIDATION (UPDATED 🔥)
    # =====================
    def validate_js(self, js_file: str) -> dict:
        p = Path(js_file)

        result = {
            "target": "js",
            "exists": p.exists(),
            "syntax_ok": False,
            "runtime_ok": False,
            "error": None,
        }

        if not p.exists():
            result["error"] = "JS file missing"
            return result

        text = p.read_text(encoding="utf-8", errors="ignore").lower()

        # Basic checks
        has_canvas = "<canvas" in text
        has_script = "<script" in text
        has_loop = "requestanimationframe" in text or "setinterval" in text

        result["syntax_ok"] = has_canvas and has_script

        if not result["syntax_ok"]:
            result["error"] = "Invalid HTML structure"
            return result

        # Node syntax check
        node = shutil.which("node")
        if node:
            try:
                scripts = re.findall(r"<script[^>]*>(.*?)</script>", text, re.DOTALL)
                if scripts:
                    temp_js = p.parent / "_temp.js"
                    temp_js.write_text("\n".join(scripts), encoding="utf-8")

                    subprocess.run(
                        [node, "--check", str(temp_js)],
                        check=True,
                        capture_output=True,
                        text=True,
                        timeout=10,
                    )

                    temp_js.unlink(missing_ok=True)

            except Exception as e:
                result["error"] = f"JS syntax error: {e}"
                return result

        # 🔥 Playwright runtime execution
        try:
            from playwright.sync_api import sync_playwright

            errors = []
            page_errors = []

            with sync_playwright() as p_browser:
                browser = p_browser.chromium.launch(headless=True)
                page = browser.new_page()

                page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
                page.on("pageerror", lambda e: page_errors.append(str(e)))

                page.goto(p.resolve().as_uri(), timeout=15000)
                page.wait_for_timeout(2000)

                browser.close()

            if errors or page_errors:
                result["error"] = "\n".join(errors + page_errors)
                return result

            result["runtime_ok"] = True
            return result

        except Exception as e:
            result["error"] = f"Playwright error: {e}"
            return result

    # =====================
    # PYTHON VALIDATION
    # =====================
    def validate_python(self, py_file: str) -> dict:
        p = Path(py_file)

        result = {
            "target": "python",
            "exists": p.exists(),
            "syntax_ok": False,
            "runtime_ok": False,
            "smoke_test_ok": False,
            "error": None,
        }

        if not p.exists():
            result["error"] = "Python file missing"
            return result

        # Syntax check
        try:
            source = p.read_text(encoding="utf-8")
            compile(source, str(p), "exec")
            result["syntax_ok"] = True
        except Exception as e:
            result["error"] = f"Syntax error: {e}"
            return result

        # Compile check
        try:
            subprocess.run(
                [self.python_exe, "-m", "py_compile", str(p)],
                check=True,
                capture_output=True,
                timeout=10,
            )
            result["runtime_ok"] = True
        except Exception as e:
            result["error"] = f"Compile error: {e}"
            return result

        # 🔥 Runtime test
        try:
            env = os.environ.copy()
            env["SDL_VIDEODRIVER"] = "dummy"

            subprocess.run(
                [self.python_exe, str(p), "--smoke-test"],
                check=True,
                capture_output=True,
                timeout=10,
                env=env,
            )

            result["smoke_test_ok"] = True

        except Exception as e:
            result["error"] = f"Runtime error: {e}"

        return result