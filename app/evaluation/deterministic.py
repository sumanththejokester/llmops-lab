import re

from app.evaluation.base import Evaluator
from app.evaluation.result import MetricResult


class ExactMatchEvaluator(Evaluator):

    @property
    def name(self) -> str:
        return "exact_match"

    def evaluate(
        self,
        input_text: str,
        output: str,
        expected_output: str | None = None,
    ) -> MetricResult:

        if expected_output is None:
            raise ValueError(
                "expected_output is required for exact match"
            )

        score = float(
            output.strip() == expected_output.strip()
        )

        return MetricResult(
            name=self.name,
            score=score,
        )


class NormalizedExactMatchEvaluator(Evaluator):

    @property
    def name(self) -> str:
        return "normalized_exact_match"

    def evaluate(
        self,
        input_text: str,
        output: str,
        expected_output: str | None = None,
    ) -> MetricResult:

        if expected_output is None:
            raise ValueError(
                "expected_output is required for normalized exact match"
            )

        normalized_output = self._normalize(output)
        normalized_expected = self._normalize(
            expected_output
        )

        score = float(
            normalized_output == normalized_expected
        )

        return MetricResult(
            name=self.name,
            score=score,
        )

    @staticmethod
    def _normalize(text: str) -> str:
        text = text.lower()

        text = re.sub(
            r"\s+",
            " ",
            text,
        )

        return text.strip()


class ContainsEvaluator(Evaluator):

    @property
    def name(self) -> str:
        return "contains"

    def evaluate(
        self,
        input_text: str,
        output: str,
        expected_output: str | None = None,
    ) -> MetricResult:

        if expected_output is None:
            raise ValueError(
                "expected_output is required for contains"
            )

        score = float(
            expected_output.strip().lower()
            in output.strip().lower()
        )

        return MetricResult(
            name=self.name,
            score=score,
        )
        
class TokenF1Evaluator(Evaluator):

    @property
    def name(self) -> str:
        return "token_f1"

    def evaluate(
        self,
        input_text: str,
        output: str,
        expected_output: str | None = None,
    ) -> MetricResult:

        if expected_output is None:
            raise ValueError(
                "expected_output is required for token F1"
            )

        output_tokens = self._tokenize(output)
        expected_tokens = self._tokenize(
            expected_output
        )

        if not output_tokens or not expected_tokens:
            return MetricResult(
                name=self.name,
                score=0.0,
                metadata={
                    "precision": 0.0,
                    "recall": 0.0,
                    "matched_tokens": 0,
                },
            )

        expected_counts = {}

        for token in expected_tokens:
            expected_counts[token] = (
                expected_counts.get(token, 0) + 1
            )

        matched_tokens = 0

        for token in output_tokens:
            if expected_counts.get(token, 0) > 0:
                matched_tokens += 1
                expected_counts[token] -= 1

        precision = (
            matched_tokens / len(output_tokens)
        )

        recall = (
            matched_tokens / len(expected_tokens)
        )

        if precision + recall == 0:
            f1 = 0.0
        else:
            f1 = (
                2 * precision * recall
                / (precision + recall)
            )

        return MetricResult(
            name=self.name,
            score=f1,
            metadata={
                "precision": precision,
                "recall": recall,
                "matched_tokens": matched_tokens,
            },
        )

    @staticmethod
    def _tokenize(text: str) -> list[str]:
        return re.findall(
            r"\b\w+\b",
            text.lower(),
        )