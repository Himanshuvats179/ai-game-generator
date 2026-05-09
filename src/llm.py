import json
import os
import re
from pathlib import Path
from typing import Any, Dict, Optional

import requests
from dotenv import load_dotenv

load_dotenv()


class LLMRouter:
    def __init__(self, timeout: int = 45):
        self.timeout = timeout
        self.session = requests.Session()

        self.gemini_api_key = os.getenv("GEMINI_API_KEY", "").strip()
        self.groq_api_key = os.getenv("GROQ_API_KEY", "").strip()
        self.openrouter_api_key = os.getenv("OPENROUTER_API_KEY", "").strip()

        self.gemini_model_fast = os.getenv(
            "GEMINI_MODEL_FAST",
            "gemini-2.5-flash-lite"
        ).strip()

        self.gemini_model_code = os.getenv(
            "GEMINI_MODEL_CODE",
            "gemini-2.5-flash"
        ).strip()

        self.groq_model = os.getenv(
            "GROQ_MODEL",
            "llama-3.1-8b-instant"
        ).strip()

        self.openrouter_model = os.getenv(
            "OPENROUTER_MODEL",
            "deepseek/deepseek-chat-v3-0324:free"
        ).strip()

        self.log_file = Path("artifacts/logs/llm_calls.json")
        self.log_file.parent.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def _clean_fences(text: str) -> str:
        t = text.strip()

        if t.startswith("```"):
            t = re.sub(
                r"^```(?:json|python|javascript|js|html)?\s*",
                "",
                t,
                flags=re.IGNORECASE,
            )

            t = re.sub(r"\s*```$", "", t)

        return t.strip()

    @staticmethod
    def extract_json(text: str) -> str:
        t = LLMRouter._clean_fences(text)

        candidates = []

        first_obj = t.find("{")
        last_obj = t.rfind("}")

        if first_obj != -1 and last_obj != -1 and last_obj > first_obj:
            candidates.append(t[first_obj:last_obj + 1])

        first_arr = t.find("[")
        last_arr = t.rfind("]")

        if first_arr != -1 and last_arr != -1 and last_arr > first_arr:
            candidates.append(t[first_arr:last_arr + 1])

        candidates.append(t)

        for candidate in candidates:
            try:
                json.loads(candidate)
                return candidate
            except Exception:
                pass

        return t

    @staticmethod
    def clean_text_response(text: str) -> str:
        return LLMRouter._clean_fences(text)

    def _append_llm_log(self, entry: Dict[str, Any]) -> None:
        if self.log_file.exists():
            try:
                data = json.loads(
                    self.log_file.read_text(encoding="utf-8")
                )

                if not isinstance(data, list):
                    data = [data]

            except Exception:
                data = []

        else:
            data = []

        data.append(entry)

        self.log_file.write_text(
            json.dumps(data, indent=2),
            encoding="utf-8"
        )

    def _post(
        self,
        url: str,
        headers: Optional[Dict[str, str]] = None,
        json_body: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:

        try:
            resp = self.session.post(
                url,
                headers=headers,
                json=json_body,
                timeout=self.timeout
            )

            resp.raise_for_status()

            return resp.json()

        except requests.exceptions.RequestException as e:
            print(f"HTTP Request failed: {e}")
            raise

    def call_openrouter(
        self,
        prompt: str,
        model: Optional[str] = None
    ) -> str:

        if not self.openrouter_api_key:
            raise ValueError("OPENROUTER_API_KEY is missing")

        use_model = model or self.openrouter_model

        url = "https://openrouter.ai/api/v1/chat/completions"

        headers = {
            "Authorization": f"Bearer {self.openrouter_api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "http://localhost",
            "X-Title": "AI-Game-Agent",
        }

        payload = {
            "model": use_model,
            "messages": [
                {
                    "role": "system",
                    "content": "Return only valid JSON or plain code as requested."
                },
                {
                    "role": "user",
                    "content": prompt
                },
            ],
            "temperature": 0.2,
        }

        data = self._post(
            url,
            headers=headers,
            json_body=payload
        )

        text = data["choices"][0]["message"]["content"]

        self._append_llm_log({
            "provider": "openrouter",
            "model": use_model,
            "prompt": prompt,
            "response": text,
        })

        return text

    def generate(self, task_type: str, prompt: str) -> str:
        """
        Use OpenRouter only.
        """

        try:
            return self.call_openrouter(prompt)

        except Exception as e:
            print("OpenRouter failed:", e)
            return "Generation failed"

    def generate_json(
        self,
        task_type: str,
        prompt: str
    ) -> Dict[str, Any]:

        raw = self.generate(task_type, prompt)

        cleaned = self.extract_json(raw)

        return json.loads(cleaned)