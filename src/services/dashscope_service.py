import httpx
from typing import Optional, Dict, Any, List
from datetime import datetime
from src.core.config import settings
from src.core.logger import get_logger

logger = get_logger("dashscope_service")


class DashScopeService:
    def __init__(self):
        self.api_key = settings.DASHSCOPE_API_KEY
        self.api_base = settings.OPENAI_API_BASE
        self.model_name = settings.MODEL_NAME
        self.max_tokens = settings.MAX_TOKENS
        self._cache: Dict[str, Any] = {}

    async def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        use_cache: bool = True
    ) -> str:
        cache_key = f"{prompt[:100]}:{system_prompt}:{temperature}"
        if use_cache and cache_key in self._cache:
            logger.info("Using cached response", cache_key=cache_key[:50])
            return self._cache[cache_key]

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        payload = {
            "model": self.model_name,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens or self.max_tokens
        }

        try:
            async with httpx.AsyncClient(timeout=120.0) as client:
                response = await client.post(
                    f"{self.api_base}/chat/completions",
                    headers=headers,
                    json=payload
                )
                response.raise_for_status()
                result = response.json()

                content = result["choices"][0]["message"]["content"]

                if use_cache:
                    self._cache[cache_key] = content

                logger.info(
                    "LLM generation completed",
                    model=self.model_name,
                    prompt_length=len(prompt),
                    response_length=len(content)
                )

                return content

        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP error occurred: {e.response.status_code}", error=str(e))
            raise
        except Exception as e:
            logger.error(f"LLM generation failed: {str(e)}")
            raise

    async def generate_structured(
        self,
        prompt: str,
        system_prompt: str,
        response_format: Dict[str, Any]
    ) -> Dict[str, Any]:
        full_system = f"{system_prompt}\n\n请严格按照以下JSON格式返回：\n{response_format}"
        response = await self.generate(full_system, temperature=0.3, use_cache=False)
        import json
        try:
            if "```json" in response:
                response = response.split("```json")[1].split("```")[0]
            elif "```" in response:
                response = response.split("```")[1].split("```")[0]
            return json.loads(response.strip())
        except json.JSONDecodeError:
            logger.error("Failed to parse structured response", response=response[:200])
            raise

    async def batch_generate(
        self,
        prompts: List[Dict[str, str]],
        system_prompt: Optional[str] = None
    ) -> List[str]:
        tasks = [
            self.generate(
                prompt=item["prompt"],
                system_prompt=system_prompt or item.get("system_prompt")
            )
            for item in prompts
        ]
        import asyncio
        return await asyncio.gather(*tasks)


dashscope_service = DashScopeService()
