from io import BytesIO
from pathlib import Path


MAX_ATTACHMENT_COUNT = 5
MAX_FILE_BYTES = 5 * 1024 * 1024
MAX_CONTEXT_CHARACTERS = 80_000
SUPPORTED_EXTENSIONS = {".txt", ".md", ".csv", ".json", ".pdf", ".docx"}


def _extract_text(filename, content):
    extension = Path(filename).suffix.lower()

    if extension in {".txt", ".md", ".csv", ".json"}:
        return content.decode("utf-8-sig")

    if extension == ".pdf":
        from pypdf import PdfReader

        reader = PdfReader(BytesIO(content))
        if reader.is_encrypted:
            raise ValueError("Password-protected PDFs are not supported.")
        return "\n".join(page.extract_text() or "" for page in reader.pages)

    from docx import Document

    document = Document(BytesIO(content))
    chunks = [paragraph.text for paragraph in document.paragraphs if paragraph.text]
    for table in document.tables:
        chunks.extend(
            " | ".join(cell.text for cell in row.cells)
            for row in table.rows
        )
    return "\n".join(chunks)


def extract_attachments(attachments):
    if len(attachments) > MAX_ATTACHMENT_COUNT:
        raise ValueError(f"Attach no more than {MAX_ATTACHMENT_COUNT} files at once.")

    files = []
    context_parts = []
    remaining = MAX_CONTEXT_CHARACTERS

    for filename, content in attachments:
        safe_name = Path(filename or "").name.strip()
        extension = Path(safe_name).suffix.lower()

        if not safe_name:
            raise ValueError("Each attachment must have a filename.")
        if extension not in SUPPORTED_EXTENSIONS:
            supported = ", ".join(sorted(SUPPORTED_EXTENSIONS))
            raise ValueError(f"Unsupported file type for {safe_name}. Supported types: {supported}.")
        if len(content) > MAX_FILE_BYTES:
            raise ValueError(f"{safe_name} exceeds the 5 MB per-file limit.")

        try:
            text = _extract_text(safe_name, content)
        except UnicodeDecodeError as error:
            raise ValueError(f"{safe_name} must be UTF-8 encoded text.") from error
        except ValueError:
            raise
        except Exception as error:
            raise ValueError(f"Could not extract text from {safe_name}.") from error

        if not text.strip():
            raise ValueError(f"No readable text was found in {safe_name}.")

        included_text = text[:remaining]
        remaining -= len(included_text)
        files.append({"name": safe_name, "text": included_text})
        context_parts.append(f"<uploaded_file name={safe_name!r}>\n{included_text}")

        if len(included_text) < len(text):
            context_parts.append("[Extracted content truncated to fit the context limit.]")
            remaining = 0

    return {
        "files": files,
        "context": "\n\n".join(context_parts),
    }