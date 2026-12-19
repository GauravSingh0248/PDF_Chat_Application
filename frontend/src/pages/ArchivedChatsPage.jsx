import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import ReactMarkdown from "react-markdown";

import AppShell from "../components/AppShell";
import ConfirmDialog from "../components/ConfirmDialog";
import {
  deleteChatSession,
  getChatMessages,
  listChatSessions,
} from "../services/api";

function formatTimestamp(value) {
  if (!value) {
    return "";
  }

  try {
    return new Date(value).toLocaleString(undefined, {
      month: "short",
      day: "numeric",
      year: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    });
  } catch {
    return "";
  }
}

function ArchivedChatsPage() {
  const navigate = useNavigate();

  const [sessions, setSessions] = useState([]);
  const [activeSession, setActiveSession] = useState(null);
  const [messages, setMessages] = useState([]);
  const [loading, setLoading] = useState(true);
  const [loadingMessages, setLoadingMessages] = useState(false);
  const [error, setError] = useState("");
  const [pendingDelete, setPendingDelete] = useState(null);
  const [deleting, setDeleting] = useState(false);

  const loadArchivedSessions = async () => {
    try {
      setLoading(true);
      setError("");
      const data = await listChatSessions(null, 100, 0);
      const archived = (data.sessions || []).filter(
        (session) => session.document_available === false,
      );
      setSessions(archived);
      return archived;
    } catch (err) {
      setError(err.message || "Failed to load archived chats.");
      return [];
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadArchivedSessions();
  }, []);

  const openSession = async (session) => {
    setActiveSession(session);
    setLoadingMessages(true);
    setError("");

    try {
      const data = await getChatMessages(session.session_id);
      setMessages(data.messages || []);
    } catch (err) {
      setMessages([]);
      setError(err.message || "Failed to load messages.");
    } finally {
      setLoadingMessages(false);
    }
  };

  const confirmDelete = async () => {
    if (!pendingDelete) {
      return;
    }

    try {
      setDeleting(true);
      await deleteChatSession(pendingDelete.session_id);
      const remaining = sessions.filter(
        (session) => session.session_id !== pendingDelete.session_id,
      );
      setSessions(remaining);

      if (activeSession?.session_id === pendingDelete.session_id) {
        setActiveSession(null);
        setMessages([]);
      }

      setPendingDelete(null);
    } catch (err) {
      setError(err.message || "Failed to delete archived chat.");
    } finally {
      setDeleting(false);
    }
  };

  return (
    <AppShell
      title="Archived chats"
      subtitle="Conversations kept after their source PDF was deleted. These chats are read-only."
      actions={
        <button
          type="button"
          className="btn btn-secondary btn-sm"
          onClick={() => navigate("/documents")}
        >
          Back to documents
        </button>
      }
    >
      {error && <div className="alert alert-error">{error}</div>}

      <div className="archive-layout">
        <aside className="archive-list">
          {loading ? (
            <p className="archive-empty">Loading archived chats...</p>
          ) : sessions.length === 0 ? (
            <div className="empty-state">
              <div className="empty-icon">CHAT</div>
              <h3>No archived chats</h3>
              <p>
                When you delete a document, its conversations appear here so you
                can still review them.
              </p>
            </div>
          ) : (
            sessions.map((session) => (
              <button
                key={session.session_id}
                type="button"
                className={`archive-item${
                  activeSession?.session_id === session.session_id
                    ? " active"
                    : ""
                }`}
                onClick={() => openSession(session)}
              >
                <span className="archive-item-title">{session.title}</span>
                <span className="archive-item-meta">
                  {formatTimestamp(session.updated_at)}
                </span>
              </button>
            ))
          )}
        </aside>

        <section className="archive-viewer">
          {!activeSession ? (
            <div className="empty-state">
              <h3>Select a conversation</h3>
              <p>Choose an archived chat to review its saved messages.</p>
            </div>
          ) : (
            <>
              <div className="archive-viewer-header">
                <div>
                  <h2>{activeSession.title}</h2>
                  <p>
                    Source document deleted ·{" "}
                    {formatTimestamp(activeSession.updated_at)}
                  </p>
                </div>
                <button
                  type="button"
                  className="btn btn-ghost btn-sm"
                  onClick={() => setPendingDelete(activeSession)}
                >
                  Delete chat
                </button>
              </div>

              <div className="alert">
                This conversation is read-only because the original PDF is no
                longer available for new answers.
              </div>

              <div className="archive-messages">
                {loadingMessages ? (
                  <p className="archive-empty">Loading messages...</p>
                ) : messages.length === 0 ? (
                  <p className="archive-empty">No messages in this chat.</p>
                ) : (
                  messages.map((message) => (
                    <article
                      key={message.message_id}
                      className={`message-row ${message.role}`}
                    >
                      {message.role === "assistant" && (
                        <div className="message-avatar">AI</div>
                      )}
                      <div className="message-content">
                        <div className="message-bubble">
                          {message.role === "assistant" ? (
                            <ReactMarkdown>{message.content}</ReactMarkdown>
                          ) : (
                            message.content
                          )}
                        </div>
                        {message.created_at && (
                          <p className="message-time">
                            {formatTimestamp(message.created_at)}
                          </p>
                        )}
                      </div>
                    </article>
                  ))
                )}
              </div>
            </>
          )}
        </section>
      </div>

      <ConfirmDialog
        open={Boolean(pendingDelete)}
        title="Delete archived chat?"
        message={
          pendingDelete
            ? `Permanently delete "${pendingDelete.title}" and its messages?`
            : ""
        }
        confirmLabel="Delete chat"
        busy={deleting}
        onCancel={() => {
          if (!deleting) {
            setPendingDelete(null);
          }
        }}
        onConfirm={confirmDelete}
      />
    </AppShell>
  );
}

export default ArchivedChatsPage;
