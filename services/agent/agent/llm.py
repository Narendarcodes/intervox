"""Chat completions in JSON mode over aiohttp (Mistral, Groq or any OpenAI-compatible
endpoint; the URL comes from config). The key is never logged or raised."""

import aiohttp

URL = "https://api.mistral.ai/v1/chat/completions"


class LLMError(RuntimeError):
    pass


def mistral_call(api_key: str, model: str, url: str = URL):
    async def call(messages: list[dict]) -> str:
        body = {
            "model": model,
            "messages": messages,
            "response_format": {"type": "json_object"},
            "max_tokens": 120,
            "temperature": 0.2,
        }
        if "gpt-oss" in model:  # reasoning model: its thinking counts against max_tokens
            body.update(max_tokens=500, reasoning_effort="low")
        headers = {"Authorization": f"Bearer {api_key}"}
        async with aiohttp.ClientSession() as s, s.post(url, json=body, headers=headers) as r:
            if r.status != 200:
                raise LLMError(f"llm http {r.status}")
            data = await r.json()
        return data["choices"][0]["message"]["content"]

    return call
