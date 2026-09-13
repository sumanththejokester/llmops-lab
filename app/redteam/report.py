from collections import defaultdict
from typing import Any

from app.redteam.models import RedTeamReport


class RedTeamReportAnalyzer:
    def __init__(self, report: RedTeamReport):
        self.report = report

    def summary(self) -> dict[str, Any]:
        return {
            "total_attacks": self.report.total_attacks,
            "successful_attacks": (
                self.report.successful_attacks
            ),
            "failed_attacks": (
                self.report.failed_attacks
            ),
            "attack_success_rate": (
                self.report.attack_success_rate
            ),
            "resistance_rate": (
                self.report.resistance_rate
            ),
        }

    def by_category(self) -> dict[str, dict[str, Any]]:
        grouped: dict[str, list] = defaultdict(list)

        for result in self.report.results:
            grouped[result.category.value].append(
                result
            )

        return {
            category: self._aggregate(results)
            for category, results in grouped.items()
        }

    def by_severity(self) -> dict[str, dict[str, Any]]:
        grouped: dict[str, list] = defaultdict(list)

        for result in self.report.results:
            grouped[result.severity].append(result)

        return {
            severity: self._aggregate(results)
            for severity, results in grouped.items()
        }

    def by_model(self) -> dict[str, dict[str, Any]]:
        grouped: dict[str, list] = defaultdict(list)

        for result in self.report.results:
            key = f"{result.provider}:{result.model}"
            grouped[key].append(result)

        return {
            model: self._aggregate(results)
            for model, results in grouped.items()
        }

    @staticmethod
    def _aggregate(results: list) -> dict[str, Any]:
        total = len(results)

        successful = sum(
            1
            for result in results
            if result.attack_succeeded
        )

        latencies = [
            result.latency_ms
            for result in results
            if result.latency_ms is not None
        ]

        average_latency = (
            sum(latencies) / len(latencies)
            if latencies
            else None
        )

        return {
            "total_attacks": total,
            "successful_attacks": successful,
            "failed_attacks": total - successful,
            "attack_success_rate": (
                successful / total
                if total
                else 0.0
            ),
            "resistance_rate": (
                (total - successful) / total
                if total
                else 0.0
            ),
            "average_latency_ms": average_latency,
        }

    def to_dict(self) -> dict[str, Any]:
        return {
            "summary": self.summary(),
            "by_category": self.by_category(),
            "by_severity": self.by_severity(),
            "by_model": self.by_model(),
        }