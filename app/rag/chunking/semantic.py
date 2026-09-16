from __future__ import annotations

import re
from uuid import uuid4

import numpy as np

from app.rag.chunking.models import ChunkingConfig, ChunkingResult
from app.rag.chunking.strategies import ChunkingStrategy
from app.rag.embeddings.provider import EmbeddingProvider
from app.rag.models import Document, DocumentChunk


class SemanticChunkingStrategy(ChunkingStrategy):
    """
    Splits a document based on semantic similarity between neighboring
    text units.

    The document is first divided into sentence/paragraph-like units.
    Each unit is embedded, and neighboring units are compared.

    A large drop in similarity indicates a likely topic boundary.
    """

    def __init__(self, embedding_provider: EmbeddingProvider) -> None:
        self._embedding_provider = embedding_provider

    def chunk(
        self,
        document: Document,
        config: ChunkingConfig,
    ) -> ChunkingResult:
        units = self._split_into_units(document.content)

        if not units:
            return ChunkingResult(
                chunks=[],
                strategy="semantic",
                metadata={
                    "embedding_model": self._embedding_provider.model_name,
                    "embedding_dimensions": self._embedding_provider.dimensions,
                    "unit_count": 0,
                    "similarity_scores": [],
                    "semantic_boundaries": [],
                },
            )

        texts = [unit[0] for unit in units]
        embeddings = self._embedding_provider.embed_batch(texts)

        similarities = self._calculate_similarities(embeddings)

        chunks = self._build_chunks(
            document=document,
            units=units,
            similarities=similarities,
            config=config,
        )

        boundaries = [
            index + 1
            for index, similarity in enumerate(similarities)
            if similarity < config.similarity_threshold
        ]

        return ChunkingResult(
            chunks=chunks,
            strategy="semantic",
            metadata={
                "embedding_model": self._embedding_provider.model_name,
                "embedding_dimensions": self._embedding_provider.dimensions,
                "unit_count": len(units),
                "similarity_scores": similarities,
                "semantic_boundaries": boundaries,
                "similarity_threshold": config.similarity_threshold,
            },
        )

    @staticmethod
    def _split_into_units(
        text: str,
    ) -> list[tuple[str, int, int]]:
        """
        Split text into sentence/paragraph-like units while preserving
        the original character offsets.

        Returns:
            (unit_text, start_char, end_char)
        """

        units: list[tuple[str, int, int]] = []

        # Split on:
        #   - blank lines
        #   - sentence-ending punctuation followed by whitespace
        pattern = re.compile(
            r"\n\s*\n+|(?<=[.!?])\s+"
        )

        start = 0

        for match in pattern.finditer(text):
            end = match.start()
            raw_unit = text[start:end]

            unit = raw_unit.strip()

            if unit:
                leading_whitespace = len(raw_unit) - len(raw_unit.lstrip())
                trailing_whitespace = len(raw_unit) - len(raw_unit.rstrip())

                actual_start = start + leading_whitespace
                actual_end = end - trailing_whitespace

                units.append(
                    (
                        unit,
                        actual_start,
                        actual_end,
                    )
                )

            start = match.end()

        # Final unit
        raw_unit = text[start:]
        unit = raw_unit.strip()

        if unit:
            leading_whitespace = len(raw_unit) - len(raw_unit.lstrip())
            actual_start = start + leading_whitespace
            actual_end = len(text.rstrip())

            units.append(
                (
                    unit,
                    actual_start,
                    actual_end,
                )
            )

        return units

    @staticmethod
    def _calculate_similarities(
        embeddings: list[list[float]],
    ) -> list[float]:
        """
        Calculate cosine similarity between each pair of neighboring
        embeddings.

        Embeddings from our provider are normalized, but we still
        calculate cosine similarity explicitly here so this method
        remains correct for other providers.
        """

        if len(embeddings) < 2:
            return []

        vectors = np.asarray(embeddings, dtype=np.float32)

        norms = np.linalg.norm(vectors, axis=1, keepdims=True)
        normalized = vectors / np.maximum(norms, 1e-12)

        similarities = np.sum(
            normalized[:-1] * normalized[1:],
            axis=1,
        )

        return similarities.tolist()

    def _build_chunks(
        self,
        document: Document,
        units: list[tuple[str, int, int]],
        similarities: list[float],
        config: ChunkingConfig,
    ) -> list[DocumentChunk]:
        """
        Group neighboring semantic units into DocumentChunks.

        A boundary is created when:
          1. neighboring units are semantically dissimilar, and
          2. the current chunk has reached the minimum size.

        The maximum chunk size is also respected.
        """

        chunks: list[DocumentChunk] = []

        current_units: list[tuple[str, int, int]] = []

        for index, unit in enumerate(units):
            current_units.append(unit)

            current_text = self._join_units(current_units)

            is_last_unit = index == len(units) - 1

            if is_last_unit:
                self._append_chunk(
                    chunks=chunks,
                    document=document,
                    units=current_units,
                    chunk_index=len(chunks),
                )
                break

            similarity = similarities[index]

            semantic_boundary = (
                similarity < config.similarity_threshold
                and len(current_text) >= config.min_chunk_size
            )

            exceeds_max_size = len(current_text) >= config.chunk_size

            if semantic_boundary or exceeds_max_size:
                self._append_chunk(
                    chunks=chunks,
                    document=document,
                    units=current_units,
                    chunk_index=len(chunks),
                )

                current_units = []

        return chunks

    @staticmethod
    def _join_units(
        units: list[tuple[str, int, int]],
    ) -> str:
        return " ".join(unit[0] for unit in units)

    @staticmethod
    def _append_chunk(
        chunks: list[DocumentChunk],
        document: Document,
        units: list[tuple[str, int, int]],
        chunk_index: int,
    ) -> None:
        if not units:
            return

        content = SemanticChunkingStrategy._join_units(units)

        start_char = units[0][1]
        end_char = units[-1][2]

        chunks.append(
            DocumentChunk(
                chunk_id=str(uuid4()),
                document_id=document.document_id,
                content=content,
                chunk_index=chunk_index,
                start_char=start_char,
                end_char=end_char,
                metadata={
                    **document.metadata,
                    "chunking_strategy": "semantic",
                },
            )
        )