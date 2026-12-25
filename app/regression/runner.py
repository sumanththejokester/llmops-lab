from app.regression.gates import (
    QualityGateReport,
    QualityGateResult,
)
from app.regression.models import (
    RegressionCase,
    RegressionCaseResult,
    RegressionConfig,
    RegressionReport,
)


class RegressionRunner:
    def __init__(self, pipeline, config=None):
        self.pipeline = pipeline
        self.config = config or RegressionConfig()
        self._validate_config()

    def run(
        self,
        cases,
        model=None,
        provider=None,
        checkpoint_context=None,
        cancelled=None,
        **generation_kwargs,
    ):
        if not cases:
            raise ValueError(
                "At least one regression case is required"
            )

        results = []

        for case in cases:
            if cancelled and cancelled():
                break
            identity = checkpoint_context.identity(
                case_id=case.case_id,
                model=model,
                provider=provider,
                config=self.config.__dict__,
                generation_kwargs=generation_kwargs,
                expected_output=case.expected_output,
            ) if checkpoint_context else None
            if checkpoint_context and (cached := checkpoint_context.load(case.case_id, identity)) is not None:
                results.append(_from_checkpoint(cached))
                continue
            pipeline_result = self.pipeline.run(
                input_text=case.input,
                expected_output=case.expected_output,
                model=model,
                provider=provider,
                **generation_kwargs,
            )

            evaluation = pipeline_result.evaluation
            report = evaluation.report

            if report is None:
                raise ValueError(
                    f"Evaluation report is missing for "
                    f"case '{case.case_id}'"
                )

            score = report.aggregate_score

            score_delta = None

            if case.baseline_score is not None:
                score_delta = (
                    score - case.baseline_score
                )

            metric_scores = {
                result.name: result.score
                for result in report.results
            }

            quality_gates = self._evaluate_gates(
                score=score,
                baseline_score=case.baseline_score,
                metric_scores=metric_scores,
            )

            failure_reason = self._build_failure_reason(
                quality_gates
            )

            case_result = RegressionCaseResult(
                    case_id=case.case_id,
                    score=score,
                    passed=quality_gates.passed,
                    baseline_score=case.baseline_score,
                    score_delta=score_delta,
                    failure_reason=failure_reason,
                    metric_scores=metric_scores,
                    quality_gates=quality_gates,
                    metadata={
                        "evaluation_id": (
                            evaluation.evaluation_id
                        ),
                        "run_id": evaluation.run_id,
                        "trace_id": evaluation.trace_id,
                    },
                )
            results.append(case_result)
            if checkpoint_context:
                checkpoint_context.save(case.case_id, identity, case_result.to_dict())

        return RegressionReport(
            results=results,
            passed=all(
                result.passed
                for result in results
            ),
            metadata={
                "minimum_score": (
                    self.config.minimum_score
                ),
                "maximum_allowed_drop": (
                    self.config.maximum_allowed_drop
                ),
                "metric_thresholds": (
                    self.config.metric_thresholds
                ),
                "model": model,
                "provider": provider,
            },
        )

    def _evaluate_gates(
        self,
        score: float,
        baseline_score: float | None,
        metric_scores: dict[str, float],
    ) -> QualityGateReport:
        gates = []

        minimum_score_passed = (
            score >= self.config.minimum_score
        )

        gates.append(
            QualityGateResult(
                name="minimum_score",
                passed=minimum_score_passed,
                actual=score,
                threshold=self.config.minimum_score,
                message=(
                    None
                    if minimum_score_passed
                    else (
                        f"Score {score:.4f} is below "
                        f"minimum threshold "
                        f"{self.config.minimum_score:.4f}"
                    )
                ),
            )
        )

        if baseline_score is not None:
            drop = baseline_score - score
            baseline_passed = (
                drop <= self.config.maximum_allowed_drop
            )

            gates.append(
                QualityGateResult(
                    name="maximum_allowed_drop",
                    passed=baseline_passed,
                    actual=drop,
                    threshold=(
                        self.config.maximum_allowed_drop
                    ),
                    message=(
                        None
                        if baseline_passed
                        else (
                            f"Score dropped by {drop:.4f}, "
                            f"exceeding allowed drop of "
                            f"{self.config.maximum_allowed_drop:.4f}"
                        )
                    ),
                )
            )

        for metric_name, threshold in (
            self.config.metric_thresholds.items()
        ):
            metric_score = metric_scores.get(
                metric_name
            )

            metric_exists = (
                metric_score is not None
            )

            metric_passed = (
                metric_exists
                and metric_score >= threshold
            )

            if not metric_exists:
                message = (
                    f"Required metric '{metric_name}' "
                    f"was not found in evaluation results"
                )
            elif not metric_passed:
                message = (
                    f"Metric '{metric_name}' score "
                    f"{metric_score:.4f} is below "
                    f"minimum threshold "
                    f"{threshold:.4f}"
                )
            else:
                message = None

            gates.append(
                QualityGateResult(
                    name=metric_name,
                    passed=metric_passed,
                    actual=metric_score,
                    threshold=threshold,
                    message=message,
                )
            )

        return QualityGateReport(gates=gates)

    def _build_failure_reason(
        self,
        quality_gates: QualityGateReport,
    ) -> str | None:
        failures = [
            gate.message
            for gate in quality_gates.gates
            if not gate.passed and gate.message
        ]

        if not failures:
            return None

        return "; ".join(failures)

    def _validate_config(self):
        if not 0.0 <= self.config.minimum_score <= 1.0:
            raise ValueError(
                "minimum_score must be between 0 and 1"
            )

        if self.config.maximum_allowed_drop < 0.0:
            raise ValueError(
                "maximum_allowed_drop must be greater "
                "than or equal to 0"
            )

        if self.config.maximum_allowed_drop > 1.0:
            raise ValueError(
                "maximum_allowed_drop must not exceed 1"
            )

        for metric_name, threshold in (
            self.config.metric_thresholds.items()
        ):
            if not metric_name.strip():
                raise ValueError(
                    "Metric names must not be empty"
                )

            if not 0.0 <= threshold <= 1.0:
                raise ValueError(
                    f"Threshold for metric "
                    f"'{metric_name}' must be "
                    f"between 0 and 1"
                )


def _from_checkpoint(value):
    gates = value.get("quality_gates")
    quality_gates = None
    if isinstance(gates, dict):
        quality_gates = QualityGateReport(
            gates=[QualityGateResult(name=name, **details) for name, details in gates.get("gates", {}).items()]
        )
    return RegressionCaseResult(**{**value, "quality_gates": quality_gates})
