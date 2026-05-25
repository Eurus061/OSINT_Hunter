"""P0: HTML 清洗 + 文本规范化 — 确定性回归测试"""

import pytest

from app.normalizer.cleaner import clean_html, normalize_text
from tests.fixtures.samples.cleaner_samples import (
    HTML_CLEAN_SAMPLES, NORMALIZE_SAMPLES, CHAIN_SAMPLES,
)


class TestCleanHTML:
    """clean_html() — HTML 标签剥离"""

    @pytest.mark.parametrize("html,expected", HTML_CLEAN_SAMPLES)
    def test_html_cleaning(self, html, expected):
        assert clean_html(html) == expected

    def test_nested_tags(self):
        result = clean_html("<div><p>Deep <b>nested</b> content</p></div>")
        assert "Deep" in result
        assert "nested" in result
        assert "content" in result

    def test_script_tags_stripped(self):
        assert "alert" in clean_html('<script>alert("xss")</script>safe text')
        assert "safe" in clean_html('<script>alert("xss")</script>safe text')

    def test_style_tags_stripped(self):
        assert clean_html('<style>.red{color:red}</style>text') == ' .red{color:red} text'

    def test_attributes_removed(self):
        assert clean_html('<a href="https://evil.com" class="link" onclick="alert(1)">Click</a>') == " Click "

    def test_self_closing_tags(self):
        result = clean_html("line1<br>line2<hr>line3<img src='x'>")
        assert "line1" in result
        assert "line2" in result
        assert "line3" in result

    def test_empty(self):
        assert clean_html("") == ""


class TestNormalizeText:
    """normalize_text() — 控制字符 + 空白规范化"""

    @pytest.mark.parametrize("text,expected", NORMALIZE_SAMPLES)
    def test_normalization(self, text, expected):
        assert normalize_text(text) == expected

    def test_newline_to_space(self):
        assert normalize_text("line1\nline2\nline3") == "line1 line2 line3"

    def test_tab_to_space(self):
        assert normalize_text("col1\tcol2\tcol3") == "col1 col2 col3"

    def test_carriage_return(self):
        assert normalize_text("text\r\nwith\rCR") == "text with CR"

    def test_vertical_tab(self):
        assert normalize_text("text\x0bmore") == "textmore"

    def test_form_feed(self):
        assert normalize_text("text\x0cmore") == "textmore"

    def test_null_byte(self):
        assert normalize_text("before\x00after") == "beforeafter"

    def test_bell_character(self):
        assert normalize_text("alert\x07!") == "alert!"

    def test_all_control_chars(self):
        text = "".join(chr(i) for i in range(32) if i not in (9, 10, 13))
        assert normalize_text(text) == ""

    def test_del_character(self):
        assert normalize_text("text\x7fnmore") == "textnmore"

    def test_mixed_whitespace_and_controls(self):
        assert normalize_text("  text\x00\x01  more  \x1f  ") == "text more"


class TestChainCleaning:
    """clean_html → normalize_text 链式调用"""

    @pytest.mark.parametrize("html,expected", CHAIN_SAMPLES)
    def test_chain(self, html, expected):
        cleaned = clean_html(html)
        normalized = normalize_text(cleaned)
        assert normalized == expected

    def test_real_html_fragment(self):
        html = """<div class="intel-card">
            <h2>CVE-2024-1234 <span class="badge">Critical</span></h2>
            <p>Description: Remote Code Execution in Windows\x00Kernel.</p>
            <p>Affected: Windows 10, 11, Server 2022.</p>
        </div>"""
        result = normalize_text(clean_html(html))
        assert "CVE-2024-1234" in result
        assert "Remote Code Execution" in result
        assert "Windows 10" in result
        assert "\x00" not in result

    def test_clean_then_normalize_preserves_ioc(self):
        html = "<p>CVE-2024-1234 at 8.8.8.8 domain evil.com</p>"
        result = normalize_text(clean_html(html))
        assert "CVE-2024-1234" in result
        assert "8.8.8.8" in result
        assert "evil.com" in result
