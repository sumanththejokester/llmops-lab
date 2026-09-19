from __future__ import annotations

from app.rag.models import Document
from app.rag.chunking.models import ChunkingConfig
from app.rag.chunking.recursive import RecursiveChunkingStrategy

from app.rag_evaluation.models import (
    RAGEvaluationCase,
    RAGEvaluationDataset,
)


def build_company_policy_benchmark_dataset():
    """
    Build the deterministic company-policy evaluation dataset
    used by the RAG benchmark.
    """

    document = Document(
        document_id="company-policy-unified",
        filename="company_policy.txt",
        content=(
            "The company provides employees with a professional "
            "development budget of 50000 rupees per year. Employees "
            "can use this budget for approved courses, certifications, "
            "conferences, and technical training. Employees must "
            "submit requests to their manager and receive "
            "reimbursement after submitting receipts.\n\n"

            "Employees receive 20 days of annual leave. Leave "
            "requests should be submitted at least 5 working days "
            "in advance.\n\n"

            "Employees receive 10 days of sick leave per year. "
            "Sick leave should be reported to the manager as soon "
            "as reasonably possible. A medical certificate may be "
            "requested for extended periods of sick leave.\n\n"

            "The standard working schedule is Monday through Friday, "
            "from 9:00 AM to 6:00 PM, with a one-hour lunch break. "
            "Employees should notify their manager in advance if "
            "they expect to arrive late or leave early.\n\n"

            "Employees may work remotely up to 3 days per week with "
            "manager approval. Remote work requests should be "
            "submitted at least one working day in advance. Employees "
            "are responsible for maintaining a suitable and secure "
            "workspace while working remotely.\n\n"

            "The company provides employees with a laptop for "
            "business purposes. Employees must protect company "
            "devices from unauthorized access and report lost or "
            "stolen equipment to the IT team immediately.\n\n"

            "Employees must complete mandatory security training "
            "within 30 days of joining the company. Annual security "
            "refresher training is also required for all employees.\n\n"

            "Business expenses must be submitted for reimbursement "
            "within 30 days of the expense date. Receipts are "
            "required for reimbursement unless an exception has "
            "been approved by the finance team.\n\n"

            "Employees should communicate respectfully with "
            "colleagues, customers, and business partners. "
            "Harassment, discrimination, and threatening behavior "
            "are prohibited in the workplace.\n\n"

            "Employees who leave the company must return company "
            "property, including laptops, access cards, and other "
            "equipment, before or on their final working day."
        ),
        content_type="text/plain",
    )

    chunker = RecursiveChunkingStrategy()

    chunking_result = chunker.chunk(
        document,
        ChunkingConfig(
            chunk_size=500,
        ),
    )

    chunks = chunking_result.chunks

    if not chunks:
        raise ValueError(
            "Document produced no chunks."
        )

    dataset = RAGEvaluationDataset(
        dataset_id="company-policy-unified-v1",
        name="Company Policy Unified Evaluation",
        cases=[
            RAGEvaluationCase(
                case_id="professional-development-budget",
                question=(
                    "How much money can an employee use "
                    "for professional development?"
                ),
                expected_answer=(
                    "Employees can use 50000 rupees per year "
                    "for professional development."
                ),
                relevant_chunks=[
                    chunks[0].chunk_id,
                ],
            ),
            RAGEvaluationCase(
                case_id="annual-leave",
                question=(
                    "How many days of annual leave do employees receive?"
                ),
                expected_answer=(
                    "Employees receive 20 days of annual leave."
                ),
                relevant_chunks=[
                    chunks[0].chunk_id,
                ],
            ),
            RAGEvaluationCase(
                case_id="sick-leave",
                question=(
                    "How many days of sick leave do employees receive "
                    "per year?"
                ),
                expected_answer=(
                    "Employees receive 10 days of sick leave per year."
                ),
                relevant_chunks=[
                    chunks[1].chunk_id,
                ],
            ),
            RAGEvaluationCase(
                case_id="working-hours",
                question=(
                    "What are the company's standard working hours?"
                ),
                expected_answer=(
                    "The standard working schedule is Monday through "
                    "Friday, from 9:00 AM to 6:00 PM, with a one-hour "
                    "lunch break."
                ),
                relevant_chunks=[
                    chunks[1].chunk_id,
                ],
            ),
            RAGEvaluationCase(
                case_id="remote-work",
                question=(
                    "How many days per week can employees work remotely?"
                ),
                expected_answer=(
                    "Employees may work remotely up to 3 days per week "
                    "with manager approval."
                ),
                relevant_chunks=[
                    chunks[2].chunk_id,
                ],
            ),
            RAGEvaluationCase(
                case_id="company-laptop",
                question=(
                    "What should an employee do if their company laptop "
                    "is lost or stolen?"
                ),
                expected_answer=(
                    "Employees must report lost or stolen company "
                    "equipment to the IT team immediately."
                ),
                relevant_chunks=[
                    chunks[2].chunk_id,
                ],
            ),
            RAGEvaluationCase(
                case_id="security-training",
                question=(
                    "When must a new employee complete mandatory "
                    "security training?"
                ),
                expected_answer=(
                    "New employees must complete mandatory security "
                    "training within 30 days of joining the company."
                ),
                relevant_chunks=[
                    chunks[3].chunk_id,
                ],
            ),
            RAGEvaluationCase(
                case_id="expense-reimbursement",
                question=(
                    "Within how many days must business expenses be "
                    "submitted for reimbursement?"
                ),
                expected_answer=(
                    "Business expenses must be submitted for "
                    "reimbursement within 30 days of the expense date."
                ),
                relevant_chunks=[
                    chunks[3].chunk_id,
                ],
            ),
            RAGEvaluationCase(
                case_id="workplace-conduct",
                question=(
                    "What types of behavior are prohibited in the "
                    "workplace?"
                ),
                expected_answer=(
                    "Harassment, discrimination, and threatening "
                    "behavior are prohibited in the workplace."
                ),
                relevant_chunks=[
                    chunks[4].chunk_id,
                ],
            ),
            RAGEvaluationCase(
                case_id="company-property-return",
                question=(
                    "When must employees return company property "
                    "when leaving the company?"
                ),
                expected_answer=(
                    "Employees must return company property before "
                    "or on their final working day."
                ),
                relevant_chunks=[
                    chunks[4].chunk_id,
                ],
            ),
        ],
    )

    return document, chunks, dataset