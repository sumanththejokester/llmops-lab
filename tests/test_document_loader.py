from pathlib import Path

import pytest

from app.rag.loaders.document_loader import DocumentLoader


def test_load_txt_file(tmp_path: Path):
    file_path = tmp_path / "sample.txt"
    file_path.write_text(
        "This is a test document.",
        encoding="utf-8",
    )

    loader = DocumentLoader()
    document = loader.load(file_path)

    assert document.filename == "sample.txt"
    assert document.content == "This is a test document."
    assert document.content_type == "text/plain"
    assert document.document_id


def test_load_markdown_file(tmp_path: Path):
    file_path = tmp_path / "sample.md"
    file_path.write_text(
        "# LLMOps Lab\n\nRAG testing.",
        encoding="utf-8",
    )

    loader = DocumentLoader()
    document = loader.load(file_path)

    assert document.filename == "sample.md"
    assert "# LLMOps Lab" in document.content
    assert document.content_type == "text/markdown"


def test_missing_file():
    loader = DocumentLoader()

    with pytest.raises(FileNotFoundError):
        loader.load("does-not-exist.txt")


def test_unsupported_file(tmp_path: Path):
    file_path = tmp_path / "sample.csv"
    file_path.write_text(
        "name,value\nfoo,1",
        encoding="utf-8",
    )

    loader = DocumentLoader()

    with pytest.raises(ValueError, match="Unsupported file type"):
        loader.load(file_path)


def test_pdf_file(tmp_path: Path):
    pypdf = pytest.importorskip("pypdf")
    PdfReader = pypdf.PdfReader
    PdfWriter = pypdf.PdfWriter

    file_path = tmp_path / "sample.pdf"

    writer = PdfWriter()
    writer.add_blank_page(width=72, height=72)

    with file_path.open("wb") as file:
        writer.write(file)

    # A blank PDF has no text, so add a separate assertion that
    # the generated file is a valid PDF that pypdf can read.
    reader = PdfReader(str(file_path))

    assert len(reader.pages) == 1

    loader = DocumentLoader()

    with pytest.raises(ValueError, match="content cannot be empty"):
        loader.load(file_path)


def test_docx_file(tmp_path: Path):
    docx = pytest.importorskip("docx")

    file_path = tmp_path / "sample.docx"

    document = docx.Document()
    document.add_paragraph(
        "This is a DOCX test document."
    )
    document.save(file_path)

    loaded = DocumentLoader().load(file_path)

    assert loaded.filename == "sample.docx"
    assert "DOCX test document" in loaded.content
    assert loaded.content_type.startswith(
        "application/"
    )