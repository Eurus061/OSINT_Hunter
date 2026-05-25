"""P2: 飞书卡片构建 — 快照测试"""

import json

import pytest

from app.webhooks.feishu import _build_card, _gen_sign


class TestBuildCard:
    """_build_card() — 卡片 JSON 构建"""

    def test_card_with_events(self):
        card = _build_card(
            date="2026-05-17",
            total_new=42,
            critical=5,
            high=12,
            top_events=[
                {
                    "title": "CVE-2024-1234 野外利用",
                    "summary": "APT29 正在利用此漏洞进行钓鱼攻击",
                    "source_name": "CISA KEV",
                    "severity": "critical",
                    "confidence": "high",
                },
                {
                    "title": "LockBit 3.0 新变种",
                    "summary": "发现 LockBit 3.0 使用新型加密算法",
                    "source_name": "ThreatFox",
                    "severity": "high",
                    "confidence": "medium",
                },
            ],
            top_iocs=[
                {"type": "domain", "value": "evil-phish.com", "context": "Emotet C2", "source": "ThreatFox"},
                {"type": "ip", "value": "45.33.32.156", "context": "CobaltStrike C2", "source": "ThreatFox"},
            ],
            trend_direction="up",
        )

        assert card["msg_type"] == "interactive"
        assert "header" in card["card"]
        assert card["card"]["header"]["template"] == "blue"
        assert "elements" in card["card"]

        # 验证内容包含
        elements_text = json.dumps(card, ensure_ascii=False)
        assert "2026-05-17" in elements_text
        assert "42" in elements_text
        assert "evil-phish.com" in elements_text

    def test_card_empty_events(self):
        card = _build_card(
            date="2026-05-17",
            total_new=0,
            critical=0,
            high=0,
            top_events=[],
            top_iocs=[],
            trend_direction="flat",
        )
        assert card["msg_type"] == "interactive"
        assert "elements" in card["card"]
        assert len(card["card"]["elements"]) >= 1

    def test_card_with_iocs_only(self):
        """只有 IOC 没有事件"""
        card = _build_card(
            date="2026-05-17",
            total_new=10,
            critical=0,
            high=2,
            top_events=[],
            top_iocs=[
                {"type": "hash_sha256", "value": "a" * 64, "context": "LockBit payload", "source": "ThreatFox"},
            ],
            trend_direction="down",
        )
        elements_text = json.dumps(card, ensure_ascii=False)
        assert "TOP 5" in elements_text or "IOC" in elements_text

    def test_card_structure_snapshot(self):
        """快照: 卡片结构稳定性"""
        card = _build_card(
            date="2026-05-17",
            total_new=100,
            critical=10,
            high=25,
            top_events=[
                {"title": "Event 1", "summary": "Description 1", "source_name": "Src1", "severity": "critical", "confidence": "high"},
            ],
            top_iocs=[
                {"type": "ip", "value": "1.2.3.4", "context": "", "source": "Test"},
            ],
            trend_direction="up",
        )
        # 必须字段
        assert card["msg_type"] == "interactive"
        assert "card" in card
        assert "header" in card["card"]
        assert "elements" in card["card"]
        assert isinstance(card["card"]["elements"], list)
        # header 必须有 title
        assert "title" in card["card"]["header"]

    def test_trend_emoji(self):
        emojis = {"up": "📈", "down": "📉", "flat": "📊"}
        for direction, emoji in emojis.items():
            card = _build_card("2026-05-17", 0, 0, 0, [], [], direction)
            elements_text = json.dumps(card, ensure_ascii=False)
            assert emoji in elements_text


class TestGenSign:
    """飞书签名生成"""

    def test_no_secret_returns_empty(self, monkeypatch):
        from app.config import settings
        monkeypatch.setattr(settings, "feishu_secret", "")
        assert _gen_sign(1234567890) == ""

    def test_with_secret(self, monkeypatch):
        from app.config import settings
        monkeypatch.setattr(settings, "feishu_secret", "test_secret_key")
        sign = _gen_sign(1234567890)
        assert len(sign) > 0
        # Base64 编码
        import base64
        base64.b64decode(sign)  # 不应抛异常

    def test_deterministic(self, monkeypatch):
        from app.config import settings
        monkeypatch.setattr(settings, "feishu_secret", "fixed_key")
        sign1 = _gen_sign(1234567890)
        sign2 = _gen_sign(1234567890)
        assert sign1 == sign2
