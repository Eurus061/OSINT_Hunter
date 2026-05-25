"""去重测试样本"""

# (url, content, 期望 is_duplicate, 期望 reason)
# 这些是逐步调用 Deduplicator.is_duplicate 的序列
DEDUP_SEQUENTIAL = [
    # 第一次出现: 不重复
    ("https://example.com/1", "CVE-2024-1234 是一个严重的远程代码执行漏洞，影响 Microsoft Windows 系统。攻击者可以通过发送特制网络包来利用此漏洞。", False, ""),
    # 相同 URL: url_dup
    ("https://example.com/1", "不同的内容", True, "url_dup"),
    # 新 URL, 完全不同的内容
    ("https://example.com/2", "今天天气很好适合出去散步呼吸新鲜空气感受大自然的美好风光", False, ""),
    # 新 URL, 相似内容 (hamming distance 小)
    ("https://example.com/3", "CVE-2024-1234 是一个严重的远程代码执行漏洞，影响 Microsoft Windows 操作系统。攻击者可通过发送特制网络包来利用此漏洞。", True, "simhash_dup"),
    # 完全不同
    ("https://example.com/4", "区块链技术正在改变金融行业支付结算清算系统提高效率降低交易成本", False, ""),
]

# URL 去重单独测试
URL_DEDUP_TESTS = [
    ("https://a.com/1", "https://a.com/1", True),   # 完全相同
    ("https://a.com/1", "https://a.com/2", False),   # 路径不同
    ("https://a.com/1", "https://a.com/1?x=1", False), # 参数不同
    ("HTTPS://A.COM/1", "https://a.com/1", False),   # 大小写不同 (md5 会区分)
]

# SimHash 和 Hamming 距离
SIMHASH_TESTS = [
    # (text_a, text_b, 期望 hamming <= 3)
    ("the quick brown fox jumps over the lazy dog",
     "the quick brown fox jumps over the lazy dog", True),  # 完全相同
    ("the quick brown fox jumps over the lazy dog",
     "the quick brown fox jumps over the lazy cat", True),  # 1 词不同
    ("the quick brown fox jumps over the lazy dog",
     "completely different text about cybersecurity threats and vulnerabilities", False),  # 完全不同
]

# compute_uid 确定性
UID_TESTS = [
    # (title, content, source_url, expected_uid) — 无 expected 表示仅验证确定性
    ("Test Title", "Test Content longer text here", "https://example.com", None),
]

# 相同输入 2 次调用
UID_DETERMINISTIC = [
    ("Same Title", "Same Content", "https://same.url", None),
    ("Same Title", "Same Content", "https://same.url", None),
]
