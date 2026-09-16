from pathlib import Path
from uuid import uuid4

from app.rag.models import Document


class DocumentLoader:
    """Loads supported files into Document objects."""

    SUPPORTED_EXTENSIONS = {
        ".txt",
        ".md",
        ".markdown",
        ".pdf",
        ".docx",
    }

    def load(
        self,
        file_path: str | Path,
        source_name: str | None = None,
    ) -> Document:
        """Load a file and return a Document."""

        path = Path(file_path)

        if not path.exists():
            raise FileNotFoundError(
                f"File not found: {path}"
            )

        if not path.is_file():
            raise ValueError(
                f"Path is not a file: {path}"
            )

        extension = path.suffix.lower()

        if extension not in self.SUPPORTED_EXTENSIONS:
            raise ValueError(
                f"Unsupported file type: {extension}"
            )

        metadata = {
            "source_path": str(path),
            "file_extension": extension,
        }

        if extension in {".txt", ".md", ".markdown"}:
            content = self._load_text(path)

        elif extension == ".pdf":
            content, pages = self._load_pdf(path)
            metadata["pages"] = pages

        elif extension == ".docx":
            content = self._load_docx(path)

        else:
            raise ValueError(
                f"Unsupported file type: {extension}"
            )

        return Document(
            document_id=str(uuid4()),
            filename=source_name or path.name,
            content=content,
            content_type=self._content_type(extension),
            metadata=metadata,
        )

    def _load_text(self, path: Path) -> str:
        """Load a plain-text or Markdown file."""

        return path.read_text(
            encoding="utf-8"
        )

    def _load_pdf(
        self,
        path: Path,
    ) -> tuple[str, list[dict[str, int]]]:
        """Extract PDF text while preserving page character ranges."""

        try:
            from pypdf import PdfReader
        except ImportError as exc:
            raise ImportError(
                "pypdf is required for PDF ingestion. "
                "Install it with: pip install pypdf"
            ) from exc

        reader = PdfReader(str(path))

        page_texts: list[str] = []
        pages: list[dict[str, int]] = []

        current_position = 0

        for page_number, page in enumerate(
            reader.pages,
            start=1,
        ):
            text = page.extract_text() or ""

            if not text.strip():
                continue

            text = text.strip()

            start_char = current_position

            if page_texts:
                current_position += 2

            page_texts.append(text)

            current_position += len(text)

            pages.append(
                {
                    "page": page_number,
                    "start_char": start_char,
                    "end_char": current_position,
                }
            )

        content = "\n\n".join(page_texts)

        return content, pages

    def _load_docx(self, path: Path) -> str:
        """Extract text from a DOCX file."""

        try:
            from docx import Document as DocxDocument
        except ImportError as exc:
            raise ImportError(
                "python-docx is required for DOCX ingestion. "
                "Install it with: pip install python-docx"
            ) from exc

        document = DocxDocument(str(path))

        paragraphs = [
            paragraph.text
            for paragraph in document.paragraphs
            if paragraph.text.strip()
        ]

        return "\n\n".join(paragraphs)

    @staticmethod
    def _content_type(extension: str) -> str:
        """Return a normalized content type."""

        content_types = {
            ".txt": "text/plain",
            ".md": "text/markdown",
            ".markdown": "text/markdown",
            ".pdf": "application/pdf",
            ".docx": (
                "application/"
                "vnd.openxmlformats-officedocument"
                ".wordprocessingml.document"
            ),
        }

        return content_types[extension]