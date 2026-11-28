# 接口一键验收工具

配置驱动 + 断言 + HTML 报告的接口验收脚本，带单元测试与 CI。

> 本仓库为**个人独立实现版本**，被测对象是本地模拟服务（`demo_server.py`），
> 不含任何真实业务接口、公司配置或内部地址，可公开用于演示与面试展示。

## 三步跑通

```bash
pip install -r requirements.txt

# 1) 起本地演示服务
python demo_server.py &

# 2) 跑验收，产出 HTML 报告
python -m api_checker --config configs/demo.yaml --out reports/api-report.html

# 3) 跑单元测试
pytest -v
```

## 目录

| 路径 | 作用 |
|---|---|
| `api_checker/config.py` | 读取与校验 YAML 配置 |
| `api_checker/checker.py` | 执行请求、状态码与字段断言、变量提取 |
| `api_checker/report.py` | 渲染 HTML 报告 |
| `api_checker/__main__.py` | 命令行入口 |
| `configs/demo.yaml` | 演示用例（含接口依赖：登录拿 token 再访问） |
| `demo_server.py` | 本地假接口，CI 用它做冒烟，不依赖外网 |
| `tests/` | 单元测试 + 端到端测试 |
| `e2e/` | Playwright UI 自动化（需本地装浏览器） |
| `.github/workflows/ci.yml` | push / PR / 每日定时触发，测试报告与接口报告作 artifact |

## 配置写法

```yaml
cases:
  - name: "登录"
    method: POST
    url: "http://127.0.0.1:8765/login"
    json: {username: demo, password: demo123}
    expect_status: 200
    expect_json_contains: {authenticated: true}
    extract:
      token: "$.token"          # 提取后可在后续用例用 ${token}
  - name: "受保护接口"
    method: GET
    url: "http://127.0.0.1:8765/profile?token=${token}"
    expect_status: 200
```

## 设计取舍（面试可讲）

- **配置与代码分离**：用例改 YAML 不改代码，非开发人员也能维护。
- **断言分两层**：状态码判断"通不通"，`expect_json_contains` 判断"对不对"。
- **依赖处理**：`extract` 提取变量 + `${变量}` 占位，按顺序串行执行。
- **可测试性**：`check_one` 接受注入的 `session`，单元测试用假 session，不依赖网络。
