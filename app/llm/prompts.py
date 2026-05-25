SYSTEM_PROMPT = """你是一个专业的威胁情报分析专家。
你的职责是基于真实爬取数据进行分析，严禁编造任何信息。
不确定的地方必须标注 "unknown" 或 "low confidence"。"""


EXTRACT_STRUCTURED_PROMPT = """从以下威胁情报文本中提取结构化信息。

文本内容:
{content}

返回严格的 JSON 对象 (不要 markdown 代码块):
{{
    "summary_cn": "200 字以内中文摘要",
    "threat_actors": ["相关攻击组织名称，没有则为空数组"],
    "attack_type": "ransomware|phishing|apt|ddos|malware|exploit|data_leak|vulnerability|other",
    "severity": "critical|high|medium|low|unknown",
    "confidence": "high|medium|low",
    "target_industries": ["受影响的行业"],
    "target_regions": ["受影响的地区"],
    "ttps": [
        {{
            "technique_id": "T1566.001",
            "technique_name": "Spearphishing Attachment",
            "tactic": "Initial Access"
        }}
    ],
    "iocs_from_text": {{
        "ips": ["IP地址列表"],
        "domains": ["域名列表"],
        "urls": ["URL列表"],
        "hashes": ["文件Hash列表"]
    }}
}}"""


ANALYZE_BATCH_PROMPT = """基于以下 {count} 条威胁情报数据，进行综合分析。

情报摘要列表:
{summaries}

请分析 (返回 JSON):
{{
    "overall_assessment": "整体态势评估 (200字以内)",
    "key_events": [{{"title": "事件名称", "description": "简述", "severity": "critical|high|medium|low"}}],
    "emerging_threats": ["新兴威胁趋势"],
    "most_active_actors": ["最活跃的攻击组织"],
    "common_ttps": ["常见的攻击技术"],
    "high_confidence_findings": ["高可信度发现"],
    "information_gaps": ["信息缺口"]
}}"""


REPORT_PROMPT = """基于以下威胁情报分析结果，生成一份中文威胁情报分析报告。

分析结果:
{analysis_result}

原始情报数量: {total_items}
涉及情报源: {sources}

报告格式:
---
# 威胁情报分析报告

## 1. 执行摘要
(3-5 句话概括核心发现)

## 2. 主要事件概览
(按时间线和严重程度描述)

## 3. 威胁行为体分析
(活跃攻击组织 + 归因可信度)

## 4. 攻击技术分析 (TTP)
(列出技术 + MITRE ATT&CK 映射)

## 5. IOC 清单
(关键 IP / 域名 / URL / Hash，标注可信度)

## 6. 情报可信度评估
(整体置信度 + 理由)

## 7. 信息缺口与建议
(哪些方面需要更多情报)
---

要求:
- 使用自然语言，禁止输出 JSON
- 不确定的地方标注 "unknown" 或 "low confidence"
- 所有结论必须有依据
- 禁止编造任何 IOC 或事件"""
