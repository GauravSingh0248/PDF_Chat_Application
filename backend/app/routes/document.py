import logging

from fastapi import APIRouter, File, HTTPException, UploadFile

from app.core.exceptions import DocumentNotFoundException
from app.database.document_repository import get_all_documents, get_document
from app.schemas.document import DocumentListResponse, DocumentResponse
from app.services.chat_session_service import mark_document_chats_unavailable
from app.services.document_service import process_document, remove_document


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/documents",
    tags=["Documents"],
)


@router.post("/upload", response_model=DocumentResponse)
async def upload_document(file: UploadFile = File(...)):
    if not file.filename:
        raise HTTPException(
            status_code=400,
            detail="No file provided.",
        )

    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are supported.",
        )

    return process_document(file)


@router.get("", response_model=DocumentListResponse)
def get_documents():
    documents = get_all_documents()
    return DocumentListResponse(documents=documents)


@router.delete("/{document_id}", status_code=204)
async def delete_document(document_id: str):
    """
    Delete a document's file, MySQL metadata, and Chroma embeddings.

    Chat history is retained; related sessions are marked unavailable.
    """

    document = remove_document(document_id)

    if document is None:
        raise DocumentNotFoundException()

    try:
        await mark_document_chats_unavailable(document_id)
    except Exception:
        # Document storage cleanup already succeeded; do not fail the request.
        logger.exception(
            "Document deleted but failed to mark chat sessions for document_id=%s",
            document_id,
        )


@router.get("/{document_id}", response_model=DocumentResponse)
def get_document_by_id(document_id: str):
    document = get_document(document_id)

    if document is None:
        raise DocumentNotFoundException()

    return document
