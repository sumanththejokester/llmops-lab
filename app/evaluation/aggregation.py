from app.evaluation.report import EvaluationReport
from app.evaluation.result import MetricResult


def aggregate_results(
    results: list[MetricResult],
    threshold: float = 0.0,
) -> EvaluationReport:

    if not results:
        return EvaluationReport(
            aggregate_score=0.0,
            passed=False,
        )

    aggregate_score = sum(
        result.score
        for result in results
    ) / len(results)

    passed = all(
        result.score >= threshold
        for result in results
    )

    return EvaluationReport(
        results=results,
        aggregate_score=aggregate_score,
        passed=passed,
    )