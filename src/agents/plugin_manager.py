import importlib
import pkgutil
import uuid
from datetime import datetime
from typing import Dict, Any, List, Optional, Type
from src.agents.base import BaseAgent
from src.core.state import SystemState, update_state
from src.core.logger import get_logger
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

logger = get_logger("plugin_manager")


class SubjectPluginInterface:
    REQUIRED_API_VERSION = "1.0"

    def get_plugin_id(self) -> str:
        raise NotImplementedError

    def get_name(self) -> str:
        raise NotImplementedError

    def get_subject(self) -> str:
        raise NotImplementedError

    def get_version(self) -> str:
        return "1.0.0"

    def get_api_version(self) -> str:
        return "1.0"

    def get_supported_grades(self) -> List[str]:
        return []

    def get_description(self) -> str:
        return ""

    def get_author(self) -> str:
        return ""

    def get_dependencies(self) -> List[str]:
        return []

    def parse_assistance(self, content: str) -> Dict[str, Any]:
        return {"corrections": []}

    def get_scoring_rules(self) -> Dict[str, Any]:
        return {}

    def get_feedback_templates(self) -> Dict[str, Any]:
        return {}

    def get_knowledge_graph(self) -> Dict[str, Any]:
        return {}

    def validate(self) -> Dict[str, Any]:
        return {"valid": True}

    def initialize(self) -> bool:
        return True

    def cleanup(self) -> None:
        pass


class PluginManagerAgent(BaseAgent):
    def __init__(self):
        super().__init__("PluginManager")
        self._plugins: Dict[str, SubjectPluginInterface] = {}
        self._plugin_info: Dict[str, PluginInfo] = {}
        self._configs: Dict[str, PluginConfig] = {}
        self._call_logs: List[PluginCallLog] = []
        self._registry = PluginRegistry()
        self._plugins_directory = "src.plugins"
        self._load_builtin_plugins()

    def _get_system_prompt(self) -> str:
        return """你是学科插件管理Agent，负责管理系统中的各学科插件。

核心职责：
1. 插件加载 - 扫描并加载所有已安装的学科插件
2. 插件协调 - 根据作业学科选择合适的插件
3. 功能调用 - 调用插件的解析辅助、评分规则等功能
4. 版本管理 - 检查插件兼容性
5. 故障隔离 - 单个插件故障不影响整体系统
6. 配置管理 - 维护插件配置信息

支持的学科：
- 数学：公式识别、步骤评分
- 英语：语法检查、拼写纠错
- 语文：汉字识别、作文评分
- 物理：公式识别、计算验证
- 化学：方程式配平、实验题评分

工作流程：
1. 系统启动时扫描plugins目录
2. 检测插件兼容性
3. 生成插件列表
4. 根据作业学科选择对应插件
5. 调用插件的辅助功能
6. 收集插件返回结果
7. 处理插件异常

插件接口规范：
- 必须实现SubjectPluginInterface接口
- 必须返回PluginInfo格式的元数据
- 支持动态加载与卸载
"""

    def _load_builtin_plugins(self):
        logger.info("Loading built-in plugins")
        self.scan_and_load_plugins()

    def _check_compatibility(self, plugin: SubjectPluginInterface) -> PluginCompatibility:
        """检查插件兼容性"""
        issues = []
        missing_deps = []

        api_version = plugin.get_api_version()
        if api_version != SubjectPluginInterface.REQUIRED_API_VERSION:
            issues.append(f"API版本不匹配，期望{SubjectPluginInterface.REQUIRED_API_VERSION}，实际{api_version}")

        deps = plugin.get_dependencies()
        for dep in deps:
            try:
                importlib.import_module(dep)
            except ImportError:
                missing_deps.append(dep)

        if missing_deps:
            issues.append(f"缺少依赖: {', '.join(missing_deps)}")

        if issues:
            return PluginCompatibility(
                compatible=False,
                reason="; ".join(issues),
                required_version=SubjectPluginInterface.REQUIRED_API_VERSION,
                installed_version=api_version,
                missing_dependencies=missing_deps,
                api_version_mismatch=api_version != SubjectPluginInterface.REQUIRED_API_VERSION
            )

        return PluginCompatibility(
            compatible=True,
            reason="插件兼容",
            required_version=SubjectPluginInterface.REQUIRED_API_VERSION,
            installed_version=api_version
        )

    def scan_and_load_plugins(self) -> List[str]:
        """扫描并加载所有插件"""
        loaded_plugins = []

        try:
            package = importlib.import_module(self._plugins_directory)
            package_path = package.__path__

            for _, module_name, is_pkg in pkgutil.iter_modules(package_path):
                if is_pkg:
                    continue

                try:
                    plugin_info = self.load_plugin(module_name)
                    if plugin_info:
                        loaded_plugins.append(module_name)
                except Exception as e:
                    logger.error(f"Failed to load plugin {module_name}: {e}")

            self._registry.last_scan_time = datetime.now()
            self._registry.plugins = list(self._plugin_info.values())
            self._registry.active_plugins = [
                p.plugin_id for p in self._plugin_info.values()
                if p.status == PluginStatus.ACTIVE
            ]

        except Exception as e:
            logger.error(f"Plugin scan failed: {e}")

        return loaded_plugins

    def load_plugin(self, plugin_module_name: str) -> Optional[PluginInfo]:
        """加载单个插件"""
        try:
            module = importlib.import_module(f"{self._plugins_directory}.{plugin_module_name}")

            for item_name in dir(module):
                item = getattr(module, item_name)
                if isinstance(item, type) and issubclass(item, SubjectPluginInterface) and item != SubjectPluginInterface:
                    plugin_instance = item()
                    plugin_id = plugin_instance.get_plugin_id()
                    subject = plugin_instance.get_subject()

                    compatibility = self._check_compatibility(plugin_instance)

                    if plugin_instance.initialize():
                        status = PluginStatus.ACTIVE if compatibility.compatible else PluginStatus.INCOMPATIBLE
                    else:
                        status = PluginStatus.ERROR

                    plugin_info = PluginInfo(
                        plugin_id=plugin_id,
                        name=plugin_instance.get_name(),
                        subject=subject,
                        version=plugin_instance.get_version(),
                        status=status,
                        supported_grades=plugin_instance.get_supported_grades(),
                        description=plugin_instance.get_description(),
                        author=plugin_instance.get_author(),
                        dependencies=plugin_instance.get_dependencies(),
                        api_version=plugin_instance.get_api_version(),
                        compatibility=compatibility,
                        last_loaded=datetime.now(),
                        last_updated=datetime.now(),
                        load_count=1,
                        error_count=0
                    )

                    self._plugins[subject] = plugin_instance
                    self._plugin_info[plugin_id] = plugin_info

                    if not self._configs.get(plugin_id):
                        self._configs[plugin_id] = PluginConfig(plugin_id=plugin_id)

                    logger.info(f"Loaded plugin: {subject} v{plugin_instance.get_version()}")
                    return plugin_info

            logger.warning(f"No valid plugin found in module {plugin_module_name}")
            return None

        except Exception as e:
            logger.error(f"Failed to load plugin {plugin_module_name}: {e}")
            return None

    def unload_plugin(self, subject: str) -> bool:
        """卸载插件"""
        try:
            plugin = self._plugins.get(subject)
            if plugin:
                plugin.cleanup()
                plugin_id = plugin.get_plugin_id()

                if plugin_id in self._plugin_info:
                    self._plugin_info[plugin_id].status = PluginStatus.INACTIVE
                    self._plugin_info[plugin_id].last_updated = datetime.now()

                del self._plugins[subject]

                self._registry.active_plugins = [
                    p.plugin_id for p in self._plugin_info.values()
                    if p.status == PluginStatus.ACTIVE
                ]

                logger.info(f"Unloaded plugin: {subject}")
                return True

            return False
        except Exception as e:
            logger.error(f"Failed to unload plugin {subject}: {e}")
            return False

    def update_plugin(self, subject: str, new_version_path: str = "") -> PluginUpdate:
        """更新插件"""
        old_plugin = self._plugins.get(subject)
        old_version = old_plugin.get_version() if old_plugin else "unknown"

        try:
            self.unload_plugin(subject)

            if new_version_path:
                pass

            self.load_plugin(subject.lower().replace(" ", "_") + "_plugin")

            new_plugin = self._plugins.get(subject)
            new_version = new_plugin.get_version() if new_plugin else "unknown"

            update_info = PluginUpdate(
                plugin_id=new_plugin.get_plugin_id() if new_plugin else "",
                old_version=old_version,
                new_version=new_version,
                update_time=datetime.now(),
                success=True,
                changes=["插件已更新"]
            )

            logger.info(f"Updated plugin {subject} from {old_version} to {new_version}")
            return update_info

        except Exception as e:
            update_info = PluginUpdate(
                plugin_id="",
                old_version=old_version,
                new_version=old_version,
                update_time=datetime.now(),
                success=False,
                error_message=str(e)
            )
            logger.error(f"Failed to update plugin {subject}: {e}")
            return update_info

    def get_plugin(self, subject: str) -> Optional[SubjectPluginInterface]:
        """获取插件实例"""
        return self._plugins.get(subject)

    def get_plugin_info(self, subject: str) -> Optional[PluginInfo]:
        """获取插件信息"""
        plugin = self._plugins.get(subject)
        if plugin:
            return self._plugin_info.get(plugin.get_plugin_id())
        return None

    def list_plugins(self) -> List[PluginInfo]:
        """列出所有插件"""
        return list(self._plugin_info.values())

    def list_active_plugins(self) -> List[PluginInfo]:
        """列出活跃插件"""
        return [p for p in self._plugin_info.values() if p.status == PluginStatus.ACTIVE]

    def get_plugins_by_subject(self, subjects: List[str]) -> List[PluginInfo]:
        """按学科获取插件"""
        return [p for p in self._plugin_info.values() if p.subject in subjects]

    def _log_call(
        self,
        plugin_name: str,
        subject: str,
        function_name: str,
        caller_agent: str,
        start_time: datetime,
        success: bool,
        error_message: Optional[str] = None
    ):
        """记录插件调用日志"""
        end_time = datetime.now()
        duration = (end_time - start_time).total_seconds()

        call_log = PluginCallLog(
            call_id=str(uuid.uuid4()),
            plugin_name=plugin_name,
            subject=subject,
            function_name=function_name,
            caller_agent=caller_agent,
            start_time=start_time,
            end_time=end_time,
            duration=duration,
            success=success,
            error_message=error_message
        )

        self._call_logs.append(call_log)

        if len(self._call_logs) > 1000:
            self._call_logs = self._call_logs[-500:]

        logger.info(f"Plugin call logged: {function_name} on {subject}, duration={duration:.2f}s")

    async def call_plugin_method(
        self,
        state: SystemState,
        method_name: str,
        *args,
        **kwargs
    ) -> Dict[str, Any]:
        """调用插件方法"""
        subject = state.get("subject")
        caller_agent = state.get("current_agent", "unknown")

        plugin = self._plugins.get(subject)
        if not plugin:
            self._log("plugin_not_found", "warning", subject=subject, method=method_name)
            return {"success": False, "error": f"No plugin found for subject: {subject}"}

        plugin_info = self._plugin_info.get(plugin.get_plugin_id())
        if not plugin_info or plugin_info.status != PluginStatus.ACTIVE:
            self._log("plugin_not_active", "warning", subject=subject, method=method_name)
            return {"success": False, "error": f"Plugin {subject} is not active"}

        start_time = datetime.now()

        try:
            method = getattr(plugin, method_name, None)
            if not method:
                return {"success": False, "error": f"Method {method_name} not found in plugin"}

            result = method(*args, **kwargs)

            if plugin_info:
                plugin_info.load_count += 1
                plugin_info.last_updated = datetime.now()

            self._log_call(
                plugin.get_name(),
                subject,
                method_name,
                caller_agent,
                start_time,
                success=True
            )

            return {"success": True, "data": result}

        except Exception as e:
            if plugin_info:
                plugin_info.error_count += 1

            self._log_call(
                plugin.get_name(),
                subject,
                method_name,
                caller_agent,
                start_time,
                success=False,
                error_message=str(e)
            )

            if plugin_info and plugin_info.error_count > 3:
                plugin_info.status = PluginStatus.ERROR
                logger.warning(f"Plugin {subject} marked as ERROR due to multiple failures")

            return {"success": False, "error": str(e)}

    async def assist_parsing(self, state: SystemState, content: str) -> Dict[str, Any]:
        """调用解析辅助功能"""
        result = await self.call_plugin_method(state, "parse_assistance", content)
        return result.get("data", {"corrections": []})

    async def get_scoring_rules(self, state: SystemState) -> Dict[str, Any]:
        """获取评分规则"""
        result = await self.call_plugin_method(state, "get_scoring_rules")
        return result.get("data", {})

    async def get_feedback_templates(self, state: SystemState) -> Dict[str, Any]:
        """获取反馈模板"""
        result = await self.call_plugin_method(state, "get_feedback_templates")
        return result.get("data", {})

    async def get_knowledge_graph(self, state: SystemState) -> Dict[str, Any]:
        """获取知识图谱"""
        result = await self.call_plugin_method(state, "get_knowledge_graph")
        return result.get("data", {})

    async def execute(self, state: SystemState) -> SystemState:
        """执行插件管理流程"""
        subject = state.get("subject")

        plugin = self.get_plugin(subject)
        plugin_info = self.get_plugin_info(subject)

        if plugin and plugin_info:
            state["metadata"] = {
                **state.get("metadata", {}),
                "plugin_loaded": plugin.get_name(),
                "plugin_id": plugin_info.plugin_id,
                "plugin_status": plugin_info.status.value,
                "plugin_version": plugin_info.version,
                "supported_grades": plugin_info.supported_grades
            }
            self._log(state, "plugin_selected", "success", plugin=plugin.get_name())
        else:
            state["metadata"] = {
                **state.get("metadata", {}),
                "plugin_loaded": None,
                "plugin_status": "not_found"
            }
            self._log(state, "plugin_not_found", "warning", subject=subject)

        return state

    def get_plugin_config(self, plugin_id: str) -> Optional[PluginConfig]:
        """获取插件配置"""
        return self._configs.get(plugin_id)

    def update_plugin_config(self, plugin_id: str, config: Dict[str, Any]) -> bool:
        """更新插件配置"""
        if plugin_id not in self._configs:
            return False

        self._configs[plugin_id].custom_settings.update(config)
        self._configs[plugin_id].updated_at = datetime.now()
        return True

    def enable_plugin(self, plugin_id: str) -> bool:
        """启用插件"""
        if plugin_id not in self._plugin_info:
            return False

        self._plugin_info[plugin_id].status = PluginStatus.ACTIVE
        return True

    def disable_plugin(self, plugin_id: str) -> bool:
        """禁用插件"""
        if plugin_id not in self._plugin_info:
            return False

        self._plugin_info[plugin_id].status = PluginStatus.INACTIVE
        return True

    def get_call_logs(self, limit: int = 100) -> List[PluginCallLog]:
        """获取调用日志"""
        return self._call_logs[-limit:]

    def get_registry(self) -> PluginRegistry:
        """获取插件注册表"""
        return self._registry

    def check_plugin_compatibility(self, subject: str) -> Dict[str, Any]:
        """检查插件兼容性"""
        plugin = self._plugins.get(subject)
        if not plugin:
            return {"compatible": False, "reason": "Plugin not found"}

        plugin_info = self._plugin_info.get(plugin.get_plugin_id())
        if plugin_info and plugin_info.compatibility:
            return {
                "compatible": plugin_info.compatibility.compatible,
                "reason": plugin_info.compatibility.reason,
                "name": plugin.get_name(),
                "version": plugin.get_version(),
                "api_version": plugin.get_api_version()
            }

        return {
            "compatible": True,
            "name": plugin.get_name(),
            "version": plugin.get_version()
        }


plugin_manager = PluginManagerAgent()
