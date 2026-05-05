from enum import Enum
from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field
from datetime import datetime


class PluginStatus(str, Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    COMPATIBLE = "compatible"
    INCOMPATIBLE = "incompatible"
    ERROR = "error"
    UPDATING = "updating"


class PluginType(str, Enum):
    SUBJECT = "subject"
    SYSTEM = "system"
    FUNCTION = "function"


class PluginCompatibility(BaseModel):
    compatible: bool
    reason: str = ""
    required_version: str = ""
    installed_version: str = ""
    missing_dependencies: List[str] = Field(default_factory=list)
    api_version_mismatch: bool = False


class PluginCallLog(BaseModel):
    call_id: str
    plugin_name: str
    subject: str
    function_name: str
    caller_agent: str
    start_time: datetime
    end_time: datetime
    duration: float
    success: bool
    error_message: Optional[str] = None
    input_size: Optional[int] = None
    output_size: Optional[int] = None


class PluginInfo(BaseModel):
    plugin_id: str
    name: str
    subject: str
    plugin_type: PluginType = PluginType.SUBJECT
    version: str
    status: PluginStatus = PluginStatus.INACTIVE
    supported_grades: List[str] = Field(default_factory=list)
    description: str = ""
    author: str = ""
    dependencies: List[str] = Field(default_factory=list)
    api_version: str = "1.0"
    compatibility: Optional[PluginCompatibility] = None
    last_loaded: Optional[datetime] = None
    last_updated: Optional[datetime] = None
    load_count: int = 0
    error_count: int = 0
    config: Dict[str, Any] = Field(default_factory=dict)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class PluginConfig(BaseModel):
    plugin_id: str
    enabled: bool = True
    priority: int = 100
    timeout: int = 30
    max_retries: int = 3
    rate_limit: Optional[int] = None
    custom_settings: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)


class PluginUpdate(BaseModel):
    plugin_id: str
    old_version: str
    new_version: str
    update_time: datetime
    success: bool
    error_message: Optional[str] = None
    changes: List[str] = Field(default_factory=list)


class PluginRegistry(BaseModel):
    plugins: List[PluginInfo] = Field(default_factory=list)
    active_plugins: List[str] = Field(default_factory=list)
    registry_version: str = "1.0"
    last_scan_time: Optional[datetime] = None
