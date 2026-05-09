import json
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from src.agents.code_builder import CodeBuilder
from src.agents.designer import Designer
from src.agents.planner import Planner
from src.agents.repair import RepairAgent
from src.agents.validator import Validator


class Orchestrator:
    def __init__(self, base_dir: str = "artifacts", max_repairs: int = 2):
        self.project_root = Path(__file__).resolve().parents[1]

        base_path = Path(base_dir)

        if base_path.is_absolute():
            self.base_dir = base_path
        else:
            self.base_dir = self.project_root / base_path

        self.assets_dir = self.base_dir / "assets"
        self.games_js_dir = self.base_dir / "games" / "js"
        self.games_py_dir = self.base_dir / "games" / "python"
        self.logs_dir = self.base_dir / "logs"

        self.max_repairs = max_repairs

        self.planner = Planner()
        self.designer = Designer()
        self.builder = CodeBuilder()
        self.validator = Validator()
        self.repair = RepairAgent()

        self._ensure_dirs()

    def _ensure_dirs(self) -> None:
        self.assets_dir.mkdir(parents=True, exist_ok=True)
        self.games_js_dir.mkdir(parents=True, exist_ok=True)
        self.games_py_dir.mkdir(parents=True, exist_ok=True)
        self.logs_dir.mkdir(parents=True, exist_ok=True)

    def _now(self) -> str:
        return datetime.now(timezone.utc).isoformat()

    def _stamp(self) -> float:
        return time.perf_counter()

    def _elapsed_ms(self, start: float) -> int:
        return int((time.perf_counter() - start) * 1000)

    def _write_json(self, filename: str, data: Dict[str, Any]) -> None:
        path = self.logs_dir / filename
        path.write_text(json.dumps(data, indent=2), encoding="utf-8")

    def _append_json(self, filename: str, entry: Dict[str, Any]) -> None:
        path = self.logs_dir / filename
        existing: List[Dict[str, Any]] = []

        if path.exists():
            try:
                loaded = json.loads(path.read_text(encoding="utf-8"))
                if isinstance(loaded, list):
                    existing = loaded
                else:
                    existing = [loaded]
            except Exception:
                existing = []

        existing.append(entry)
        path.write_text(json.dumps(existing, indent=2), encoding="utf-8")

    def validate_against_schema(self, result: Dict[str, Any]) -> bool:
        """
        Validates final output against schema/game_build_result.schema.json.
        If jsonschema or schema file is unavailable, validation is skipped.
        """
        schema_path = Path("schema/game_build_result.schema.json")

        if not schema_path.exists():
            self._append_json("schema_validation.json", {
                "status": "skipped",
                "reason": "schema file not found",
                "path": str(schema_path),
                "timestamp": self._now(),
            })
            return True

        try:
            import jsonschema
            from jsonschema import validate
        except Exception as exc:
            self._append_json("schema_validation.json", {
                "status": "skipped",
                "reason": f"jsonschema unavailable: {exc}",
                "path": str(schema_path),
                "timestamp": self._now(),
            })
            return True

        try:
            schema = json.loads(schema_path.read_text(encoding="utf-8"))
            validate(instance=result, schema=schema)
            self._append_json("schema_validation.json", {
                "status": "passed",
                "path": str(schema_path),
                "timestamp": self._now(),
            })
            return True
        except Exception as exc:
            self._append_json("schema_validation.json", {
                "status": "failed",
                "path": str(schema_path),
                "error": str(exc),
                "timestamp": self._now(),
            })
            return False

    def _generate_assets(self, design: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Local procedural assets using Pillow.
        Creates simple placeholder PNGs for player, enemy, background, and UI.
        Falls back to text placeholders if Pillow is unavailable.
        """
        manifest: List[Dict[str, Any]] = []
        started = self._stamp()

        try:
            from PIL import Image, ImageDraw
        except Exception as exc:
            # Fallback: create text placeholders if Pillow is unavailable.
            for name, filename in [
                ("player", "player.txt"),
                ("enemy", "enemy.txt"),
                ("background", "background.txt"),
                ("ui_panel", "ui_panel.txt"),
            ]:
                p = self.assets_dir / filename
                p.write_text(f"Placeholder asset for {name}\n", encoding="utf-8")
                manifest.append({
                    "name": name,
                    "type": "placeholder",
                    "filename": filename,
                    "path": str(p),
                    "prompt": "local procedural fallback",
                    "status": "fallback",
                })

            self._write_json("assets.json", {
                "stage": "asset_builder",
                "started_at": self._now(),
                "duration_ms": self._elapsed_ms(started),
                "assets": manifest,
                "note": f"Pillow unavailable: {exc}",
            })
            return manifest

        def save_png(filename: str, img: "Image.Image") -> str:
            path = self.assets_dir / filename
            img.save(path)
            return str(path)

        # Player sprite
        img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        d.polygon([(32, 8), (54, 52), (10, 52)], fill=(80, 180, 255, 255))
        d.ellipse((22, 20, 42, 40), fill=(255, 255, 255, 220))
        manifest.append({
            "name": "player",
            "type": "sprite",
            "filename": "player.png",
            "path": save_png("player.png", img),
            "prompt": "simple top-down player sprite",
            "status": "ok",
        })

        # Enemy sprite
        img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        d.ellipse((10, 10, 54, 54), fill=(255, 80, 80, 255))
        d.line((18, 18, 46, 46), fill=(255, 255, 255, 220), width=6)
        d.line((46, 18, 18, 46), fill=(255, 255, 255, 220), width=6)
        manifest.append({
            "name": "enemy",
            "type": "sprite",
            "filename": "enemy.png",
            "path": save_png("enemy.png", img),
            "prompt": "simple enemy sprite",
            "status": "ok",
        })

        # Background tile
        img = Image.new("RGBA", (128, 128), (28, 34, 44, 255))
        d = ImageDraw.Draw(img)
        for x in range(0, 128, 16):
            d.line((x, 0, x, 127), fill=(55, 64, 78, 255), width=1)
        for y in range(0, 128, 16):
            d.line((0, y, 127, y), fill=(55, 64, 78, 255), width=1)
        d.rectangle((18, 18, 110, 110), outline=(90, 120, 160, 255), width=3)
        manifest.append({
            "name": "background",
            "type": "tile",
            "filename": "background.png",
            "path": save_png("background.png", img),
            "prompt": "simple tiled background",
            "status": "ok",
        })

        # UI panel
        img = Image.new("RGBA", (256, 80), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        d.rounded_rectangle(
            (4, 4, 252, 76),
            radius=12,
            fill=(20, 24, 32, 235),
            outline=(120, 160, 220, 255),
            width=2,
        )
        d.rectangle((12, 16, 244, 24), fill=(90, 120, 160, 180))
        manifest.append({
            "name": "ui_panel",
            "type": "ui",
            "filename": "ui_panel.png",
            "path": save_png("ui_panel.png", img),
            "prompt": "simple UI panel asset",
            "status": "ok",
        })

        self._write_json("assets.json", {
            "stage": "asset_builder",
            "started_at": self._now(),
            "duration_ms": self._elapsed_ms(started),
            "assets": manifest,
        })
        return manifest

    def _failed_target(
        self,
        js_validation: Dict[str, Any],
        py_validation: Dict[str, Any],
        assets_validation: Dict[str, Any],
    ) -> Optional[str]:
        if not js_validation.get("runtime_ok", False):
            return "javascript"
        if not py_validation.get("runtime_ok", False):
            return "python"
        if not assets_validation.get("runtime_ok", False):
            return "assets"
        return None

    def _repair_target(
        self,
        target: str,
        design: Dict[str, Any],
        failure_report: Dict[str, Any],
        artifact_path: Optional[str],
        brief: str,
    ) -> Optional[str]:
        """
        Supports multiple RepairAgent signatures.
        If the agent returns code as a string, this method returns that string.
        If it mutates files in place, it returns None.
        """
        candidates = [
            lambda: self.repair.run(design, failure_report, target, brief=brief),
            lambda: self.repair.run(design, failure_report, target, artifact_path, brief),
            lambda: self.repair.run(design, failure_report, target, artifact_path),
            lambda: self.repair.run(design, failure_report, target),
        ]

        last_exc: Optional[Exception] = None
        for call in candidates:
            try:
                result = call()
                if isinstance(result, str):
                    return result
                if isinstance(result, dict):
                    for key in ("code", "content", "result", "output"):
                        if isinstance(result.get(key), str):
                            return result[key]
                return None
            except TypeError as exc:
                last_exc = exc
                continue

        if last_exc:
            raise last_exc
        return None

    def run(self, game_brief: str) -> Dict[str, Any]:
        request_id = str(uuid.uuid4())
        pipeline_started = self._stamp()
        stage_times: List[Dict[str, Any]] = []

        # Stage 1: plan
        t = self._stamp()
        plan = self.planner.run(game_brief)
        plan.setdefault("request_id", request_id)
        self._write_json("plan.json", {
            "stage": "planner",
            "request_id": request_id,
            "started_at": self._now(),
            "duration_ms": self._elapsed_ms(t),
            "input": game_brief,
            "output": plan,
        })
        stage_times.append({"stage": "planner", "duration_ms": self._elapsed_ms(t)})

        # Stage 2: design
        t = self._stamp()
        design = self.designer.run(plan)
        self._write_json("design.json", {
            "stage": "designer",
            "request_id": request_id,
            "started_at": self._now(),
            "duration_ms": self._elapsed_ms(t),
            "input": plan,
            "output": design,
        })
        stage_times.append({"stage": "designer", "duration_ms": self._elapsed_ms(t)})

        # Stage 3: local asset generation
        t = self._stamp()
        assets = self._generate_assets(design)
        self._write_json("assets_manifest.json", {
            "stage": "asset_builder",
            "request_id": request_id,
            "started_at": self._now(),
            "duration_ms": self._elapsed_ms(t),
            "assets": assets,
        })
        stage_times.append({"stage": "asset_builder", "duration_ms": self._elapsed_ms(t)})

        # Stage 4: build JS + Python
        t = self._stamp()
        js_file = self.builder.build_js(design, str(self.games_js_dir))
        py_file = self.builder.build_python(design, str(self.games_py_dir))
        self._write_json("builds.json", {
            "stage": "code_builder",
            "request_id": request_id,
            "javascript": js_file,
            "python": py_file,
            "started_at": self._now(),
            "duration_ms": self._elapsed_ms(t),
        })
        stage_times.append({"stage": "code_builder", "duration_ms": self._elapsed_ms(t)})

        # Stage 5: validation
        t = self._stamp()
        js_validation = self.validator.validate_js(js_file)
        py_validation = self.validator.validate_python(py_file)
        assets_validation = self.validator.validate_assets(assets, str(self.assets_dir))

        validation = {
            "javascript": js_validation,
            "python": py_validation,
            "assets": assets_validation,
        }

        self._write_json("validation.json", {
            "stage": "validator",
            "request_id": request_id,
            "started_at": self._now(),
            "duration_ms": self._elapsed_ms(t),
            "output": validation,
        })
        stage_times.append({"stage": "validator", "duration_ms": self._elapsed_ms(t)})

        # Stage 6: bounded repair loop
        repair_history: List[Dict[str, Any]] = []
        repairs_used = 0
        target = self._failed_target(js_validation, py_validation, assets_validation)

        while target and repairs_used < self.max_repairs:
            repairs_used += 1
            repair_start = self._stamp()

            failure_report = {
                "target": target,
                "javascript": js_validation,
                "python": py_validation,
                "assets": assets_validation,
                "note": "Repair only the failing target and keep successful artifacts intact.",
            }

            self._append_json("repair_history.json", {
                "attempt": repairs_used,
                "target": target,
                "failure_report": failure_report,
                "started_at": self._now(),
            })

            if target == "javascript":
                repaired = self._repair_target(target, design, failure_report, js_file, game_brief)
                if isinstance(repaired, str) and repaired.strip():
                    Path(js_file).write_text(repaired, encoding="utf-8")
                js_validation = self.validator.validate_js(js_file)

            elif target == "python":
                repaired = self._repair_target(target, design, failure_report, py_file, game_brief)
                if isinstance(repaired, str) and repaired.strip():
                    Path(py_file).write_text(repaired, encoding="utf-8")
                py_validation = self.validator.validate_python(py_file)

            elif target == "assets":
                assets = self._generate_assets(design)
                assets_validation = self.validator.validate_assets(assets, str(self.assets_dir))

            repair_entry = {
                "attempt": repairs_used,
                "target": target,
                "duration_ms": self._elapsed_ms(repair_start),
                "result": {
                    "javascript": js_validation,
                    "python": py_validation,
                    "assets": assets_validation,
                },
            }
            repair_history.append(repair_entry)

            self._append_json("repair_history.json", {
                "attempt": repairs_used,
                "target": target,
                "result": repair_entry["result"],
                "finished_at": self._now(),
            })

            target = self._failed_target(js_validation, py_validation, assets_validation)

        # Final status
        all_ok = all([
            js_validation.get("runtime_ok", False),
            py_validation.get("runtime_ok", False),
            assets_validation.get("runtime_ok", False),
        ])

        if all_ok:
            status = "success"
        elif js_validation.get("syntax_ok", False) or py_validation.get("syntax_ok", False):
            status = "partial_success"
        else:
            status = "failed"

        final_result = {
            "request_id": request_id,
            "game_brief": game_brief,
            "engine_targets": ["javascript", "python"],
            "design_spec": design,
            "assets": assets,
            "builds": {
                "javascript": {
                    "file": js_file,
                    "validation": js_validation,
                },
                "python": {
                    "file": py_file,
                    "validation": py_validation,
                },
            },
            "validation": {
                "javascript": js_validation,
                "python": py_validation,
                "assets": assets_validation,
            },
            "repairs": repair_history,
            "stage_times": stage_times,
            "status": status,
            "started_at": datetime.now(timezone.utc).isoformat(),
            "finished_at": self._now(),
            "total_duration_ms": self._elapsed_ms(pipeline_started),
        }

        self._write_json("final_result.json", final_result)
        self.validate_against_schema(final_result)
        return final_result