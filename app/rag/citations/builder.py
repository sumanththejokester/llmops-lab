from __future__ import annotations

from app.rag.citations.models import Citation, CitationResult
from app.rag.context.models import ContextResult


class CitationBuilder:
    def build(self, context: ContextResult) -> CitationResult:
        if not isinstance(context, ContextResult):
            raise TypeError("context must be a ContextResult.")

        citations: list[Citation] = []

        for index, item in enumerate(context.items, start=1):
            source = item.metadata.get("source")
            page = item.metadata.get("page")

            citations.append(
                Citation(
                    citation_id=f"citation-{index}",
                    chunk_id=item.chunk_id,
                    rank=item.rank,
                    score=item.score,
                    source=source,
                    page=page,
                    metadata={
                        **item.metadata,
                    },
                )
            )

        return CitationResult(
            citations=citations,
            metadata={
                "citation_count": len(citations),
                "context_count": context.count,
            },
        )