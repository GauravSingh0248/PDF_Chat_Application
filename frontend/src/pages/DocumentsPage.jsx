import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";

import AppShell from "../components/AppShell";
import ConfirmDialog from "../components/ConfirmDialog";
import { deleteDocument, getDocuments, uploadDocument } from "../services/api";

function DocumentsPage() {
  const navigate = useNavigate();
  const fileInputRef = useRef(null);

  const [documents, setDocuments] = useState([]);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [deletingId, setDeletingId] = useState(null);
  const [pendingDelete, setPendingDelete] = useState(null);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const loadDocuments = async () => {
    try {
      setLoading(true);
      setError("");
      const data = await getDocuments();
      setDocuments(data.documents || []);
    } catch (err) {
      setError(err.message || "Failed to load documents.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadDocuments();
  }, []);

  const handleUpload = async (event) => {
    const file = event.target.files?.[0];
    if (!file) {
      return;
    }

    if (file.type !== "application/pdf" && !file.name.toLowerCase().endsWith(".pdf")) {
      setError("Only PDF files are supported.");
      event.target.value = "";
      return;
    }

    try {
      setUploading(true);
      setError("");
      setNotice("");
      await uploadDocument(file);
      await loadDocuments();
      setNotice("Document uploaded and processed.");
    } catch (err) {
      setError(err.message || "Failed to upload document.");
    } finally {
      setUploading(false);
      event.target.value = "";
    }
  };

  const confirmDelete = async () => {
    if (!pendingDelete) {
      return;
    }

    const documentId = pendingDelete.document_id;

    try {
      setDeletingId(documentId);
      setError("");
      setNotice("");
      await deleteDocument(documentId);
      setDocuments((current) =>
        current.filter((document) => document.document_id !== documentId),
      );
      setNotice(
        `"${pendingDelete.filename}" was deleted. Related chat history was kept.`,
      );
      setPendingDelete(null);
    } catch (err) {
      setError(err.message || "Failed to delete document.");
    } finally {
      setDeletingId(null);
    }
  };

  return (
    <AppShell
      title="Documents"
      subtitle="Upload PDFs, then chat, quiz, or generate notes from each file."
      actions={
        <button
          type="button"
          className="btn btn-primary"
          onClick={() => fileInputRef.current?.click()}
          disabled={uploading}
        >
          {uploading ? "Uploading..." : "Upload PDF"}
        </button>
      }
    >
      <input
        ref={fileInputRef}
        type="file"
        accept=".pdf,application/pdf"
        hidden
        onChange={handleUpload}
      />

      <div className="documents-toolbar">
        <p className="documents-meta">
          {loading
            ? "Loading..."
            : `${documents.length} document${documents.length === 1 ? "" : "s"}`}
        </p>
        <button
          type="button"
          className="btn btn-ghost btn-sm"
          onClick={() => navigate("/chats/archived")}
        >
          View archived chats
        </button>
      </div>

      {error && <div className="alert alert-error">{error}</div>}
      {notice && !error && <div className="alert">{notice}</div>}

      {loading ? (
        <div className="empty-state">Loading documents...</div>
      ) : documents.length === 0 ? (
        <div className="empty-state">
          <div className="empty-icon">PDF</div>
          <h3>No documents yet</h3>
          <p>Upload your first PDF to start chatting with it.</p>
          <button
            type="button"
            className="btn btn-primary"
            onClick={() => fileInputRef.current?.click()}
          >
            Upload your first PDF
          </button>
        </div>
      ) : (
        <div className="documents-table" role="list">
          {documents.map((document) => (
            <article
              className="document-row"
              key={document.document_id}
              role="listitem"
            >
              <div className="document-icon" aria-hidden="true">
                PDF
              </div>

              <div className="document-info">
                <h3 title={document.filename}>{document.filename}</h3>
                <p>ID {document.document_id.slice(0, 8)}…</p>
              </div>

              <span className={`status-pill ${document.status}`}>
                {document.status}
              </span>

              <div className="document-actions">
                <button
                  type="button"
                  className="btn btn-secondary btn-sm"
                  onClick={() => navigate(`/chat/${document.document_id}`)}
                  disabled={document.status !== "processed"}
                >
                  Chat
                </button>
                <button
                  type="button"
                  className="btn btn-secondary btn-sm"
                  onClick={() => navigate(`/quiz/${document.document_id}`)}
                  disabled={document.status !== "processed"}
                >
                  Quiz
                </button>
                <button
                  type="button"
                  className="btn btn-secondary btn-sm"
                  onClick={() => navigate(`/notes/${document.document_id}`)}
                  disabled={document.status !== "processed"}
                >
                  Notes
                </button>
                <button
                  type="button"
                  className="btn btn-danger btn-sm"
                  onClick={() => setPendingDelete(document)}
                  disabled={deletingId === document.document_id}
                  aria-label={`Delete ${document.filename}`}
                >
                  {deletingId === document.document_id
                    ? "Deleting..."
                    : "Delete"}
                </button>
              </div>
            </article>
          ))}
        </div>
      )}

      <ConfirmDialog
        open={Boolean(pendingDelete)}
        title="Delete document?"
        message={
          pendingDelete
            ? `This will permanently remove "${pendingDelete.filename}", its file, and all embeddings used for answers. Chat history for this document will be kept but can no longer use the PDF for new answers.`
            : ""
        }
        confirmLabel="Delete document"
        busy={Boolean(deletingId)}
        onCancel={() => {
          if (!deletingId) {
            setPendingDelete(null);
          }
        }}
        onConfirm={confirmDelete}
      />
    </AppShell>
  );
}

export default DocumentsPage;
