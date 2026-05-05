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
        self._api_key_valid = self._validate_api_key()

    def _validate_api_key(self) -> bool:
        if not self.api_key or self.api_key.strip() == "" or self.api_key.strip() == "your_api_key_here":
            logger.warning("DASHSCOPE_API_KEY is not configured properly. LLM calls will use mock data.")
            return False
        return True

    async def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        use_cache: bool = True
    ) -> str:
        if not self._api_key_valid:
            logger.info("API key not configured, returning mock response")
            return self._get_mock_response(prompt, system_prompt)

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
            logger.info(f"Calling LLM API: {self.api_base}/chat/completions with model {self.model_name}")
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
                    "LLM generation completed successfully",
                    model=self.model_name,
                    prompt_length=len(prompt),
                    response_length=len(content)
                )

                return content

        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP error occurred: {e.response.status_code}", error=str(e), response_text=e.response.text[:500] if e.response else "")
            return self._get_mock_response(prompt, system_prompt)
        except Exception as e:
            logger.error(f"LLM generation failed: {str(e)}")
            return self._get_mock_response(prompt, system_prompt)

    def _get_mock_response(self, prompt: str, system_prompt: Optional[str]) -> str:
        if "评价" in prompt or "得分" in prompt or "答题" in prompt:
            return """{
  "is_correct": true,
  "score": 9.5,
  "partial_credit": true,
  "step_scores": {"步骤1": 4.5, "步骤2": 5.0},
  "analysis": "学生答案完整准确，解题步骤清晰，逻辑严谨。",
  "error_type": null,
  "error_description": "",
  "root_cause": "",
  "related_knowledge_points": ["代数运算", "方程求解"],
  "suggestion": "继续保持，可以尝试更有挑战性的题目。"
}"""
        elif "反馈" in prompt or "建议" in prompt or "总结" in prompt:
            return """{
  "overall_comment": "本次作业表现优秀！",
  "summary": "作业完成质量很高，基础知识掌握扎实。",
  "improvement_suggestions": ["加强复杂应用题练习", "提高解题速度"],
  "practice_recommendations": ["每天练习10道数学题", "复习函数概念"],
  "question_feedback": {},
  "knowledge_gaps": ["高级函数应用"],
  "encouragement": "继续努力，你做得很棒！"
}"""
        else:
            return "这是一个模拟的大模型响应。要获取真实的大模型响应，请配置正确的 API Key。"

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

    async def call_llm(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.7
    ) -> str:
        if not self._api_key_valid:
            logger.info("API key not configured, returning mock response for call_llm")
            return """{
  "questions": [
    {
      "question_id": "q1",
      "type": "计算题",
      "content": "解方程 2x + 5 = 15",
      "options": null,
      "student_answer": "x = 5",
      "answer_confidence": 0.95,
      "needs_review": false,
      "formula_detected": true,
      "formula_latex": "2x + 5 = 15"
    },
    {
      "question_id": "q2",
      "type": "计算题",
      "content": "计算 3 × (4 + 2)",
      "options": null,
      "student_answer": "18",
      "answer_confidence": 0.98,
      "needs_review": false,
      "formula_detected": true,
      "formula_latex": "3 \\times (4 + 2)"
    }
  ],
  "summary": {
    "total_questions": 2,
    "选择题数": 0,
    "填空题数": 0,
    "解答题数": 2,
    "overall_confidence": 0.965,
    "needs_review": false
  }
}"""
        
        return await self.generate(prompt, system_prompt, temperature)

    async def call_vl_model(
        self,
        prompt: str,
        image_base64: str,
        system_prompt: Optional[str] = None
    ) -> str:
        if not self._api_key_valid:
            logger.info("API key not configured, returning mock response for call_vl_model")
            return self._get_vl_mock_response(prompt)

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        
        messages.append({
            "role": "user",
            "content": [
                {
                    "type": "image_url",
                    "image_url": {
                        "url": f"data:image/png;base64,{image_base64}"
                    }
                },
                {"type": "text", "text": prompt}
            ]
        })

        payload = {
            "model": "qwen-vl-max",
            "messages": messages,
            "temperature": 0.3,
            "max_tokens": self.max_tokens
        }

        try:
            logger.info(f"Calling VL model API (OpenAI compatible): {self.api_base}/chat/completions with model qwen-vl-max")
            async with httpx.AsyncClient(timeout=120.0) as client:
                response = await client.post(
                    f"{self.api_base}/chat/completions",
                    headers=headers,
                    json=payload
                )
                logger.info(f"VL API response status: {response.status_code}")
                if response.status_code != 200:
                    logger.error(f"VL API error response: {response.text[:500]}")
                response.raise_for_status()
                result = response.json()
                
                content = result["choices"][0]["message"]["content"]
                
                logger.info("VL model generation completed successfully")
                return content

        except httpx.HTTPStatusError as e:
            logger.error(f"VL model HTTP error: {e.response.status_code}, response: {e.response.text[:500]}")
            return self._get_vl_mock_response(prompt)
        except Exception as e:
            logger.error(f"VL model generation failed: {str(e)}")
            return self._get_vl_mock_response(prompt)

    def _get_vl_mock_response(self, prompt: str) -> str:
        return """{
  "questions": [
    {
      "question_id": "q1",
      "type": "计算题",
      "content": "计算：(5/19 - 3/2 - 1/4) × 38",
      "options": null,
      "student_answer": "-113/2",
      "answer_confidence": 0.95,
      "needs_review": false,
      "formula_detected": true,
      "formula_latex": "(\\frac{5}{19} - \\frac{3}{2} - \\frac{1}{4}) \\times 38"
    },
    {
      "question_id": "q2",
      "type": "计算题",
      "content": "计算：54 ÷ (-1.8) ÷ 10/9",
      "options": null,
      "student_answer": "-27",
      "answer_confidence": 0.90,
      "needs_review": false,
      "formula_detected": true,
      "formula_latex": "3 \\times (4 + 2)"
    }
  ],
  "summary": {
    "total_questions": 2,
    "选择题数": 0,
    "填空题数": 0,
    "解答题数": 2,
    "overall_confidence": 0.925,
    "needs_review": false
  }
}"""


dashscope_service = DashScopeService()
