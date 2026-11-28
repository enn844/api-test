"""端到端：起一个本地假服务，跑完整工具链路。"""

import importlib.util
from pathlib import Path

from api_checker.checker import run_all

DEMO = Path(__file__).resolve().parent.parent / "demo_server.py"


def _load_demo_server():
    spec = importlib.util.spec_from_file_location("demo_server", DEMO)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_end_to_end_with_dependency():
    demo = _load_demo_server()
    httpd = demo.serve(0)
    port = httpd.server_address[1]
    base = f"http://127.0.0.1:{port}"
    try:
        cases = [
            {
                "name": "登录获取 token",
                "method": "POST",
                "url": f"{base}/login",
                "json": {"username": "demo", "password": "demo123"},
                "expect_status": 200,
                "expect_json_contains": {"authenticated": True},
                "extract": {"token": "$.token"},
            },
            {
                "name": "带 token 访问个人信息",
                "method": "GET",
                "url": f"{base}/profile?token=${{token}}",
                "expect_status": 200,
                "expect_json_contains": {"ok": True},
            },
            {
                "name": "未携带 token 应被拒绝",
                "method": "GET",
                "url": f"{base}/profile",
                "expect_status": 401,
            },
        ]
        results = run_all(cases)
        assert [r.passed for r in results] == [True, True, True]
    finally:
        httpd.shutdown()
