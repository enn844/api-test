from api_checker.checker import Result
from api_checker.report import render_html


def test_report_contains_summary_counts():
    results = [
        Result("case-ok", True, status_code=200, elapsed_ms=10.0),
        Result("case-bad", False, status_code=500, elapsed_ms=20.0, error="状态码 500 != 期望 200"),
    ]
    page = render_html(results)

    assert "总计 2" in page
    assert "通过 <span class=\"pass\">1</span>" in page
    assert "失败 <span class=\"fail\">1</span>" in page


def test_report_marks_failed_row():
    page = render_html([Result("bad-case", False, status_code=500, error="boom")])
    assert "row-fail" in page
    assert "bad-case" in page
    assert "boom" in page


def test_report_escapes_html():
    page = render_html([Result("<script>x</script>", True, status_code=200)])
    assert "<script>x</script>" not in page
    assert "&lt;script&gt;" in page
