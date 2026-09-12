import pytest

from app.evaluation.similarity import cosine_similarity


def test_identical_vectors_have_similarity_one():
    score = cosine_similarity(
        [1.0, 2.0, 3.0],
        [1.0, 2.0, 3.0],
    )

    assert score == pytest.approx(1.0)


def test_orthogonal_vectors_have_similarity_zero():
    score = cosine_similarity(
        [1.0, 0.0],
        [0.0, 1.0],
    )

    assert score == pytest.approx(0.0)


def test_opposite_vectors_have_similarity_negative_one():
    score = cosine_similarity(
        [1.0, 0.0],
        [-1.0, 0.0],
    )

    assert score == pytest.approx(-1.0)


def test_different_dimensions_fail():
    with pytest.raises(ValueError):
        cosine_similarity(
            [1.0, 2.0],
            [1.0],
        )


def test_empty_vectors_fail():
    with pytest.raises(ValueError):
        cosine_similarity(
            [],
            [],
        )


def test_zero_magnitude_vector_fails():
    with pytest.raises(ValueError):
        cosine_similarity(
            [0.0, 0.0],
            [1.0, 1.0],
        )