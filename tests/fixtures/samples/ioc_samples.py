"""IOC 提取测试样本 — 覆盖正常/边界/异常用例"""

# (输入文本, 期望的 ExtractedEntities 字典)
IOC_SAMPLES = [
    # ═══ IP 提取 ═══
    ("公网IP: 8.8.8.8", {"ips": ["8.8.8.8"]}),
    ("多个公网IP: 1.1.1.1 和 8.8.4.4", {"ips": ["1.1.1.1", "8.8.4.4"]}),
    ("私有IP不应提取: 192.168.1.1", {"ips": []}),
    ("10段私有IP: 10.0.0.1", {"ips": []}),
    ("127回环: 127.0.0.1", {"ips": []}),
    ("172.16段私有: 172.16.5.5", {"ips": []}),
    ("172.31段私有: 172.31.255.255", {"ips": []}),
    ("172.32段公网: 172.32.1.1", {"ips": ["172.32.1.1"]}),
    ("混合: 8.8.8.8 和 192.168.1.1 和 10.0.0.1", {"ips": ["8.8.8.8"]}),
    ("不是IP: 999.999.999.999", {"ips": []}),
    ("IP在URL中: https://192.168.1.1/admin", {"ips": [], "urls": ["https://192.168.1.1/admin"]}),

    # ═══ 域名提取 ═══
    ("简单域名: evil.com", {"domains": ["evil.com"]}),
    ("子域名: sub.dom.evil.co.uk", {"domains": ["sub.dom.evil.co.uk"]}),
    ("多域名: evil.com 和 malware.net", {"domains": ["evil.com", "malware.net"]}),
    ("中文域名: 恶意.中国", {"domains": []}),
    ("带端口的域名: evil.com:8080", {"domains": ["evil.com"]}),
    ("带路径的域名: evil.com/path", {"domains": ["evil.com"]}),
    ("下划线域名: evil_domain.com", {"domains": []}),

    # ═══ URL 提取 ═══
    ("HTTP URL: http://evil.com/malware.exe", {"urls": ["http://evil.com/malware.exe"]}),
    ("HTTPS URL: https://secure.evil.com/path?q=1", {"urls": ["https://secure.evil.com/path?q=1"]}),
    ("多URL: http://a.com 和 https://b.com", {"urls": ["http://a.com", "https://b.com"]}),
    ("IP URL: http://10.0.0.1/payload", {"urls": ["http://10.0.0.1/payload"]}),
    ("括号内URL: (https://evil.com)", {"urls": ["https://evil.com"]}),

    # ═══ Hash 提取 ═══
    ("SHA256: a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8a9b0c1d2e3f4a5b6c7d8e9f0a1b2",
     {"hash_sha256": ["a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8a9b0c1d2e3f4a5b6c7d8e9f0a1b2"]}),
    ("大写SHA256: A1B2C3D4E5F6A7B8C9D0E1F2A3B4C5D6E7F8A9B0C1D2E3F4A5B6C7D8E9F0A1B2",
     {"hash_sha256": ["A1B2C3D4E5F6A7B8C9D0E1F2A3B4C5D6E7F8A9B0C1D2E3F4A5B6C7D8E9F0A1B2"]}),
    ("MD5: a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6",
     {"hash_md5": ["a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6"]}),
    ("SHA1: a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8a9b0",
     {"hash_sha1": ["a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8a9b0"]}),
    ("SHA1不重复SHA256: 当同一文本同时包含SHA256和SHA1时",
     {}),  # 需要额外字段
    ("32位非hex: zzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzz", {"hash_md5": []}),
    ("64位非hex: z" * 64, {"hash_sha256": []}),
    ("混合大小写MD5: A1b2C3d4E5f6A7b8C9d0E1f2A3b4C5d6",
     {"hash_md5": ["A1b2C3d4E5f6A7b8C9d0E1f2A3b4C5d6"]}),

    # ═══ CVE 提取 ═══
    ("CVE-2024-1234", {"cves": ["CVE-2024-1234"]}),
    ("小写: cve-2024-56789", {"cves": ["cve-2024-56789"]}),  # 保留原大小写
    ("多年份: CVE-2023-1234 和 CVE-2024-5678", {"cves": ["CVE-2023-1234", "CVE-2024-5678"]}),
    ("短编号不提取: CVE-2024-12", {"cves": []}),
    ("超长编号: CVE-2024-1234567", {"cves": ["CVE-2024-1234567"]}),
    ("嵌入文本: 漏洞编号为 CVE-2024-1234 影响严重", {"cves": ["CVE-2024-1234"]}),
    ("非CVE: CVE-202-12345", {"cves": []}),

    # ═══ Email 提取 ═══
    ("简单email: phish@evil.com", {"emails": ["phish@evil.com"]}),
    ("复杂email: user+tag@sub.dom.co.uk", {"emails": ["user+tag@sub.dom.co.uk"]}),
    ("多email: a@b.com 和 c@d.org", {"emails": ["a@b.com", "c@d.org"]}),

    # ═══ 空/无匹配 ═══
    # ═══ Benign URL 过滤 ═══
    ("微信文章链接: https://mp.weixin.qq.com/s/7lsUdbrxkDy4P5pZhEWv7Q", {"urls": []}),
    ("GitHub链接: https://github.com/user/repo", {"urls": []}),
    ("百度链接: https://www.baidu.com/s?wd=test", {"urls": []}),
    ("StackOverflow: https://stackoverflow.com/questions/123", {"urls": []}),
    ("多良性URL: https://github.com/a 和 https://mp.weixin.qq.com/s/test", {"urls": []}),
    ("恶意域名URL: https://evil-malware.com/payload.exe", {"urls": ["https://evil-malware.com/payload.exe"]}),
    ("混合URL: https://evil-phish.net/login 和 https://github.com/blog", {"urls": ["https://evil-phish.net/login"]}),
    ("IP-based URL保留: http://10.0.0.1/payload", {"urls": ["http://10.0.0.1/payload"]}),
    ("Wikipedia: https://en.wikipedia.org/wiki/Malware", {"urls": []}),
    ("YouTube链接: https://youtube.com/watch?v=test", {"urls": []}),

    # ═══ 空/无匹配 ═══
    ("空字符串", {}),
    ("纯中文文本无IOC", {}),
    ("只有标点符号 , . ! ?", {}),

    # ═══ 真实威胁情报模拟 ═══
    # 注: email/domain 正则中的 \w 在 Python 3 匹配中文字符,
    # 导致紧邻中文的 IOC 被连带捕获。以下用例在 IOC 周围加空格/英文分隔。
    (
        "APT29 uses CVE-2024-1234 phish@evil.com C2 at 45.33.32.156 domain c2.evil.net "
        "SHA256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        {
            "cves": ["CVE-2024-1234"],
            "emails": ["phish@evil.com"],
            "ips": ["45.33.32.156"],
            "domains": ["c2.evil.net", "evil.com"],  # 完整域名 + email中域名
            "hash_sha256": ["e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"],
        },
    ),
    # CVE 紧邻中文: ASCII-only lookaround 正确识别边界
    (
        "APT29利用CVE-2024-1234漏洞攻击",
        {"cves": ["CVE-2024-1234"]},
    ),
    # email 正则不再匹配中文: ASCII-only 字符类正确提取
    (
        "发送邮件phish@evil.com进行钓鱼",
        {"emails": ["phish@evil.com"]},
    ),
]


def get_ioc_samples():
    """返回 (input_text, expected_dict) 迭代器"""
    return IOC_SAMPLES
