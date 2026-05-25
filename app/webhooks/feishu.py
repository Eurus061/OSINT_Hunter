"""
飞书 Webhook 日报推送模块

使用飞书自定义机器人 Webhook，发送威胁情报日报卡片消息。
配置: .env 中设置 FEISHU_WEBHOOK_URL 和 FEISHU_SECRET (签名校验，可选)
"""

import time
import hashlib
import hmac
import base64
import logging
from datetime import datetime, timezone, timedelta

import httpx

from app.config import settings
from app.database.crud import get_daily_briefing_data

logger = logging.getLogger(__name__)


def _gen_sign(timestamp: int) -> str:
    """飞书签名校验 (如果配置了 secret)"""
    if not settings.feishu_secret:
        return ""
    string_to_sign = f"{timestamp}\n{settings.feishu_secret}"
    hmac_code = hmac.new(
        string_to_sign.encode("utf-8"), digestmod=hashlib.sha256
    ).digest()
    return base64.b64encode(hmac_code).decode("utf-8")


def _build_card(
    date: str,
    total_new: int,
    critical: int,
    high: int,
    top_events: list[dict],
    top_iocs: list[dict],
    trend_direction: str,
) -> dict:
    """构建飞书消息卡片 JSON"""

    event_lines = []
    for i, ev in enumerate(top_events[:5], 1):
        severity_emoji = {"critical": "🔴", "high": "🟠", "medium": "🔵", "low": "🟢"}.get(
            ev.get("severity", "unknown"), "⚪"
        )
        event_lines.append(
            f"{i}. [{ev.get('cve', ev.get('title', 'N/A'))}] {ev.get('summary', '')[:80]}\n"
            f"   来源: {ev.get('source_name', '?')} | 严重度: {severity_emoji} {ev.get('severity', '?')}"
        )

    ioc_lines = []
    for ioc in top_iocs[:5]:
        ioc_lines.append(f"• {ioc.get('value', '?')} — {ioc.get('context', ioc.get('type', ''))} — {ioc.get('source', '?')}")

    trend_emoji = {"up": "📈", "down": "📉", "flat": "📊"}.get(trend_direction, "📊")

    elements: list[dict] = [
        {
            "tag": "markdown",
            "content": f"📊 **OSINT 威胁情报日报 — {date}**\n\n"
                       f"🔥 今日新增: **{total_new}** 条 | "
                       f"严重: **{critical}** | "
                       f"高危: **{high}**",
        },
        {"tag": "hr"},
    ]

    if top_events:
        elements.append({
            "tag": "markdown",
            "content": "🚨 **重点事件**\n\n" + "\n\n".join(event_lines),
        })
        elements.append({"tag": "hr"})

    if top_iocs:
        elements.append({
            "tag": "markdown",
            "content": "📋 **今日 IOC TOP 5**\n\n" + "\n".join(ioc_lines),
        })
        elements.append({"tag": "hr"})

    elements.append({
        "tag": "markdown",
        "content": f"{trend_emoji} **近 7 天趋势**: {trend_direction}\n\n"
                   f"⏰ 生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M')} CST",
    })

    elements.append({
        "tag": "note",
        "elements": [{"tag": "plain_text", "content": "OSINT Hunter — 自动化威胁情报采集分析系统"}],
    })

    return {
        "msg_type": "interactive",
        "card": {
            "header": {
                "title": {"tag": "plain_text", "content": f"🛡️ OSINT 威胁情报日报 — {date}"},
                "template": "blue",
            },
            "elements": elements,
        },
    }


async def send_feishu_webhook(card: dict, webhook_url: str | None = None) -> bool:
    """发送飞书 Webhook 消息"""
    url = webhook_url or settings.feishu_webhook_url
    if not url:
        logger.warning("[Feishu] FEISHU_WEBHOOK_URL 未配置，跳过推送")
        return False

    timestamp = int(time.time())
    sign = _gen_sign(timestamp)

    payload = {
        "timestamp": str(timestamp),
        "sign": sign,
        **card,
    }

    async with httpx.AsyncClient(timeout=15) as client:
        try:
            resp = await client.post(url, json=payload)
            resp.raise_for_status()
            result = resp.json()
            if result.get("code") == 0:
                logger.info("[Feishu] 日报推送成功")
                return True
            else:
                logger.error(f"[Feishu] 推送失败: {result}")
                return False
        except Exception as e:
            logger.error(f"[Feishu] 推送异常: {e}")
            return False


async def send_daily_briefing(date: str | None = None, webhook_url: str | None = None) -> dict:
    """组装日报数据并推送到飞书"""
    if date is None:
        date = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    data = await get_daily_briefing_data(date)

    if not data["total_new"] and not data["top_events"]:
        return {"success": False, "message": f"{date} 暂无新情报", "date": date}

    card = _build_card(
        date=date,
        total_new=data["total_new"],
        critical=data["critical"],
        high=data["high"],
        top_events=data["top_events"],
        top_iocs=data["top_iocs"],
        trend_direction=data["trend_direction"],
    )

    ok = await send_feishu_webhook(card, webhook_url=webhook_url)
    return {
        "success": ok,
        "date": date,
        "message": "推送成功" if ok else "推送失败，请检查 Webhook 配置",
        "card_preview": card if ok else None,
    }


def build_briefing_html(data: dict, date: str) -> str:
    """生成日报 HTML (用于前端预览)"""
    critical = data.get("critical", 0)
    high = data.get("high", 0)
    total = data.get("total_new", 0)
    events = data.get("top_events", [])
    iocs = data.get("top_iocs", [])
    trend = data.get("trend_direction", "flat")
    trend_text = {"up": "上升 ↑", "down": "下降 ↓", "flat": "平稳 →"}.get(trend, trend)

    html = f"""<h1>📊 OSINT 威胁情报日报 — {date}</h1>

<h2>1. 执行摘要</h2>
<p>📅 统计日期: <strong>{date}</strong></p>
<ul>
    <li>🔥 今日新增情报: <strong>{total}</strong> 条</li>
    <li>🔴 严重威胁: <strong>{critical}</strong> 条</li>
    <li>🟠 高危威胁: <strong>{high}</strong> 条</li>
    <li>📈 近 7 天趋势: <strong>{trend_text}</strong></li>
</ul>

<hr>

<h2>2. 重点威胁事件</h2>
"""

    if events:
        for i, ev in enumerate(events, 1):
            sev = ev.get("severity", "unknown")
            sev_emoji = {"critical": "🔴", "high": "🟠", "medium": "🔵", "low": "🟢"}.get(sev, "⚪")
            html += f"""
<h3>{i}. {ev.get('title', '未命名事件')}</h3>
<ul>
    <li>来源: {ev.get('source_name', '?')}</li>
    <li>严重度: {sev_emoji} {sev}</li>
    <li>可信度: {ev.get('confidence', '?')}</li>
    <li>攻击类型: {ev.get('attack_type', '未分类')}</li>
    <li>摘要: {ev.get('summary', '暂无')[:200]}</li>
</ul>
"""
    else:
        html += "<p>暂无重点威胁事件。</p>"

    html += "<hr>\n<h2>3. IOC 指标</h2>\n"

    if iocs:
        html += """
<table>
    <tr><th>类型</th><th>值</th><th>来源</th></tr>
"""
        for ioc in iocs:
            html += f"    <tr><td>{ioc.get('type', '?')}</td><td><code>{ioc.get('value', '?')}</code></td><td>{ioc.get('source', '?')}</td></tr>\n"
        html += "</table>\n"
    else:
        html += "<p>暂无 IOC 数据。</p>"

    html += f"""
<hr>
<h2>4. 情报覆盖</h2>
<p>数据来源: {', '.join(data.get('sources', ['N/A']))}。</p>
<p>⏰ 生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M')} CST</p>
"""
    return html
