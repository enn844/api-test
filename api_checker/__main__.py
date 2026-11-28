"""命令行入口：python -m api_checker --config configs/demo.yaml"""

import argparse
import os
import sys

from .checker import run_all
from .config import ConfigError, load_config
from .report import render_html


def main(argv=None):
    parser = argparse.ArgumentParser(description="接口一键验收工具")
    parser.add_argument("--config", required=True, help="用例配置 YAML 路径")
    parser.add_argument("--out", default="reports/api-report.html", help="HTML 报告输出路径")
    args = parser.parse_args(argv)

    try:
        cases = load_config(args.config)
    except ConfigError as exc:
        print("配置错误: %s" % exc, file=sys.stderr)
        return 2

    results = run_all(cases)

    out_dir = os.path.dirname(args.out) or "."
    os.makedirs(out_dir, exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as fh:
        fh.write(render_html(results))

    for item in results:
        print("%s  %s  status=%s  %s" % ("PASS" if item.passed else "FAIL", item.name, item.status_code, item.error or ""))

    failed = sum(1 for item in results if not item.passed)
    print("总计 %d，失败 %d，报告: %s" % (len(results), failed, args.out))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
