"""Poe API provider implementation (OpenAI-compatible endpoint)."""

import httpx
from typing import List, Dict, Any
from .base import LLMProvider
from ..settings import get_settings


class PoeProvider(LLMProvider):
    """Poe API provider - accesses hundreds of models via a single API key.
    
    Poe provides an OpenAI-compatible API at https://api.poe.com/v1
    Uses subscription points, no per-model API keys needed.
    """

    BASE_URL = "https://api.poe.com/v1"

    def _get_api_key(self) -> str:
        settings = get_settings()
        return settings.poe_api_key or ""

    async def query(self, model_id: str, messages: List[Dict[str, str]], timeout: float = 120.0, temperature: float = 0.7) -> Dict[str, Any]:
        api_key = self._get_api_key()
        if not api_key:
            return {"error": True, "error_message": "Poe API key not configured"}

        model = model_id.removeprefix("poe:")

        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                response = await client.post(
                    f"{self.BASE_URL}/chat/completions",
                    headers={
                        "Authorization": f"Bearer {api_key}",
                        "Content-Type": "application/json"
                    },
                    json={
                        "model": model,
                        "messages": messages,
                        "temperature": temperature,
                        "stream": False
                    }
                )

                if response.status_code == 429:
                    return {
                        "error": True,
                        "error_message": "Poe rate limit reached or subscription points exhausted"
                    }

                if response.status_code != 200:
                    error_text = response.text[:300]
                    return {
                        "error": True,
                        "error_message": f"Poe API error: {response.status_code} - {error_text}"
                    }

                data = response.json()
                content = data["choices"][0]["message"]["content"]
                return {"content": content, "error": False}

        except httpx.TimeoutException:
            return {"error": True, "error_message": "Poe API request timed out"}
        except Exception as e:
            return {"error": True, "error_message": str(e)}

    async def get_models(self) -> List[Dict[str, Any]]:
        api_key = self._get_api_key()
        if not api_key:
            return []

        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                response = await client.get(
                    f"{self.BASE_URL}/models",
                    headers={"Authorization": f"Bearer {api_key}"}
                )

                if response.status_code != 200:
                    return self._get_fallback_models()

                data = response.json()
                models = []

                excluded_terms = [
                    "embed", "tts", "dall-e", "whisper", "audio",
                    "transcribe", "sora", "image", "video", "music"
                ]

                for model in data.get("data", []):
                    model_id = model.get("id", "")
                    mid_lower = model_id.lower()

                    if any(term in mid_lower for term in excluded_terms):
                        continue

                    arch = model.get("architecture", {})
                    input_mod = arch.get("input_modalities", [])
                    output_mod = arch.get("output_modalities", [])
                    if output_mod and "text" not in output_mod:
                        continue

                    description = model.get("description", "")
                    display_name = model_id

                    models.append({
                        "id": f"poe:{model_id}",
                        "name": f"{display_name} [Poe]",
                        "provider": "Poe",
                        "description": description[:100] if description else "",
                    })

                if models:
                    return sorted(models, key=lambda x: x["name"].lower())

                return self._get_fallback_models()

        except Exception:
            return self._get_fallback_models()

    def _get_fallback_models(self) -> List[Dict[str, Any]]:
        """Known popular models on Poe as fallback."""
        fallback = [
            "GPT-4o", "GPT-4o-Mini", "GPT-5",
            "Claude-Sonnet-4", "Claude-Haiku-4.5",
            "Gemini-2.5-Pro", "Gemini-2.5-Flash",
            "Grok-3", "Grok-3-Mini",
            "DeepSeek-R1", "DeepSeek-V3",
            "Llama-4-Maverick",
        ]
        return [
            {
                "id": f"poe:{name}",
                "name": f"{name} [Poe]",
                "provider": "Poe",
            }
            for name in fallback
        ]

    async def validate_key(self, api_key: str) -> Dict[str, Any]:
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(
                    f"{self.BASE_URL}/models",
                    headers={"Authorization": f"Bearer {api_key}"}
                )

                if response.status_code == 200:
                    data = response.json()
                    model_count = len(data.get("data", []))
                    return {
                        "success": True,
                        "message": f"API key is valid. {model_count} models available."
                    }
                elif response.status_code == 401:
                    return {"success": False, "message": "Invalid API key"}
                else:
                    return {"success": False, "message": f"Poe API error: {response.status_code}"}
        except Exception as e:
            return {"success": False, "message": str(e)}
