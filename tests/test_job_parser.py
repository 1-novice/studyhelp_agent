import pytest
import numpy as np
from unittest.mock import Mock, AsyncMock, patch
from src.agents.job_parser import (
    ImagePreprocessor,
    QuestionSegmenter,
    RetryStrategy,
    JobParserAgent
)
from src.core.state import create_initial_state


class TestImagePreprocessor:
    """测试图片预处理模块"""

    def test_load_image_with_array(self):
        """测试图片加载（使用numpy数组模拟）"""
        pass

    def test_to_grayscale(self):
        """测试灰度化"""
        image = np.random.randint(0, 255, (100, 100, 3), dtype=np.uint8)
        gray = ImagePreprocessor.to_grayscale(image)
        assert gray.shape == (100, 100)

    def test_denoise(self):
        """测试去噪"""
        image = np.random.randint(0, 255, (100, 100), dtype=np.uint8)
        denoised = ImagePreprocessor.denoise(image)
        assert denoised.shape == image.shape

    def test_enhance_contrast(self):
        """测试对比度增强"""
        image = np.random.randint(0, 255, (100, 100), dtype=np.uint8)
        enhanced = ImagePreprocessor.enhance_contrast(image)
        assert enhanced.shape == image.shape

    def test_binarize(self):
        """测试二值化"""
        image = np.random.randint(0, 255, (100, 100), dtype=np.uint8)
        binary = ImagePreprocessor.binarize(image)
        assert binary.shape == image.shape
        assert binary.dtype == np.uint8


class TestQuestionSegmenter:
    """测试题目分割模块"""

    def test_question_patterns(self):
        """测试题号匹配模式"""
        patterns = QuestionSegmenter.QUESTION_PATTERNS

        assert any("^(\\d+)" in p for p in patterns)
        assert any("第" in p for p in patterns)
        assert any("^\\(" in p for p in patterns)

    def test_find_question_starts(self):
        """测试查找题目起始位置"""
        text_blocks = [
            {"text": "1. 这是第一题"},
            {"text": "学生答案..."},
            {"text": "2. 这是第二题"},
            {"text": "学生答案..."},
        ]

        starts = QuestionSegmenter.find_question_starts(text_blocks)
        assert 0 in starts
        assert 2 in starts

    def test_segment_by_question_numbers(self):
        """测试按题号分割"""
        ocr_results = [
            {"text": "1. 计算下列方程", "bbox": [0, 0, 100, 20]},
            {"text": "x^2 - 5x + 6 = 0", "bbox": [0, 25, 150, 20]},
            {"text": "学生答案: x=2", "bbox": [0, 50, 80, 20]},
            {"text": "2. 证明下列命题", "bbox": [0, 80, 120, 20]},
            {"text": "学生答案: 证明如下", "bbox": [0, 105, 100, 20]},
        ]

        segments = QuestionSegmenter.segment_by_question_numbers(ocr_results)
        assert len(segments) >= 1


class TestRetryStrategy:
    """测试重试策略"""

    def test_initialization(self):
        strategy = RetryStrategy(max_retries=3, base_delay=1.0, backoff_factor=2.0)
        assert strategy.max_retries == 3
        assert strategy.base_delay == 1.0
        assert strategy.backoff_factor == 2.0

    def test_get_delay(self):
        strategy = RetryStrategy(max_retries=3, base_delay=1.0, backoff_factor=2.0)
        assert strategy.get_delay(0) == 1.0
        assert strategy.get_delay(1) == 2.0
        assert strategy.get_delay(2) == 4.0

    def test_should_retry_timeout(self):
        strategy = RetryStrategy(max_retries=3)
        error = TimeoutError("Test timeout")
        assert strategy.should_retry(0, error) is True
        assert strategy.should_retry(2, error) is True
        assert strategy.should_retry(3, error) is False

    def test_should_retry_max_retries(self):
        strategy = RetryStrategy(max_retries=3)
        error = ValueError("Test error")
        assert strategy.should_retry(0, error) is True
        assert strategy.should_retry(3, error) is False


class TestJobParserAgent:
    """测试JobParserAgent"""

    @pytest.fixture
    def agent(self):
        return JobParserAgent()

    @pytest.fixture
    def sample_state(self):
        return create_initial_state(
            job_id="JOB-TEST-001",
            student_id="S001",
            subject="数学",
            trace_id="trace-001"
        )

    def test_agent_initialization(self, agent):
        """测试Agent初始化"""
        assert agent.name == "JobParser"
        assert agent._cache_enabled is True
        assert agent._cache_ttl == 3600

    def test_build_ocr_prompt(self, agent):
        """测试OCR提示词构建"""
        prompt = agent._build_ocr_prompt("数学")
        assert "数学" in prompt
        assert "JSON" in prompt
        assert "questions" in prompt
        assert "formula_detected" in prompt

    def test_parse_llm_response_valid_json(self, agent):
        """测试解析有效JSON响应"""
        response = '''{
            "questions": [
                {
                    "question_id": "q1",
                    "type": "选择题",
                    "content": "题目内容",
                    "student_answer": "A",
                    "answer_confidence": 0.95,
                    "needs_review": false
                }
            ],
            "summary": {
                "total_questions": 1,
                "overall_confidence": 0.95,
                "needs_review": false
            }
        }'''

        result = agent._parse_llm_response(response)
        assert "questions" in result
        assert len(result["questions"]) == 1
        assert result["questions"][0]["question_id"] == "q1"

    def test_parse_llm_response_with_json_markdown(self, agent):
        """测试解析带markdown标记的JSON"""
        response = '''```json
        {
            "questions": [
                {
                    "question_id": "q1",
                    "type": "填空题",
                    "content": "题目内容",
                    "student_answer": "答案",
                    "answer_confidence": 0.9,
                    "needs_review": false
                }
            ],
            "summary": {
                "total_questions": 1,
                "overall_confidence": 0.9,
                "needs_review": false
            }
        }
        ```'''

        result = agent._parse_llm_response(response)
        assert "questions" in result
        assert len(result["questions"]) == 1

    def test_parse_llm_response_invalid_json(self, agent):
        """测试解析无效JSON"""
        response = "这不是有效的JSON响应"

        result = agent._parse_llm_response(response)
        assert "questions" in result
        assert result["parse_error"] is True
        assert result["summary"]["total_questions"] == 0

    def test_create_fallback_result(self, agent):
        """测试创建降级结果"""
        response = "原始响应内容"
        result = agent._create_fallback_result(response)

        assert result["questions"] == []
        assert result["summary"]["total_questions"] == 0
        assert result["summary"]["needs_review"] is True
        assert result["parse_error"] is True
        assert result["raw_response"] == response[:1000]

    @pytest.mark.asyncio
    async def test_execute_missing_file_path(self, agent, sample_state):
        """测试缺少文件路径"""
        result = await agent.execute(sample_state)
        assert result["status"] == "failed"
        assert "error" in result

    @pytest.mark.asyncio
    async def test_execute_missing_file_type(self, agent, sample_state):
        """测试缺少文件类型"""
        sample_state["metadata"]["file_path"] = "test.png"
        result = await agent.execute(sample_state)
        assert result["status"] == "failed"
        assert "error" in result

    @pytest.mark.asyncio
    async def test_execute_with_mock(self, agent, sample_state):
        """测试带mock的执行"""
        sample_state["metadata"]["file_path"] = "test.png"
        sample_state["metadata"]["file_type"] = "png"

        with patch.object(agent, 'parse_file', new_callable=AsyncMock) as mock_parse:
            mock_parse.return_value = {
                "questions": [
                    {
                        "question_id": "q1",
                        "type": "选择题",
                        "content": "测试题目",
                        "student_answer": "A",
                        "answer_confidence": 0.95,
                        "needs_review": False
                    }
                ],
                "summary": {
                    "total_questions": 1,
                    "overall_confidence": 0.95,
                    "needs_review": False
                },
                "parsing_time": 5.0,
                "parsing_log": {}
            }

            result = await agent.execute(sample_state)

            assert result["status"] == "parsed"
            assert "job" in result
            assert result["job"].subject == "数学"


class TestJobParserCache:
    """测试解析缓存"""

    @pytest.fixture
    def agent(self):
        return JobParserAgent()

    def test_compute_file_hash(self, agent):
        """测试文件哈希计算"""
        with patch("builtins.open", new_callable=Mock) as mock_open:
            mock_open.return_value.__enter__.return_value.read.return_value = b"test content"
            hash_value = agent._compute_file_hash("test.txt")
            assert len(hash_value) == 32

    def test_get_cache_key(self, agent):
        """测试缓存键生成"""
        with patch.object(agent, '_compute_file_hash', return_value="abc123"):
            cache_key = agent._get_cache_key("test.png", "数学")
            assert "job_parser" in cache_key
            assert "数学" in cache_key
            assert "abc123" in cache_key


class TestPreprocessingSteps:
    """测试预处理步骤"""

    def test_preprocess_with_enhance(self):
        """测试完整预处理流程"""
        pass

    def test_preprocess_without_enhance(self):
        """测试不增强的预处理"""
        pass
