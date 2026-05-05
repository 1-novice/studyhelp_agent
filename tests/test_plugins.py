import pytest
from datetime import datetime
from src.agents.plugin_manager import PluginManagerAgent, SubjectPluginInterface
from src.models.plugin import (
    PluginStatus,
    PluginType,
    PluginCompatibility,
    PluginCallLog,
    PluginInfo,
    PluginConfig,
    PluginUpdate,
    PluginRegistry,
)
from src.core.state import create_initial_state


class TestPluginModels:
    """测试插件相关数据模型"""
    def test_plugin_status_enum(self):
        assert PluginStatus.ACTIVE == "active"
        assert PluginStatus.INACTIVE == "inactive"
        assert PluginStatus.INCOMPATIBLE == "incompatible"
        assert PluginStatus.ERROR == "error"

    def test_plugin_compatibility_model(self):
        pc = PluginCompatibility(
            compatible=True,
            reason="插件兼容",
            required_version="1.0",
            installed_version="1.0"
        )
        assert pc.compatible is True
        assert pc.reason == "插件兼容"

    def test_plugin_info_model(self):
        pi = PluginInfo(
            plugin_id="test_plugin",
            name="测试插件",
            subject="测试学科",
            version="1.0.0",
            status=PluginStatus.ACTIVE,
            supported_grades=["7年级", "8年级"],
            description="测试插件描述"
        )
        assert pi.plugin_id == "test_plugin"
        assert pi.subject == "测试学科"
        assert pi.status == PluginStatus.ACTIVE

    def test_plugin_config_model(self):
        pc = PluginConfig(
            plugin_id="test_plugin",
            enabled=True,
            priority=100,
            timeout=30
        )
        assert pc.enabled is True
        assert pc.priority == 100

    def test_plugin_call_log_model(self):
        now = datetime.now()
        log = PluginCallLog(
            call_id="test_call",
            plugin_name="测试插件",
            subject="数学",
            function_name="parse_assistance",
            caller_agent="JobParser",
            start_time=now,
            end_time=now,
            duration=0.5,
            success=True
        )
        assert log.call_id == "test_call"
        assert log.success is True
        assert log.duration == 0.5


class TestPluginManagerAgent:
    """测试PluginManagerAgent"""
    @pytest.fixture
    def plugin_manager(self):
        return PluginManagerAgent()

    def test_agent_initialization(self, plugin_manager):
        assert plugin_manager.name == "PluginManager"

    def test_list_plugins(self, plugin_manager):
        plugins = plugin_manager.list_plugins()
        assert isinstance(plugins, list)

    def test_list_active_plugins(self, plugin_manager):
        active = plugin_manager.list_active_plugins()
        assert isinstance(active, list)

    def test_get_plugin_info(self, plugin_manager):
        info = plugin_manager.get_plugin_info("数学")
        assert info is None or isinstance(info, PluginInfo)

    def test_check_plugin_compatibility(self, plugin_manager):
        result = plugin_manager.check_plugin_compatibility("数学")
        assert "compatible" in result

    def test_get_registry(self, plugin_manager):
        registry = plugin_manager.get_registry()
        assert isinstance(registry, PluginRegistry)

    @pytest.mark.asyncio
    async def test_execute(self, plugin_manager):
        state = create_initial_state(
            job_id="j1",
            student_id="s1",
            subject="数学",
            trace_id="trace1"
        )
        result = await plugin_manager.execute(state)
        assert "plugin_loaded" in result.get("metadata", {})

    @pytest.mark.asyncio
    async def test_assist_parsing(self, plugin_manager):
        state = create_initial_state(
            job_id="j1",
            student_id="s1",
            subject="数学",
            trace_id="trace1"
        )
        result = await plugin_manager.assist_parsing(state, "测试内容")
        assert isinstance(result, dict)

    @pytest.mark.asyncio
    async def test_get_scoring_rules(self, plugin_manager):
        state = create_initial_state(
            job_id="j1",
            student_id="s1",
            subject="数学",
            trace_id="trace1"
        )
        rules = await plugin_manager.get_scoring_rules(state)
        assert isinstance(rules, dict)

    @pytest.mark.asyncio
    async def test_get_feedback_templates(self, plugin_manager):
        state = create_initial_state(
            job_id="j1",
            student_id="s1",
            subject="数学",
            trace_id="trace1"
        )
        templates = await plugin_manager.get_feedback_templates(state)
        assert isinstance(templates, dict)


class TestSubjectPluginInterface:
    """测试SubjectPluginInterface"""
    def test_interface_methods(self):
        plugin = SubjectPluginInterface()
        
        with pytest.raises(NotImplementedError):
            plugin.get_plugin_id()
        
        with pytest.raises(NotImplementedError):
            plugin.get_name()
        
        with pytest.raises(NotImplementedError):
            plugin.get_subject()

        assert plugin.get_version() == "1.0.0"
        assert plugin.get_api_version() == "1.0"
        assert plugin.get_supported_grades() == []
        assert plugin.get_description() == ""
        assert plugin.get_author() == ""
        assert plugin.get_dependencies() == []
        assert plugin.parse_assistance("test") == {"corrections": []}
        assert plugin.get_scoring_rules() == {}
        assert plugin.get_feedback_templates() == {}
        assert plugin.get_knowledge_graph() == {}
        assert plugin.validate() == {"valid": True}
        assert plugin.initialize() is True


class TestMathPlugin:
    """测试数学插件"""
    def test_math_plugin_implementation(self):
        from src.plugins.math_plugin import MathPlugin
        
        plugin = MathPlugin()
        
        assert plugin.get_plugin_id() == "math_plugin"
        assert plugin.get_name() == "数学学科插件"
        assert plugin.get_subject() == "数学"
        assert plugin.get_version() == "1.0.0"
        assert "7年级" in plugin.get_supported_grades()
        
        rules = plugin.get_scoring_rules()
        assert "dimensions" in rules
        
        templates = plugin.get_feedback_templates()
        assert "encouragement" in templates
        
        kg = plugin.get_knowledge_graph()
        assert "nodes" in kg


class TestEnglishPlugin:
    """测试英语插件"""
    def test_english_plugin_implementation(self):
        from src.plugins.english_plugin import EnglishPlugin
        
        plugin = EnglishPlugin()
        
        assert plugin.get_plugin_id() == "english_plugin"
        assert plugin.get_name() == "英语学科插件"
        assert plugin.get_subject() == "英语"
        assert plugin.get_version() == "1.1.0"


class TestChinesePlugin:
    """测试语文插件"""
    def test_chinese_plugin_implementation(self):
        from src.plugins.chinese_plugin import ChinesePlugin
        
        plugin = ChinesePlugin()
        
        assert plugin.get_plugin_id() == "chinese_plugin"
        assert plugin.get_name() == "语文学科插件"
        assert plugin.get_subject() == "语文"
