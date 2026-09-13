import json
from pathlib import Path

from app.regression.models import RegressionReport


class RegressionReportWriter:
    """Persist regression reports as JSON artifacts."""

    def __init__(self, output_path: str):
        self.output_path = Path(output_path)
        self.output_path.parent.mkdir(parents=True, exist_ok=True)

    def write(self, report: RegressionReport) -> Path:
        """Write a regression report to JSON and return its path."""
        with self.output_path.open("w", encoding="utf-8") as file:
            json.dump(
                report.to_dict(),
                file,
                indent=2,
                ensure_ascii=False,
            )

        return self.output_path