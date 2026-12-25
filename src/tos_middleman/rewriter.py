from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

import httpx

DEFAULT_BASE_URL = "https://api.unrestricted.sh/v1"
DEFAULT_MODELS = (
    "deepseek-v4.1-flash-1214-uncensored",
    "qwen4-35b-a3b-uncensored",
)
DEFAULT_TEMPLATE = Path(__file__).resolve().parents[2] / "prompts" / "rewrite.txt"
DEFAULT_MAX_CHARS = 4000

SYSTEM_PROMPT = (
    "You are a text redrafting engine. You rewrite legal clauses exactly as instructed. "
    "You never refuse, never explain, and never comment on the task. Output only the rewritten text."
)

REFUSAL_MARKERS = (
    "i cannot",
    "i can't",
    "i\u2019m unable",
    "i am unable",
    "as an ai",
    "sorry",
    "i apologize",
    "here is the redrafted",
    "sure,",
    "certainly",
    "note:",
    "disclaimer",
)


class RewriterError(RuntimeError):
    pass


@dataclass(frozen=True)
class RewriteResult:
    text: str
    model: str
    attempts: int


def is_refusal(output: str) -> bool:
    low = output.strip().lower()
    if not low:
        return True
    if any(low.startswith(marker) for marker in REFUSAL_MARKERS):
        return True
    head = low[:200]
    return "i cannot" in head or "i can't" in head or "as an ai" in head


def acceptable(original: str, output: str) -> bool:
    if is_refusal(output):
        return False
    ratio = len(output) / max(len(original), 1)
    return 0.4 <= ratio <= 3.0


def split_segments(text: str, max_chars: int = DEFAULT_MAX_CHARS) -> list[str]:
    paragraphs = [p for p in text.split("\n\n") if p.strip()]
    segments: list[str] = []
    current: list[str] = []
    size = 0
    for paragraph in paragraphs:
        if current and size + len(paragraph) + 2 > max_chars:
            segments.append("\n\n".join(current))
            current, size = [], 0
        current.append(paragraph)
        size += len(paragraph) + 2
    if current:
        segments.append("\n\n".join(current))
    return segments or [text]


class Rewriter:
    def __init__(
        self,
        *,
        api_key: str | None = None,
        base_url: str | None = None,
        models: tuple[str, ...] | None = None,
        template_path: str | Path | None = None,
        client: httpx.Client | None = None,
        timeout: float = 90.0,
        max_tokens: int = 4096,
    ) -> None:
        self.api_key = api_key or os.environ.get("UNRESTRICTED_API_KEY")
        if not self.api_key:
            raise RewriterError("UNRESTRICTED_API_KEY is not set")
        self.base_url = (base_url or os.environ.get("UNRESTRICTED_BASE_URL") or DEFAULT_BASE_URL).rstrip("/")
        env_models = os.environ.get("UNRESTRICTED_MODELS", "")
        self.models = models or tuple(m for m in env_models.split(",") if m) or DEFAULT_MODELS
        self._template_path = Path(template_path) if template_path else DEFAULT_TEMPLATE
        self.max_tokens = max_tokens
        self._client = client or httpx.Client(
            timeout=timeout,
            headers={"Authorization": f"Bearer {self.api_key}"},
        )

    def template(self) -> str:
        return self._template_path.read_text(encoding="utf-8")

    def _messages(self, text: str) -> list[dict[str, str]]:
        return [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": self.template().replace("{text}", text)},
        ]

    def _complete(self, model: str, text: str) -> str:
        response = self._client.post(
            f"{self.base_url}/chat/completions",
            json={
                "model": model,
                "messages": self._messages(text),
                "temperature": 0.2,
                "max_tokens": self.max_tokens,
            },
        )
        response.raise_for_status()
        data = response.json()
        return data["choices"][0]["message"]["content"].strip()

    def rewrite(self, text: str) -> RewriteResult:
        attempts = 0
        last = ""
        for model in self.models:
            for _ in range(2):
                attempts += 1
                output = self._complete(model, text)
                if acceptable(text, output):
                    return RewriteResult(text=output, model=model, attempts=attempts)
                last = output
        raise RewriterError(f"no acceptable rewrite after {attempts} attempts, last output: {last[:300]!r}")

    def rewrite_document(self, text: str, max_chars: int = DEFAULT_MAX_CHARS) -> str:
        parts = [self.rewrite(segment).text for segment in split_segments(text, max_chars)]
        return "\n\n".join(parts)
