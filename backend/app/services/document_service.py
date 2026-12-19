"""Document upload/processing and deletion."""

from __future__ import annotations

import logging
from pathlib import Path
from uuid import uuid4

from app.core.exceptions import DocumentDeletionException
from app.database.document_repository import (
    create_document,
    delete_document as delete_document_record,
    get_document,
    update_document_status,
)
from app.rag.loader import load_pdf
from app.rag.splitter import split_documents
from app.rag.vector_store import create_vector_store
from app.rag.vector_store import delete_document as delete_document_vectors


logger = logging.getLogger(__name__)

UPLOAD_DIR = Path("data/uploads")


def process_document(file):
    document_id = str(uuid4())

    filename = Path(file.filename).name
    file_path = UPLOAD_DIR / f"{document_id}_{filename}"

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

    with open(file_path, "wb") as buffer:
        buffer.write(file.file.read())

    create_document(
        document_id=document_id,
        filename=filename,
        file_path=str(file_path),
        status="processing",
    )

    try:
        documents = load_pdf(str(file_path))

        for document in documents:
            document.metadata["document_id"] = document_id

        chunks = split_documents(documents)
        create_vector_store(chunks)

        update_document_status(
            document_id=document_id,
            status="processed",
        )

        return get_document(document_id)

    except Exception:
        update_document_status(
            document_id=document_id,
            status="failed",
        )
        raise


def remove_document(document_id: str) -> dict:
    """
    Remove a document from MySQL, disk, and Chroma.

    Chat history is intentionally preserved. Related sessions are marked
    so the UI can show that the source document is no longer available.

    Failure strategy:
    - Vector delete must succeed before MySQL delete (prevents orphaned RAG).
    - File delete is best-effort after vectors succeed.
    - MySQL delete is required for the operation to succeed.
    """

    document = get_document(document_id)
    if document is None:
        return None

    logger.info("Deleting document document_id=%s", document_id)

    try:
        delete_document_vectors(document_id)
        logger.info("Deleted Chroma vectors for document_id=%s", document_id)
    except Exception as error:
        logger.exception(
            "Failed to delete Chroma vectors for document_id=%s",
            document_id,
        )
        raise DocumentDeletionException(
            "Could not remove document embeddings. The document was not deleted. "
            "Please try again."
        ) from error

    file_path = Path(document.get("file_path") or "")
    if file_path and file_path.exists():
        try:
            file_path.unlink()
            logger.info("Deleted PDF file for document_id=%s", document_id)
        except OSError as error:
            logger.warning(
                "Failed to delete PDF file for document_id=%s (%s). Continuing.",
                document_id,
                type(error).__name__,
            )

    try:
        delete_document_record(document_id)
        logger.info("Deleted MySQL record for document_id=%s", document_id)
    except Exception as error:
        logger.exception(
            "Failed to delete MySQL record for document_id=%s after vector cleanup",
            document_id,
        )
        raise DocumentDeletionException(
            "Document embeddings were removed, but metadata cleanup failed. "
            "Please retry deletion."
        ) from error

    return document
