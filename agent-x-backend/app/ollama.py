import json
from urllib import error, request

from .config import get_settings


class OllamaError(RuntimeError):
    pass


class OllamaClient:
    def __init__(self) -> None:
        settings = get_settings()
        self.base_url = settings.ollama_base_url.rstrip("/")
        self.model = settings.ollama_model

    def health(self) -> tuple[bool, str]:
        try:
            with request.urlopen(f"{self.base_url}/api/tags", timeout=3) as response:
                data = json.loads(response.read().decode("utf-8"))
            models = {item.get("name") for item in data.get("models", [])}
            if self.model in models:
                return True, ""
            return False, f"Model {self.model} was not found in Ollama."
        except Exception as exc:
            return False, str(exc)

    def generate(self, prompt: str) -> str:
        payload = json.dumps(
            {
                "model": self.model,
                "prompt": prompt,
                "stream": False,
                "options": {
                    "temperature": 0.8,
                    "top_p": 0.9,
                    "num_ctx": 4096,
                },
            }
        ).encode("utf-8")
        req = request.Request(
            f"{self.base_url}/api/generate",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with request.urlopen(req, timeout=120) as response:
                data = json.loads(response.read().decode("utf-8"))
            return data.get("response", "").strip()
        except error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")
            raise OllamaError(f"Ollama returned {exc.code}: {detail}") from exc
        except Exception as exc:
            raise OllamaError(str(exc)) from exc
