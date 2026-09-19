from app.rag_benchmark.dataset import (
    build_company_policy_benchmark_dataset,
)


def test_build_company_policy_benchmark_dataset():
    document, chunks, dataset = (
        build_company_policy_benchmark_dataset()
    )

    assert document.document_id == (
        "company-policy-unified"
    )

    assert document.filename == (
        "company_policy.txt"
    )

    assert chunks

    assert dataset.dataset_id == (
        "company-policy-unified-v1"
    )

    assert dataset.size == 10

    case = dataset.cases[0]

    assert case.case_id == (
        "professional-development-budget"
    )

    assert case.relevant_chunks

    assert case.relevant_chunks[0] == (
        chunks[0].chunk_id
    )