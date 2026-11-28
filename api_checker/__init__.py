"""接口一键验收工具：配置驱动 + 断言 + HTML 报告。"""

from .config import ConfigError, load_config
from .checker import Result, check_one, run_all
from .report import render_html

__all__ = ["ConfigError", "load_config", "Result", "check_one", "run_all", "render_html"]
