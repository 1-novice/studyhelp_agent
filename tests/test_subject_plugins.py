import pytest
from src.plugins.math_plugin import MathPlugin
from src.plugins.english_plugin import EnglishPlugin
from src.plugins.chinese_plugin import ChinesePlugin


class TestMathPlugin:
    @pytest.fixture
    def plugin(self):
        return MathPlugin()

    def test_plugin_metadata(self, plugin):
        assert plugin.get_plugin_id() == "math_plugin"
        assert plugin.get_name() == "数学学科插件"
        assert plugin.get_subject() == "数学"
        assert plugin.get_version() == "1.1.0"
        assert "7年级" in plugin.get_supported_grades()

    def test_parse_assistance(self, plugin):
        result = plugin.parse_assistance("一元二次方程 x^2-5x+6=0")
        assert "corrections" in result
        assert "key_info_extracted" in result

    def test_parse_assistance_latex(self, plugin):
        result = plugin.parse_assistance(r"\frac{1}{2} + \sqrt{3}")
        assert len(result["corrections"]) > 0

    def test_scoring_rules(self, plugin):
        rules = plugin.get_scoring_rules()
        assert "dimensions" in rules
        assert "question_type_rules" in rules
        assert "选择题" in rules["question_type_rules"]
        assert "计算题" in rules["question_type_rules"]
        assert "证明题" in rules["question_type_rules"]

    def test_scoring_rules_step_ratio(self, plugin):
        rules = plugin.get_scoring_rules()
        calc_rules = rules["question_type_rules"]["计算题"]
        assert calc_rules["step_ratio"] == 0.6
        assert calc_rules["result_ratio"] == 0.4

    def test_error_patterns(self, plugin):
        patterns = plugin.get_error_patterns()
        assert "概念混淆" in patterns
        assert "计算粗心" in patterns
        assert "方法错误" in patterns
        assert "逻辑错误" in patterns

    def test_analyze_error(self, plugin):
        result = plugin.analyze_error(
            student_answer="x1=2, x2=4",
            correct_answer="x1=2, x2=3",
            question_content="一元二次方程求解"
        )
        assert "error_type" in result
        assert "confidence" in result
        assert "suggestion" in result

    def test_get_feedback_templates(self, plugin):
        templates = plugin.get_feedback_templates()
        assert "encouragement" in templates
        assert "error_feedback" in templates
        assert "topic_enhancement" in templates
        assert "practice_recommendations" in templates

    def test_knowledge_graph(self, plugin):
        kg = plugin.get_knowledge_graph()
        assert "nodes" in kg
        assert "edges" in kg
        assert "knowledge_points" in kg

    def test_solving_methods(self, plugin):
        methods = plugin.get_solving_methods()
        assert "一元二次方程" in methods
        assert "因式分解法" in methods["一元二次方程"]
        assert "求根公式法" in methods["一元二次方程"]
        assert "配方法" in methods["一元二次方程"]


class TestEnglishPlugin:
    @pytest.fixture
    def plugin(self):
        return EnglishPlugin()

    def test_plugin_metadata(self, plugin):
        assert plugin.get_plugin_id() == "english_plugin"
        assert plugin.get_name() == "英语学科插件"
        assert plugin.get_subject() == "英语"
        assert plugin.get_version() == "1.2.0"
        assert "3年级" in plugin.get_supported_grades()

    def test_parse_assistance(self, plugin):
        result = plugin.parse_assistance("I belief that he recieve the letter.")
        assert "corrections" in result
        assert "key_info_extracted" in result

    def test_check_spelling(self, plugin):
        corrections = plugin._check_spelling("I recieve letters every week.")
        assert len(corrections) > 0
        assert corrections[0]["corrected"] == "receive"

    def test_check_grammar(self, plugin):
        corrections = plugin._check_grammar("I goed to school yesterday.")
        assert len(corrections) > 0

    def test_scoring_rules(self, plugin):
        rules = plugin.get_scoring_rules()
        assert "dimensions" in rules
        assert "question_type_rules" in rules
        assert "选择题" in rules["question_type_rules"]
        assert "写作" in rules["question_type_rules"]

    def test_error_patterns(self, plugin):
        patterns = plugin.get_error_patterns()
        assert "拼写错误" in patterns
        assert "语法错误" in patterns
        assert "词汇错误" in patterns

    def test_get_feedback_templates(self, plugin):
        templates = plugin.get_feedback_templates()
        assert "encouragement" in templates
        assert "strengths_templates" in templates
        assert "error_feedback" in templates
        assert "writing_guidance" in templates

    def test_knowledge_graph(self, plugin):
        kg = plugin.get_knowledge_graph()
        assert "nodes" in kg
        assert "edges" in kg
        assert "knowledge_points" in kg


class TestChinesePlugin:
    @pytest.fixture
    def plugin(self):
        return ChinesePlugin()

    def test_plugin_metadata(self, plugin):
        assert plugin.get_plugin_id() == "chinese_plugin"
        assert plugin.get_name() == "语文学科插件"
        assert plugin.get_subject() == "语文"
        assert plugin.get_version() == "1.1.0"
        assert "3年级" in plugin.get_supported_grades()

    def test_parse_assistance(self, plugin):
        result = plugin.parse_assistance("我的妈妈作文")
        assert "corrections" in result
        assert "key_info_extracted" in result

    def test_check_typos(self, plugin):
        corrections = plugin._check_typos("作用可以发挥很大")
        assert len(corrections) > 0

    def test_classify_chinese_content(self, plugin):
        assert plugin._classify_chinese_content("作文：我的妈妈") == "作文"
        assert plugin._classify_chinese_content("阅读理解短文") == "阅读理解"
        assert plugin._classify_chinese_content("古诗默写") == "古诗词默写"
        assert plugin._classify_chinese_content("文言文翻译") == "文言文"

    def test_scoring_rules(self, plugin):
        rules = plugin.get_scoring_rules()
        assert "dimensions" in rules
        assert "question_type_rules" in rules
        assert "选择题" in rules["question_type_rules"]
        assert "作文" in rules["question_type_rules"]
        assert "essay_scoring" in rules

    def test_error_patterns(self, plugin):
        patterns = plugin.get_error_patterns()
        assert "错别字" in patterns
        assert "病句" in patterns
        assert "标点错误" in patterns
        assert "阅读理解要点遗漏" in patterns

    def test_get_feedback_templates(self, plugin):
        templates = plugin.get_feedback_templates()
        assert "encouragement" in templates
        assert "strengths_templates" in templates
        assert "error_feedback" in templates
        assert "essay_guidance" in templates
        assert "poetry_guidance" in templates

    def test_knowledge_graph(self, plugin):
        kg = plugin.get_knowledge_graph()
        assert "nodes" in kg
        assert "edges" in kg
        assert "knowledge_points" in kg

    def test_essay_writing_tips(self, plugin):
        tips = plugin.get_essay_writing_tips()
        assert "structure_templates" in tips
        assert "language_improvement" in tips
        assert "common_problems" in tips

    def test_analyze_error_poetry(self, plugin):
        result = plugin.analyze_error(
            student_answer="春眠不觉晓",
            correct_answer="春眠不觉晓",
            question_type="古诗词默写"
        )
        assert "error_type" in result
        assert result["error_type"] == "其他错误" or result["error_type"] == "错别字"

    def test_analyze_error_essay(self, plugin):
        result = plugin.analyze_error(
            student_answer="我的妈妈很漂NS",
            correct_answer="我的妈妈很漂亮",
            question_type="作文"
        )
        assert "error_type" in result
        assert "confidence" in result
