from app.rag.chunking.models import ChunkingConfig, ChunkingResult
from app.rag.chunking.strategies import ChunkingStrategy
from app.rag.models import Document, DocumentChunk


class FixedChunkingStrategy(ChunkingStrategy):
    """Split text into fixed-size character chunks."""

    def chunk(
        self,
        document: Document,
        config: ChunkingConfig,
    ) -> ChunkingResult:

        text = document.content
        chunks: list[DocumentChunk] = []

        start = 0
        chunk_index = 0

        while start < len(text):
            end = min(
                start + config.chunk_size,
                len(text),
            )

            content = text[start:end].strip()

            if content:
                chunks.append(
                    DocumentChunk(
                        chunk_id=(
                            f"{document.document_id}"
                            f"-chunk-{chunk_index}"
                        ),
                        document_id=document.document_id,
                        content=content,
                        chunk_index=chunk_index,
                        start_char=start,
                        end_char=end,
                        metadata=dict(document.metadata),
                    )
                )

                chunk_index += 1

            if end >= len(text):
                break

            start = end - config.chunk_overlap

        return ChunkingResult(
            chunks=chunks,
            strategy="fixed",
            metadata={
                "chunk_size": config.chunk_size,
                "chunk_overlap": config.chunk_overlap,
            },
        )