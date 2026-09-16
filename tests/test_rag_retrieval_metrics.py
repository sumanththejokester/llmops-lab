import pytest

from app.rag_evaluation.retrieval_metrics import (
    RetrievalMetrics,
)


def test_recall_at_k():
    retrieved = [
        "chunk-4",
        "chunk-1",
        "chunk-2",
    ]

    relevant = [
        "chunk-1",
        "chunk-2",
        "chunk-3",
    ]

    result = RetrievalMetrics.recall_at_k(
        retrieved,
        relevant,
        k=3,
    )

    assert result == pytest.approx(2 / 3)


def test_recall_at_k_ignores_results_after_k():
    retrieved = [
        "chunk-4",
        "chunk-5",
        "chunk-1",
    ]

    relevant = ["chunk-1"]

    result = RetrievalMetrics.recall_at_k(
        retrieved,
        relevant,
        k=2,
    )

    assert result == 0.0


def test_precision_at_k():
    retrieved = [
        "chunk-1",
        "chunk-2",
        "chunk-4",
    ]

    relevant = [
        "chunk-1",
        "chunk-2",
    ]

    result = RetrievalMetrics.precision_at_k(
        retrieved,
        relevant,
        k=3,
    )

    assert result == pytest.approx(2 / 3)


def test_precision_at_k_uses_only_top_k():
    retrieved = [
        "chunk-4",
        "chunk-5",
        "chunk-1",
    ]

    relevant = ["chunk-1"]

    result = RetrievalMetrics.precision_at_k(
        retrieved,
        relevant,
        k=2,
    )

    assert result == 0.0


def test_reciprocal_rank_first_relevant_result():
    retrieved = [
        "chunk-9",
        "chunk-7",
        "chunk-2",
        "chunk-1",
    ]

    relevant = [
        "chunk-1",
        "chunk-2",
    ]

    result = RetrievalMetrics.reciprocal_rank(
        retrieved,
        relevant,
    )

    assert result == pytest.approx(1 / 3)


def test_reciprocal_rank_when_first_result_is_relevant():
    retrieved = [
        "chunk-1",
        "chunk-2",
        "chunk-3",
    ]

    relevant = ["chunk-1"]

    result = RetrievalMetrics.reciprocal_rank(
        retrieved,
        relevant,
    )

    assert result == 1.0


def test_reciprocal_rank_when_no_relevant_result_exists():
    retrieved = [
        "chunk-4",
        "chunk-5",
    ]

    relevant = ["chunk-1"]

    result = RetrievalMetrics.reciprocal_rank(
        retrieved,
        relevant,
    )

    assert result == 0.0


def test_empty_relevant_chunks():
    retrieved = ["chunk-1", "chunk-2"]

    assert (
        RetrievalMetrics.recall_at_k(
            retrieved,
            [],
            k=5,
        )
        == 0.0
    )

    assert (
        RetrievalMetrics.reciprocal_rank(
            retrieved,
            [],
        )
        == 0.0
    )


def test_calculate_returns_all_metrics():
    retrieved = [
        "chunk-4",
        "chunk-1",
        "chunk-2",
    ]

    relevant = [
        "chunk-1",
        "chunk-2",
    ]

    result = RetrievalMetrics.calculate(
        retrieved,
        relevant,
        k=3,
    )

    assert result.k == 3
    assert result.recall_at_k == 1.0
    assert result.precision_at_k == pytest.approx(2 / 3)
    assert result.reciprocal_rank == pytest.approx(1 / 2)


def test_invalid_k():
    with pytest.raises(ValueError):
        RetrievalMetrics.recall_at_k(
            ["chunk-1"],
            ["chunk-1"],
            k=0,
        )

    with pytest.raises(ValueError):
        RetrievalMetrics.precision_at_k(
            ["chunk-1"],
            ["chunk-1"],
            k=0
        )