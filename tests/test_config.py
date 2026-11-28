import pytest

from api_checker.config import ConfigError, load_config


def test_load_valid_config(tmp_path):
    cfg = tmp_path / "c.yaml"
    cfg.write_text(
        "cases:\n"
        "  - name: demo\n"
        "    method: GET\n"
        "    url: http://127.0.0.1/x\n"
        "    expect_status: 200\n",
        encoding="utf-8",
    )
    cases = load_config(cfg)
    assert len(cases) == 1
    assert cases[0]["name"] == "demo"


def test_missing_file_raises(tmp_path):
    with pytest.raises(ConfigError, match="配置文件不存在"):
        load_config(tmp_path / "nope.yaml")


def test_missing_required_field_raises(tmp_path):
    cfg = tmp_path / "c.yaml"
    cfg.write_text("cases:\n  - name: demo\n    method: GET\n", encoding="utf-8")
    with pytest.raises(ConfigError, match="url"):
        load_config(cfg)


def test_empty_cases_raises(tmp_path):
    cfg = tmp_path / "c.yaml"
    cfg.write_text("cases: []\n", encoding="utf-8")
    with pytest.raises(ConfigError, match="非空列表"):
        load_config(cfg)


def test_expect_status_must_be_int(tmp_path):
    cfg = tmp_path / "c.yaml"
    cfg.write_text(
        "cases:\n"
        "  - name: demo\n"
        "    method: GET\n"
        "    url: http://127.0.0.1/x\n"
        "    expect_status: \"200\"\n",
        encoding="utf-8",
    )
    with pytest.raises(ConfigError, match="expect_status"):
        load_config(cfg)
