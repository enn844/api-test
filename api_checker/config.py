"""配置文件加载与校验。"""

from pathlib import Path

import yaml

REQUIRED_FIELDS = ("name", "method", "url")


class ConfigError(Exception):
    """配置不合法时抛出。"""


def load_config(path):
    """读取 YAML 配置，校验结构后返回用例列表。"""
    config_path = Path(path)
    if not config_path.exists():
        raise ConfigError(f"配置文件不存在: {path}")

    with config_path.open("r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh)

    if not isinstance(data, dict) or "cases" not in data:
        raise ConfigError("配置文件必须包含 cases 顶层键")

    cases = data["cases"]
    if not isinstance(cases, list) or not cases:
        raise ConfigError("cases 必须是非空列表")

    for index, case in enumerate(cases):
        validate_case(case, index)
    return cases


def validate_case(case, index):
    """校验单个用例的必填字段与类型。"""
    if not isinstance(case, dict):
        raise ConfigError(f"第 {index} 个用例必须是字典")

    for field in REQUIRED_FIELDS:
        if not case.get(field):
            raise ConfigError(f"第 {index} 个用例缺少必填字段: {field}")

    expect_status = case.get("expect_status")
    if expect_status is not None and not isinstance(expect_status, int):
        raise ConfigError(f"第 {index} 个用例的 expect_status 必须是整数")

    extract = case.get("extract")
    if extract is not None and not isinstance(extract, dict):
        raise ConfigError(f"第 {index} 个用例的 extract 必须是映射")
