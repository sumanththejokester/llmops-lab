from dataclasses import dataclass
from pathlib import Path
from typing import Any

from app.regression.models import RegressionReport
from app.regression.reporter import RegressionReportWriter


@dataclass(frozen=True)
class CIRegressionResult:
    report: RegressionReport
    report_path: Path | None = None

    @property
    def exit_code(self) -> int:
        return 0 if self.report.passed else 1


class CIRegressionExecutor:
    """Execute regression evaluation and expose CI-friendly results."""

    def __init__(
        self,
        runner,
        report_path: str | None = None,
    ):
        self.runner = runner
        self.report_path = (
            Path(report_path)
            if report_path is not None
            else None
        )

    def run(
        self,
        cases,
        model: str | None = None,
        provider: str | None = None,
        **generation_kwargs: Any,
    ) -> CIRegressionResult:
        report = self.runner.run(
            cases=cases,
            model=model,
            provider=provider,
            **generation_kwargs,
        )

        written_path = None

        if self.report_path is not None:
            writer = RegressionReportWriter(
                str(self.report_path)
            )
            written_path = writer.write(report)

        return CIRegressionResult(
            report=report,
            report_path=written_path,
        )