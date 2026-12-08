"""Connection to our own language model server (OpenAI-compatible, for example vLLM or Ollama)."""

from typing import Any
from urllib.parse import urlsplit

import httpx

from agent.neha import ModelError, Reply, ToolCall


def checked(url: str) -> str:
    """Callers' words may only go to our own server: https, or this computer."""
    parts = urlsplit(url)
    local = parts.hostname in ("127.0.0.1", "localhost", "::1")
    if not parts.hostname or parts.username or parts.scheme not in ("https", "http"):
        raise ValueError("JNN_LLM_URL is wrong")
    if parts.scheme == "http" and not local:
        raise ValueError("JNN_LLM_URL must use https")
    return url.rstrip("/")


class ModelServer:
    def __init__(
        self,
        client: httpx.AsyncClient,
        url: str,
        model: str,
        key: str = "",
        headers: dict[str, str] | None = None,
        seconds: float | None = None,
    ) -> None:
        self._client, self._url, self._model = client, checked(url), model
        self._seconds = seconds  # None: the client's own wait
        self._headers = headers or ({"Authorization": f"Bearer {key}"} if key else {})

    async def ask(self, messages: list[dict[str, Any]], tools: list[dict[str, Any]]) -> Reply:
        body = {
            "model": self._model,
            "messages": messages,
            "tools": tools,
            "temperature": 0.2,
            "max_tokens": 300,
        }
        try:
            answer = await self._client.post(
                f"{self._url}/chat/completions",
                json=body,
                headers=self._headers,
                timeout=self._seconds if self._seconds else httpx.USE_CLIENT_DEFAULT,
            )
            if not answer.is_success:
                raise ModelError(f"status {answer.status_code}")
            message = answer.json()["choices"][0]["message"]
            calls = [
                ToolCall(str(c["id"]), str(c["function"]["name"]), str(c["function"]["arguments"]))
                for c in (message.get("tool_calls") or [])[:5]
            ]
            return Reply(str(message.get("content") or ""), calls)
        except httpx.HTTPError as error:
            raise ModelError(type(error).__name__) from None
        except (KeyError, IndexError, TypeError, ValueError):
            raise ModelError("bad answer") from None
