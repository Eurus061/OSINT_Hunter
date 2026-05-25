"""DiffEngine — 三级对比 (Exact / Structural / Drift)"""

import math
from enum import Enum
from typing import Any, Optional
from pydantic import BaseModel


class DiffSeverity(str, Enum):
    BREAKING = "breaking"
    DEGRADATION = "degradation"
    DRIFT = "drift"


class FieldDiff(BaseModel):
    path: str
    severity: DiffSeverity
    expected: Any = None
    actual: Any = None
    message: str = ""


class RegressionReport(BaseModel):
    scenario: str
    baseline_commit: str = ""
    current_commit: str = ""
    total_diffs: int = 0
    breaking: int = 0
    degradations: int = 0
    drifts: int = 0
    diffs: list[FieldDiff] = []
    summary: str = ""
    recommendation: str = "safe_to_merge"

    @property
    def score(self) -> float:
        return self.breaking * 10.0 + self.degradations * 3.0 + self.drifts * 1.0

    def compute_recommendation(self) -> str:
        s = self.score
        if s == 0:
            return "safe_to_merge"
        elif s < 5:
            return "review_required"
        elif s < 10:
            return "caution"
        else:
            return "block_merge"


class DiffEngine:
    """三级回归检测引擎"""

    SCHEMA_REQUIRED_FIELDS = {
        "analysis_result.items_detail[]": [
            "uid", "severity", "attack_type", "confidence", "summary_cn"
        ],
    }

    IOC_FIELDS = [
        "ips", "domains", "urls", "hash_sha256", "hash_md5", "hash_sha1", "emails", "cves",
    ]

    @staticmethod
    def exact_match(expected: Any, actual: Any, path: str = "$") -> list[FieldDiff]:
        """L1: 精确比对"""
        diffs = []
        if expected == actual:
            return diffs

        if type(expected) != type(actual):
            diffs.append(FieldDiff(
                path=path, severity=DiffSeverity.BREAKING,
                expected=type(expected).__name__,
                actual=type(actual).__name__,
                message=f"类型不匹配: {type(expected).__name__} vs {type(actual).__name__}",
            ))
            return diffs

        if isinstance(expected, dict):
            for key in set(list(expected.keys()) + list(actual.keys())):
                sub_diffs = DiffEngine.exact_match(
                    expected.get(key), actual.get(key), f"{path}.{key}"
                )
                diffs.extend(sub_diffs)
        elif isinstance(expected, list):
            if len(expected) != len(actual):
                diffs.append(FieldDiff(
                    path=f"{path}.length", severity=DiffSeverity.DEGRADATION,
                    expected=len(expected), actual=len(actual),
                    message=f"列表长度变化: {len(expected)} → {len(actual)}",
                ))
            for i in range(min(len(expected), len(actual))):
                diffs.extend(DiffEngine.exact_match(expected[i], actual[i], f"{path}[{i}]"))
        else:
            diffs.append(FieldDiff(
                path=path, severity=DiffSeverity.DEGRADATION,
                expected=str(expected)[:200], actual=str(actual)[:200],
                message=f"值变化",
            ))
        return diffs

    @staticmethod
    def structural_match(baseline: dict, current: dict, node_name: str = "") -> list[FieldDiff]:
        """L2: 结构化比对 — 验证 schema + 必填字段 + IOC 计数"""
        diffs = []

        # 检查 schema 必填字段
        for schema_path, required_fields in DiffEngine.SCHEMA_REQUIRED_FIELDS.items():
            items = DiffEngine._resolve_path(current, schema_path)
            if items is None:
                continue
            if isinstance(items, list):
                for i, item in enumerate(items):
                    for field in required_fields:
                        value = item.get(field) if isinstance(item, dict) else getattr(item, field, None)
                        if value is None or value == "":
                            diffs.append(FieldDiff(
                                path=f"{node_name}.{schema_path}[{i}].{field}",
                                severity=DiffSeverity.BREAKING,
                                message=f"必填字段缺失: {field}",
                            ))

        # 检查 IOC 计数一致性
        baseline_iocs = DiffEngine._count_iocs(baseline)
        current_iocs = DiffEngine._count_iocs(current)
        for ioc_type in DiffEngine.IOC_FIELDS:
            base_count = baseline_iocs.get(ioc_type, 0)
            curr_count = current_iocs.get(ioc_type, 0)
            if base_count > 0 and curr_count == 0:
                diffs.append(FieldDiff(
                    path=f"{node_name}.extracted_iocs.{ioc_type}",
                    severity=DiffSeverity.BREAKING,
                    expected=f">0 ({ioc_type})", actual="0",
                    message=f"IOC 类型完全消失: {ioc_type}",
                ))
            elif base_count > 0 and curr_count < base_count * 0.5:
                diffs.append(FieldDiff(
                    path=f"{node_name}.extracted_iocs.{ioc_type}",
                    severity=DiffSeverity.DEGRADATION,
                    expected=base_count, actual=curr_count,
                    message=f"IOC {ioc_type} 数量下降 >50%: {base_count} → {curr_count}",
                ))

        return diffs

    @staticmethod
    def drift_check(baseline: dict, current: dict, node_name: str = "") -> list[FieldDiff]:
        """L3: 漂移检测 — 聚合指标对比"""
        diffs = []

        # 严重度分布
        base_sev = DiffEngine._count_severity(baseline)
        curr_sev = DiffEngine._count_severity(current)
        base_total = sum(base_sev.values())
        curr_total = sum(curr_sev.values())

        if base_total > 0 and curr_total > 0:
            base_crit_ratio = base_sev.get("critical", 0) / base_total
            curr_crit_ratio = curr_sev.get("critical", 0) / curr_total
            if abs(base_crit_ratio - curr_crit_ratio) > 0.5:
                diffs.append(FieldDiff(
                    path=f"{node_name}.severity_distribution",
                    severity=DiffSeverity.DRIFT,
                    message=f"严重度分布偏移: critical ratio {base_crit_ratio:.1%} → {curr_crit_ratio:.1%}",
                ))

        # 去重率
        base_crawled = baseline.get("total_crawled", 0) or len(baseline.get("raw_items", []))
        base_dup = baseline.get("duplicate_count", 0)
        curr_crawled = current.get("total_crawled", 0) or len(current.get("raw_items", []))
        curr_dup = current.get("duplicate_count", 0)

        if base_crawled > 0 and curr_crawled > 0:
            base_dup_rate = base_dup / base_crawled
            curr_dup_rate = curr_dup / max(curr_crawled, 1)
            if abs(base_dup_rate - curr_dup_rate) > 0.3:
                diffs.append(FieldDiff(
                    path=f"{node_name}.duplicate_rate",
                    severity=DiffSeverity.DRIFT,
                    message=f"去重率偏移: {base_dup_rate:.1%} → {curr_dup_rate:.1%}",
                ))

        return diffs

    @staticmethod
    def compare_nodes(
        baseline_records: list, current_records: list, scenario: str = ""
    ) -> RegressionReport:
        """完整对比: 对所有节点输出执行三级检测"""
        all_diffs = []
        base_by_node = {r.node_name: r for r in baseline_records
                        if hasattr(r, "node_name")}
        curr_by_node = {r.node_name: r for r in current_records
                        if hasattr(r, "node_name")}

        for node_name in set(list(base_by_node.keys()) + list(curr_by_node.keys())):
            base = base_by_node.get(node_name)
            curr = curr_by_node.get(node_name)

            if base is None:
                all_diffs.append(FieldDiff(
                    path=f"{node_name}", severity=DiffSeverity.BREAKING,
                    message=f"节点消失: {node_name}",
                ))
                continue
            if curr is None:
                all_diffs.append(FieldDiff(
                    path=f"{node_name}", severity=DiffSeverity.BREAKING,
                    message=f"新增节点: {node_name} (不在基线中)",
                ))
                continue

            base_delta = base.state_delta if hasattr(base, "state_delta") else base
            curr_delta = curr.state_delta if hasattr(curr, "state_delta") else curr

            if node_name in ("normalize",):
                all_diffs.extend(DiffEngine.exact_match(base_delta, curr_delta, node_name))
            elif node_name in ("analyze", "crawl", "translate"):
                all_diffs.extend(DiffEngine.structural_match(base_delta, curr_delta, node_name))
                all_diffs.extend(DiffEngine.drift_check(base_delta, curr_delta, node_name))
            else:
                all_diffs.extend(DiffEngine.drift_check(base_delta, curr_delta, node_name))

        breaking = sum(1 for d in all_diffs if d.severity == DiffSeverity.BREAKING)
        degradations = sum(1 for d in all_diffs if d.severity == DiffSeverity.DEGRADATION)
        drifts = sum(1 for d in all_diffs if d.severity == DiffSeverity.DRIFT)

        report = RegressionReport(
            scenario=scenario,
            total_diffs=len(all_diffs),
            breaking=breaking,
            degradations=degradations,
            drifts=drifts,
            diffs=all_diffs,
            summary=f"BREAKING={breaking} DEGRADATION={degradations} DRIFT={drifts}",
        )
        report.recommendation = report.compute_recommendation()
        return report

    # ── Helpers ──

    @staticmethod
    def _resolve_path(data: dict, path: str) -> Any:
        parts = path.replace("[]", "").split(".")
        current = data
        for part in parts:
            if isinstance(current, dict):
                current = current.get(part)
            elif isinstance(current, list):
                return current
            else:
                return None
        return current

    @staticmethod
    def _count_iocs(data: dict) -> dict[str, int]:
        counts = {}
        items = data.get("normalized_items", [])
        if not items:
            items = data.get("translated_items", [])
        for item in items:
            iocs = item.get("extracted_iocs", {})
            for field in DiffEngine.IOC_FIELDS:
                counts[field] = counts.get(field, 0) + len(iocs.get(field, []))
        return counts

    @staticmethod
    def _count_severity(data: dict) -> dict[str, int]:
        counts = {}
        items = data.get("normalized_items", [])
        if not items:
            detail = data.get("analysis_result", {}).get("items_detail", [])
            for d in detail:
                sev = d.get("severity", "unknown")
                counts[sev] = counts.get(sev, 0) + 1
        return counts
