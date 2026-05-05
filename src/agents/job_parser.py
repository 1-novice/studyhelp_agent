import time
import uuid
import asyncio
import hashlib
import re
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime
from io import BytesIO
from PIL import Image
import numpy as np

import cv2
from src.agents.base import BaseAgent
from src.core.state import SystemState, update_state
from src.core.logger import get_logger
from src.models.job import Job, JobStatus, Question, QuestionType
from src.services.dashscope_service import dashscope_service
from src.services.cache_service import cache_service

logger = get_logger("job_parser")


class ImagePreprocessor:
    """图片预处理模块 - 使用OpenCV"""

    @staticmethod
    def load_image(file_path: str) -> np.ndarray:
        """加载图片"""
        image = cv2.imread(file_path)
        if image is None:
            raise ValueError(f"Cannot load image: {file_path}")
        return image

    @staticmethod
    def to_grayscale(image: np.ndarray) -> np.ndarray:
        """灰度化"""
        return cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

    @staticmethod
    def denoise(image: np.ndarray, strength: int = 10) -> np.ndarray:
        """去噪 - 非局部均值去噪，对手写体友好"""
        return cv2.fastNlMeansDenoising(image, None, strength, 7, 21)

    @staticmethod
    def enhance_contrast(image: np.ndarray) -> np.ndarray:
        """对比度增强 - CLAHE自适应直方图均衡化"""
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        return clahe.apply(image)

    @staticmethod
    def binarize(image: np.ndarray, block_size: int = 11, c: int = 2) -> np.ndarray:
        """自适应二值化 - 处理光照不均"""
        return cv2.adaptiveThreshold(
            image, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY, block_size, c
        )

    @staticmethod
    def detect_and_correct_skew(image: np.ndarray) -> np.ndarray:
        """检测并纠正图像倾斜"""
        coords = np.column_stack(np.where(image > 0))
        if len(coords) == 0:
            return image

        angle = cv2.minAreaRect(coords)[-1]

        if angle < -45:
            angle = -(90 + angle)
        else:
            angle = -angle

        if abs(angle) < 0.5:
            return image

        (h, w) = image.shape[:2]
        center = (w // 2, h // 2)
        matrix = cv2.getRotationMatrix2D(center, angle, 1.0)
        rotated = cv2.warpAffine(
            image, matrix, (w, h),
            flags=cv2.INTER_CUBIC,
            borderMode=cv2.BORDER_REPLICATE
        )
        return rotated

    @staticmethod
    def preprocess(file_path: str, enhance: bool = True) -> Tuple[np.ndarray, Dict[str, Any]]:
        """完整预处理流程"""
        start_time = time.time()
        steps = []

        image = ImagePreprocessor.load_image(file_path)
        steps.append({"step": "load", "duration": time.time() - start_time, "status": "success"})

        gray = ImagePreprocessor.to_grayscale(image)
        steps.append({"step": "grayscale", "duration": time.time() - start_time, "status": "success"})

        if enhance:
            denoised = ImagePreprocessor.denoise(gray)
            steps.append({"step": "denoise", "duration": time.time() - start_time, "status": "success"})

            contrast = ImagePreprocessor.enhance_contrast(denoised)
            steps.append({"step": "contrast", "duration": time.time() - start_time, "status": "success"})

            corrected = ImagePreprocessor.detect_and_correct_skew(contrast)
            steps.append({"step": "skew_correct", "duration": time.time() - start_time, "status": "success"})

            final = ImagePreprocessor.binarize(corrected)
            steps.append({"step": "binarize", "duration": time.time() - start_time, "status": "success"})
        else:
            final = gray

        return final, {"steps": steps, "enhance": enhance}


class QuestionSegmenter:
    """题目分割模块 - 题号检测"""

    QUESTION_PATTERNS = [
        r'^(\d+)[\.、\)]',       # 1. 2. 或 1、2、 或 1) 2)
        r'^第(\d+)题',           # 第1题 第2题
        r'^\((\d+)\)',           # (1) (2)
        r'^[a-zA-Z][\.、\)]',    # A. B. 或 A、B
        r'^[a-zA-Z]\)',           # A) B)
    ]

    @classmethod
    def detect_question_regions(cls, image: np.ndarray) -> List[Dict[str, Any]]:
        """检测题目区域"""
        height, width = image.shape[:2]

        contours, _ = cv2.findContours(
            image, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
        )

        text_regions = []
        for contour in contours:
            x, y, w, h = cv2.boundingRect(contour)
            area = w * h
            aspect = w / float(h) if h > 0 else 0

            if area > 500 and 0.1 < aspect < 10:
                text_regions.append({
                    "x": x, "y": y, "width": w, "height": h,
                    "area": area, "aspect": aspect
                })

        text_regions.sort(key=lambda r: (r["y"], r["x"]))

        return text_regions

    @classmethod
    def find_question_starts(cls, text_blocks: List[Dict]) -> List[int]:
        """在文本块中查找题目起始位置"""
        starts = []

        for i, block in enumerate(text_blocks):
            text = block.get("text", "").strip()
            for pattern in cls.QUESTION_PATTERNS:
                if re.match(pattern, text):
                    starts.append(i)
                    break

        return starts

    @classmethod
    def segment_by_question_numbers(
        cls,
        ocr_results: List[Dict]
    ) -> List[List[Dict]]:
        """根据题号分割题目"""
        if not ocr_results:
            return []

        question_regions = []
        current_question = []

        for result in ocr_results:
            text = result.get("text", "").strip()
            is_new_question = False

            for pattern in cls.QUESTION_PATTERNS:
                if re.match(pattern, text):
                    is_new_question = True
                    break

            if is_new_question and current_question:
                question_regions.append(current_question)
                current_question = [result]
            else:
                current_question.append(result)

        if current_question:
            question_regions.append(current_question)

        return question_regions


class RetryStrategy:
    """重试策略"""

    def __init__(self, max_retries: int = 3, base_delay: float = 1.0, backoff_factor: float = 2.0):
        self.max_retries = max_retries
        self.base_delay = base_delay
        self.backoff_factor = backoff_factor

    def get_delay(self, attempt: int) -> float:
        return self.base_delay * (self.backoff_factor ** attempt)

    def should_retry(self, attempt: int, error: Exception) -> bool:
        if attempt >= self.max_retries:
            return False
        if isinstance(error, (TimeoutError, ConnectionError)):
            return True
        return True


class JobParserAgent(BaseAgent):
    def __init__(self):
        super().__init__("JobParser")
        self._preprocessor = ImagePreprocessor()
        self._segmenter = QuestionSegmenter()
        self._retry_strategy = RetryStrategy()
        self._cache_enabled = True
        self._cache_ttl = 3600

    def _get_system_prompt(self) -> str:
        return """你是作业解析Agent，负责将各类格式的作业（PDF、图片、文本）转换为结构化数据。

核心能力：
1. OCR文字识别 - 支持印刷体和手写体识别
2. 公式识别 - 数学、物理等学科公式转换为LaTeX格式
3. 题目分类 - 自动识别题目类型（选择、填空、简答、计算等）
4. 答案提取 - 准确提取学生答案
5. 置信度评估 - 对识别结果给出置信度评分

输出要求：
- 结构化JSON格式
- 包含题目ID、内容、类型、选项、学生答案、置信度
- 模糊内容标记为待人工审核
- 保留原始截图路径

解析流程：
1. 接收作业文件
2. 预处理图像（去噪、纠偏）
3. 调用OCR识别
4. 分类识别题目
5. 提取学生答案
6. 生成结构化数据
"""

    def _compute_file_hash(self, file_path: str) -> str:
        """计算文件MD5哈希"""
        with open(file_path, 'rb') as f:
            return hashlib.md5(f.read()).hexdigest()

    def _get_cache_key(self, file_path: str, subject: str) -> str:
        """生成缓存键"""
        file_hash = self._compute_file_hash(file_path)
        return f"job_parser:{subject}:{file_hash}"

    async def _get_from_cache(self, cache_key: str) -> Optional[Dict[str, Any]]:
        """从缓存获取"""
        if not self._cache_enabled:
            return None
        try:
            cached = await cache_service.get(cache_key)
            if cached:
                logger.info(f"Cache hit for key: {cache_key}")
            return cached
        except Exception as e:
            logger.warning(f"Cache get error: {e}")
            return None

    async def _save_to_cache(self, cache_key: str, result: Dict[str, Any]):
        """保存到缓存"""
        if not self._cache_enabled:
            return
        try:
            await cache_service.set(cache_key, result, ttl=self._cache_ttl)
            logger.info(f"Result cached with key: {cache_key}")
        except Exception as e:
            logger.warning(f"Cache set error: {e}")

    async def _call_llm_with_retry(
        self,
        prompt: str,
        system_prompt: str,
        image_base64: Optional[str] = None
    ) -> str:
        """调用大模型，带重试机制"""
        last_error = None

        for attempt in range(self._retry_strategy.max_retries):
            try:
                if image_base64:
                    response = await dashscope_service.call_vl_model(
                        prompt=prompt,
                        image_base64=image_base64,
                        system_prompt=system_prompt
                    )
                else:
                    response = await dashscope_service.call_llm(
                        prompt=prompt,
                        system_prompt=system_prompt
                    )
                return response

            except Exception as e:
                last_error = e
                logger.warning(f"LLM call attempt {attempt + 1} failed: {e}")

                if self._retry_strategy.should_retry(attempt, e):
                    delay = self._retry_strategy.get_delay(attempt)
                    logger.info(f"Retrying in {delay}s...")
                    await asyncio.sleep(delay)
                else:
                    break

        raise last_error or Exception("LLM call failed after all retries")

    def _image_to_base64(self, image: np.ndarray) -> str:
        """将OpenCV图像转换为base64"""
        _, buffer = cv2.imencode('.png', image)
        return __import__('base64').b64encode(buffer).decode()

    async def parse_file(
        self,
        file_path: str,
        file_type: str,
        subject: str,
        use_cache: bool = True
    ) -> Dict[str, Any]:
        print(f"[JOB_PARSER] Starting parse_file for {file_path}, type: {file_type}, subject: {subject}")
        start_time = time.time()
        parsing_log = {
            "start_time": datetime.now().isoformat(),
            "file_path": file_path,
            "file_type": file_type,
            "subject": subject,
            "steps": []
        }

        cache_key = self._get_cache_key(file_path, subject) if use_cache else None
        print(f"[JOB_PARSER] cache_key: {cache_key}")
        if cache_key:
            cached = await self._get_from_cache(cache_key)
            print(f"[JOB_PARSER] cached result found: {cached is not None}")
            if cached:
                cached["from_cache"] = True
                return cached

        try:
            print(f"[JOB_PARSER] Processing file type: {file_type}")
            if file_type in ["jpg", "jpeg", "png", "bmp"]:
                print(f"[JOB_PARSER] Calling _parse_image_with_preprocessing...")
                result = await self._parse_image_with_preprocessing(file_path, subject, parsing_log)
            elif file_type == "pdf":
                result = await self._parse_pdf(file_path, subject, parsing_log)
            elif file_type == "txt":
                result = await self._parse_text(file_path, subject, parsing_log)
            else:
                raise ValueError(f"Unsupported file type: {file_type}")

            elapsed = time.time() - start_time
            result["parsing_time"] = elapsed
            result["parsing_log"] = parsing_log
            parsing_log["total_time"] = elapsed

            if cache_key:
                await self._save_to_cache(cache_key, result)

            return result

        except Exception as e:
            parsing_log["error"] = str(e)
            parsing_log["total_time"] = time.time() - start_time
            raise

    async def _parse_image_with_preprocessing(
        self,
        file_path: str,
        subject: str,
        parsing_log: Dict
    ) -> Dict[str, Any]:
        """带预处理的图片解析"""
        step_start = time.time()

        preprocessed_img, preprocess_info = self._preprocessor.preprocess(file_path, enhance=True)
        parsing_log["steps"].append({
            "step": "preprocess",
            "duration": time.time() - step_start,
            "status": "success",
            "details": preprocess_info
        })

        step_start = time.time()
        image_base64 = self._image_to_base64(preprocessed_img)
        parsing_log["steps"].append({
            "step": "encode_base64",
            "duration": time.time() - step_start,
            "status": "success"
        })

        step_start = time.time()
        prompt = self._build_ocr_prompt(subject)
        system_prompt = "你是一个专业的作业OCR识别助手，擅长识别各种手写和印刷体作业。"
        response = await self._call_llm_with_retry(prompt, system_prompt, image_base64)
        parsing_log["steps"].append({
            "step": "llm_ocr",
            "duration": time.time() - step_start,
            "status": "success"
        })

        result = self._parse_llm_response(response)
        return result

    def _build_ocr_prompt(self, subject: str) -> str:
        return f"""请识别这张作业图片，提取所有题目和学生答案。

学科：{subject}

请以JSON格式返回，结构如下：
{{
  "questions": [
    {{
      "question_id": "自动生成的ID，格式为q1, q2, q3...",
      "type": "题目类型(选择题/填空题/简答题/计算题/证明题/应用题)",
      "content": "题目完整内容",
      "options": {{"A": "选项A内容", "B": "选项B内容", "C": "选项C内容", "D": "选项D内容"}}, // 仅选择题需要
      "student_answer": "学生手写的答案内容",
      "answer_confidence": 0.0到1.0之间的置信度分数,
      "needs_review": true或false, // 如果识别不清晰设为true
      "formula_detected": true或false, // 如果包含数学公式设为true
      "formula_latex": "LaTeX格式的公式" // 如果检测到公式，填入LaTeX格式
    }}
  ],
  "summary": {{
    "total_questions": 总题目数,
    "选择题数": 数量,
    "填空题数": 数量,
    "解答题数": 数量,
    "overall_confidence": 整体识别置信度,
    "needs_review": true或false
  }}
}}

注意：
1. 仔细识别学生的手写答案，这是评分的关键依据
2. 如果是数学公式，请转换为LaTeX格式
3. 识别不清晰的地方标记needs_review: true
4. 确保每道题目都有student_answer字段"""

    def _parse_llm_response(self, response: str) -> Dict[str, Any]:
        """解析大模型返回的JSON响应"""
        import json

        try:
            if "```json" in response:
                response = response.split("```json")[1].split("```")[0]
            elif "```" in response:
                response = response.split("```")[1].split("```")[0]

            result = json.loads(response.strip())
            return result

        except json.JSONDecodeError as e:
            logger.error(f"JSON parse error: {e}, response: {response[:500]}")
            return self._create_fallback_result(response)

    def _create_fallback_result(self, response: str) -> Dict[str, Any]:
        """创建降级结果"""
        return {
            "questions": [],
            "summary": {
                "total_questions": 0,
                "overall_confidence": 0.0,
                "needs_review": True
            },
            "raw_response": response[:1000],
            "parse_error": True
        }

    async def _parse_pdf(
        self,
        file_path: str,
        subject: str,
        parsing_log: Dict
    ) -> Dict[str, Any]:
        """解析PDF文件"""
        step_start = time.time()

        try:
            from pdf2image import convert_from_path
            images = convert_from_path(file_path, dpi=200)
        except Exception as e:
            logger.error(f"PDF conversion failed: {e}")
            raise Exception(f"PDF parsing failed: {str(e)}")

        parsing_log["steps"].append({
            "step": "pdf_convert",
            "duration": time.time() - step_start,
            "status": "success",
            "pages": len(images)
        })

        all_questions = []
        total_confidence = 0.0
        needs_review = False

        for i, pil_image in enumerate(images):
            page_start = time.time()
            temp_path = f"{file_path}_page_{i}.png"
            pil_image.save(temp_path)

            try:
                page_result = await self._parse_image_with_preprocessing(temp_path, subject, parsing_log)
                all_questions.extend(page_result.get("questions", []))
                total_confidence += page_result.get("summary", {}).get("overall_confidence", 0.0)

                if page_result.get("summary", {}).get("needs_review"):
                    needs_review = True

                parsing_log["steps"].append({
                    "step": f"page_{i}_parse",
                    "duration": time.time() - page_start,
                    "status": "success",
                    "questions": len(page_result.get("questions", []))
                })

            except Exception as e:
                parsing_log["steps"].append({
                    "step": f"page_{i}_parse",
                    "duration": time.time() - page_start,
                    "status": "error",
                    "error": str(e)
                })

            finally:
                import os
                if os.path.exists(temp_path):
                    os.remove(temp_path)

        avg_confidence = total_confidence / len(images) if images else 0.0

        return {
            "questions": all_questions,
            "summary": {
                "total_questions": len(all_questions),
                "overall_confidence": avg_confidence,
                "needs_review": needs_review,
                "pages": len(images)
            }
        }

    async def _parse_text(
        self,
        file_path: str,
        subject: str,
        parsing_log: Dict
    ) -> Dict[str, Any]:
        """解析文本文件"""
        step_start = time.time()

        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                text_content = f.read()
        except Exception as e:
            raise Exception(f"Text file read failed: {str(e)}")

        parsing_log["steps"].append({
            "step": "read_file",
            "duration": time.time() - step_start,
            "status": "success"
        })

        step_start = time.time()
        prompt = f"""请解析以下作业文本，提取结构化信息。

学科：{subject}

作业内容：
{text_content}

请以JSON格式返回：
{{
  "questions": [
    {{
      "question_id": "q1",
      "type": "题目类型",
      "content": "题目内容",
      "options": {{"A": "...", "B": "..."}},
      "student_answer": "学生答案",
      "answer_confidence": 0.95,
      "needs_review": false
    }}
  ],
  "summary": {{
    "total_questions": 数量,
    "overall_confidence": 0.95,
    "needs_review": false
  }}
}}"""
        system_prompt = "你是一个专业的作业解析助手，擅长从文本中提取结构化题目信息。"
        response = await self._call_llm_with_retry(prompt, system_prompt)
        parsing_log["steps"].append({
            "step": "llm_parse",
            "duration": time.time() - step_start,
            "status": "success"
        })

        result = self._parse_llm_response(response)
        return result

    async def execute(self, state: SystemState) -> SystemState:
        """执行作业解析"""
        self._log(state, "parse_start", "running")

        try:
            file_path = state["metadata"].get("file_path")
            file_type = state["metadata"].get("file_type")
            subject = state["subject"]

            if not file_path or not file_type:
                raise ValueError("Missing file_path or file_type in state metadata")

            parse_result = await self.parse_file(file_path, file_type, subject, use_cache=False)

            questions = []
            for q_data in parse_result.get("questions", []):
                question_type_str = q_data.get("type", "选择题")
                try:
                    question_type = QuestionType(question_type_str)
                except ValueError:
                    question_type = QuestionType.OTHER

                question = Question(
                    question_id=q_data.get("question_id", str(uuid.uuid4())),
                    type=question_type,
                    content=q_data.get("content", ""),
                    options=q_data.get("options"),
                    student_answer=q_data.get("student_answer"),
                    answer_confidence=q_data.get("answer_confidence", 0.0),
                    pending_review=q_data.get("needs_review", False),
                    formula_detected=q_data.get("formula_detected", False),
                    formula_latex=q_data.get("formula_latex")
                )
                questions.append(question)

            summary = parse_result.get("summary", {})

            job = Job(
                job_id=state["job_id"],
                student_id=state["student_id"],
                subject=subject,
                status=JobStatus.PARSED,
                file_path=file_path,
                file_type=file_type,
                questions=questions,
                parsing_time=parse_result.get("parsing_time", 0.0),
                parsing_accuracy=summary.get("overall_confidence", 0.0),
                pending_review_items=[
                    q.question_id for q in questions if q.pending_review
                ]
            )

            state = update_state(
                state,
                job=job,
                status=JobStatus.PARSED.value,
                metadata={
                    **state.get("metadata", {}),
                    "parse_result": parse_result,
                    "parsing_log": parse_result.get("parsing_log", {}),
                    "question_count": len(questions),
                    "needs_review": summary.get("needs_review", False)
                }
            )

            self._log(state, "parse_complete", "success",
                     question_count=len(questions),
                     accuracy=summary.get("overall_confidence", 0.0),
                     needs_review=summary.get("needs_review", False))

            return state

        except Exception as e:
            self._log(state, "parse_failed", "error", error=str(e))
            state = update_state(state, status=JobStatus.FAILED.value, error=str(e))
            return state

    async def enhance_with_plugin(
        self,
        state: SystemState,
        plugin_name: str,
        plugin_data: Dict
    ) -> SystemState:
        """使用学科插件增强解析结果"""
        job = state.get("job")
        if not job:
            return state

        enhanced_questions = []
        for q in job.questions:
            q_dict = q.model_dump()

            if plugin_data.get("corrections"):
                for correction in plugin_data["corrections"]:
                    if correction.get("question_id") == q.question_id:
                        if "corrected_content" in correction:
                            q_dict["content"] = correction["corrected_content"]
                        if "corrected_answer" in correction:
                            q_dict["student_answer"] = correction["corrected_answer"]
                        if "formula_latex" in correction:
                            q_dict["formula_latex"] = correction["formula_latex"]
                            q_dict["formula_detected"] = True

            enhanced_questions.append(Question(**q_dict))

        job.questions = enhanced_questions
        state["job"] = job
        return state
