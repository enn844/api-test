"""HTML 报告渲染。"""

import html

TEMPLATE = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<title>__TITLE__</title>
<style>
body{font-family:-apple-system,"Segoe UI",Arial,sans-serif;margin:24px;color:#222}
table{border-collapse:collapse;width:100%}
th,td{border:1px solid #ddd;padding:8px 10px;text-align:left;font-size:14px}
th{background:#f5f5f5}
.pass{color:#1a7f37;font-weight:600}
.fail{color:#c62828;font-weight:600}
tr.row-fail{background:#fff5f5}
.summary{margin-bottom:16px;font-size:15px}
</style>
</head>
<body>
<h2>__TITLE__</h2>
<div class="summary">总计 __TOTAL__ ｜ 通过 <span class="pass">__PASSED__</span> ｜ 失败 <span class="fail">__FAILED__</span> ｜ 总耗时 __ELAPSED__ ms</div>
<table>
<thead>
<tr><th>#</th><th>用例</th><th>结果</th><th>状态码</th><th>耗时(ms)</th><th>说明</th></tr>
</thead>
<tbody>
__ROWS__
</tbody>
</table>
</body>
</html>
"""


def render_html(results, title="接口验收报告"):
    """把结果列表渲染成可独立打开的 HTML。"""
    total = len(results)
    passed = sum(1 for item in results if item.passed)
    failed = total - passed
    elapsed = round(sum(item.elapsed_ms or 0 for item in results), 2)

    rows = []
    for index, item in enumerate(results, start=1):
        css = "pass" if item.passed else "fail"
        label = "通过" if item.passed else "失败"
        row_class = "" if item.passed else ' class="row-fail"'
        rows.append(
            "<tr%s><td>%d</td><td>%s</td><td class=\"%s\">%s</td><td>%s</td><td>%s</td><td>%s</td></tr>"
            % (
                row_class,
                index,
                html.escape(str(item.name)),
                css,
                label,
                html.escape(str(item.status_code if item.status_code is not None else "-")),
                html.escape(str(item.elapsed_ms if item.elapsed_ms is not None else "-")),
                html.escape(str(item.error or "")),
            )
        )

    return (
        TEMPLATE.replace("__TITLE__", html.escape(title))
        .replace("__TOTAL__", str(total))
        .replace("__PASSED__", str(passed))
        .replace("__FAILED__", str(failed))
        .replace("__ELAPSED__", str(elapsed))
        .replace("__ROWS__", "\n".join(rows))
    )
