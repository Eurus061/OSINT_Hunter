"""文本清洗测试样本"""

# (input_html, expected_cleaned_text)
# clean_html 将每个 HTML 标签替换为一个空格，不做空白规范化
HTML_CLEAN_SAMPLES = [
    ("<p>Hello World</p>", " Hello World "),
    ("<div><span>嵌套</span>标签</div>", "  嵌套 标签 "),
    ('<a href="https://evil.com">点击</a>', " 点击 "),
    ("纯文本无标签", "纯文本无标签"),
    ("", ""),
    ("<script>alert(\"xss\")</script> safe", ' alert("xss")  safe'),
    ("<br><hr><img src='x'>", "   "),
    ("<p>第一段</p><p>第二段</p>", " 第一段  第二段 "),
]

# (input_text, expected_normalized)
NORMALIZE_SAMPLES = [
    ("正常文本", "正常文本"),
    ("多   空格   压缩", "多 空格 压缩"),
    ("换行\n制表\t合并", "换行 制表 合并"),
    ("  首尾空白  ", "首尾空白"),
    # 控制字符
    ("文本\x00包含\x08控制\x1f字符\x7f清理", "文本包含控制字符清理"),
    ("\x0b垂直制表\x0c换页", "垂直制表换页"),
    # 混合
    ("  文本\x00内容\x1f清理  ", "文本内容清理"),
    ("", ""),
    ("\x00\x01\x02", ""),  # 全部是控制字符
]

# 链式调用: clean_html + normalize_text
CHAIN_SAMPLES = [
    ("<p>CVE-2024-1234  漏洞  \x00详情</p>", "CVE-2024-1234 漏洞 详情"),
    ("<div>\n\t<p>第一段</p>\n\t<p>第二段</p>\n</div>", "第一段 第二段"),
]
