from app.rag.chunking.models import ChunkingConfig, ChunkingResult
from app.rag.chunking.strategies import ChunkingStrategy
from app.rag.models import Document, DocumentChunk


class RecursiveChunkingStrategy(ChunkingStrategy):
    """
    Split a document recursively using increasingly smaller
    separators while trying to preserve natural boundaries.
    """

    DEFAULT_SEPARATORS = [
        "\n\n",
        "\n",
        ". ",
        "! ",
        "? ",
        "; ",
        ", ",
        " ",
        "",
    ]

    def __init__(
        self,
        separators: list[str] | None = None,
    ) -> None:
        self.separators = (
            separators
            if separators is not None
            else list(self.DEFAULT_SEPARATORS)
        )

    def chunk(
        self,
        document: Document,
        config: ChunkingConfig,
    ) -> ChunkingResult:
        raw_chunks = self._split_text(
            document.content,
            config.chunk_size,
        )

        chunks: list[DocumentChunk] = []
        search_start = 0

        for index, content in enumerate(raw_chunks):
            content = content.strip()

            if not content:
                continue

            start = document.content.find(
                content,
                search_start,
            )

            if start == -1:
                start = search_start

            end = start + len(content)

            chunk_metadata = dict(document.metadata)

            page = self._find_page(
                document.metadata.get("pages"),
                start,
                end,
            )

            if page is not None:
                chunk_metadata["page"] = page

            chunk_metadata["source"] = document.filename

            chunks.append(
                DocumentChunk(
                    chunk_id=(
                        f"{document.document_id}"
                        f"-chunk-{index}"
                    ),
                    document_id=document.document_id,
                    content=content,
                    chunk_index=index,
                    start_char=start,
                    end_char=end,
                    metadata=chunk_metadata,
                )
            )

            search_start = end

        return ChunkingResult(
            chunks=chunks,
            strategy="recursive",
            metadata={
                "chunk_size": config.chunk_size,
                "chunk_overlap": config.chunk_overlap,
                "separators": list(self.separators),
            },
        )
        
    @staticmethod
    def _find_page(
        pages: list[dict[str, int]] | None,
        start_char: int,
        end_char: int,
    ) -> int | None:
        """Find the PDF page containing the majority of a chunk."""

        if not pages:
            return None

        best_page = None
        best_overlap = 0

        for page_info in pages:
            page_start = page_info["start_char"]
            page_end = page_info["end_char"]

            overlap_start = max(
                start_char,
                page_start,
            )

            overlap_end = min(
                end_char,
                page_end,
            )

            overlap = max(
                0,
                overlap_end - overlap_start,
            )

            if overlap > best_overlap:
                best_overlap = overlap
                best_page = page_info["page"]

        return best_page

    def _split_text(
        self,
        text: str,
        chunk_size: int,
    ) -> list[str]:
        if len(text) <= chunk_size:
            return [text]

        separator = self._find_separator(text)

        if separator == "":
            return self._split_by_size(
                text,
                chunk_size,
            )

        pieces = text.split(separator)

        chunks: list[str] = []
        current = ""

        for piece in pieces:
            if not piece:
                continue

            candidate = (
                piece
                if not current
                else current + separator + piece
            )

            if len(candidate) <= chunk_size:
                current = candidate
                continue

            if current:
                chunks.append(current)

            if len(piece) <= chunk_size:
                current = piece
            else:
                chunks.extend(
                    self._split_text(
                        piece,
                        chunk_size,
                    )
                )
                current = ""

        if current:
            chunks.append(current)

        return chunks

    def _find_separator(self, text: str) -> str:
        for separator in self.separators:
            if separator and separator in text:
                return separator

        return ""

    @staticmethod
    def _split_by_size(
        text: str,
        chunk_size: int,
    ) -> list[str]:
        return [
            text[index:index + chunk_size]
            for index in range(
                0,
                len(text),
                chunk_size,
            )
        ]