from app.core.ids import generate_evaluation_id
from app.evaluation.aggregation import aggregate_results
from app.evaluation.base import Evaluator
from app.evaluation.logger import EvaluationLogger
from app.evaluation.record import EvaluationRecord
from app.evaluation.report import EvaluationReport


class EvaluationRunner:

    def __init__(
        self,
        evaluators: list[Evaluator],
        evaluation_logger: EvaluationLogger | None = None,
    ):
        names = [
            evaluator.name
            for evaluator in evaluators
        ]

        if len(names) != len(set(names)):
            raise ValueError(
                "Evaluator names must be unique"
            )

        self.evaluators = evaluators
        self.evaluation_logger = evaluation_logger

    def evaluate(
        self,
        input_text: str,
        output: str,
        expected_output: str | None = None,
        threshold: float = 0.0,
    ) -> EvaluationReport:

        results = []

        for evaluator in self.evaluators:

            result = evaluator.evaluate(
                input_text=input_text,
                output=output,
                expected_output=expected_output,
            )

            results.append(result)

        return aggregate_results(
            results,
            threshold=threshold,
        )

    def evaluate_and_persist(
        self,
        input_text: str,
        output: str,
        run_id: str,
        trace_id: str,
        expected_output: str | None = None,
        threshold: float = 0.0,
        dataset_id: str | None = None,
        dataset_version: str | None = None,
        model: str | None = None,
        provider: str | None = None,
    ) -> EvaluationRecord:

        report = self.evaluate(
            input_text=input_text,
            output=output,
            expected_output=expected_output,
            threshold=threshold,
        )

        record = EvaluationRecord(
            evaluation_id=generate_evaluation_id(),
            run_id=run_id,
            trace_id=trace_id,
            dataset_id=dataset_id,
            dataset_version=dataset_version,
            model=model,
            provider=provider,
            report=report,
        )

        if self.evaluation_logger is not None:
            self.evaluation_logger.log(
                record
            )

        return record