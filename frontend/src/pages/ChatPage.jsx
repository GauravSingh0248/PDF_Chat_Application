import { useCallback, useEffect, useRef, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import ReactMarkdown from "react-markdown";

import AppShell from "../components/AppShell";
import ChatSidebar from "../components/ChatSidebar";
import ConfirmDialog from "../components/ConfirmDialog";
import {
  createChatSession,
  deleteChatSession,
  getChatMessages,
  getDocuments,
  listChatSessions,
  renameChatSession,
  sendChatMessage,
} from "../services/api";

function createRequestId() {
  if (typeof crypto !== "undefined" && crypto.randomUUID) {
    return crypto.randomUUID();
  }

  return `req-${Date.now()}-${Math.random().toString(16).slice(2)}`;
}

function formatMessageTime(value) {
  if (!value) {
    return "";
  }

  try {
    return new Date(value).toLocaleTimeString(undefined, {
      hour: "2-digit",
      minute: "2-digit",
    });
  } catch {
    return "";
  }
}

function ChatPage() {
  const { documentId, sessionId: routeSessionId } = useParams();
  const navigate = useNavigate();

  const [documentName, setDocumentName] = useState("");
  const [sessions, setSessions] = useState([]);
  const [activeSessionId, setActiveSessionId] = useState(routeSessionId || null);
  const [messages, setMessages] = useState([]);
  const [question, setQuestion] = useState("");
  const [loadingSessions, setLoadingSessions] = useState(true);
  const [loadingMessages, setLoadingMessages] = useState(false);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState("");
  const [lastFailed, setLastFailed] = useState(null);
  const [pendingDeleteSession, setPendingDeleteSession] = useState(null);
  const [deletingSession, setDeletingSession] = useState(false);

  const activeSessionIdRef = useRef(activeSessionId);
  const messagesEndRef = useRef(null);

  useEffect(() => {
    activeSessionIdRef.current = activeSessionId;
  }, [activeSessionId]);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, sending]);

  const loadSessions = useCallback(async () => {
    setLoadingSessions(true);
    try {
      const data = await listChatSessions(documentId);
      setSessions(data.sessions || []);
      return data.sessions || [];
    } catch (err) {
      setError(err.message || "Failed to load conversations.");
      return [];
    } finally {
      setLoadingSessions(false);
    }
  }, [documentId]);

  const loadMessages = useCallback(async (sessionId) => {
    if (!sessionId) {
      setMessages([]);
      return;
    }

    setLoadingMessages(true);
    setError("");

    try {
      const data = await getChatMessages(sessionId);
      if (activeSessionIdRef.current !== sessionId) {
        return;
      }

      setMessages(
        (data.messages || []).map((message) => ({
          role: message.role,
          content: message.content,
          sources: message.sources || [],
          created_at: message.created_at,
          message_id: message.message_id,
        })),
      );
    } catch (err) {
      if (activeSessionIdRef.current === sessionId) {
        setError(err.message || "Failed to load messages.");
        setMessages([]);
      }
    } finally {
      if (activeSessionIdRef.current === sessionId) {
        setLoadingMessages(false);
      }
    }
  }, []);

  useEffect(() => {
    let cancelled = false;

    async function bootstrap() {
      let documentExists = false;

      try {
        const docs = await getDocuments();
        if (cancelled) {
          return;
        }

        const match = (docs.documents || []).find(
          (document) => document.document_id === documentId,
        );
        documentExists = Boolean(match);
        setDocumentName(match?.filename || "Deleted document");
      } catch {
        if (!cancelled) {
          setDocumentName("Deleted document");
        }
      }

      const loadedSessions = await loadSessions();
      if (cancelled) {
        return;
      }

      if (routeSessionId) {
        setActiveSessionId(routeSessionId);
        await loadMessages(routeSessionId);
        return;
      }

      if (loadedSessions.length > 0) {
        const latest = loadedSessions[0];
        setActiveSessionId(latest.session_id);
        navigate(`/chat/${documentId}/${latest.session_id}`, { replace: true });
        await loadMessages(latest.session_id);
        return;
      }

      if (!documentExists) {
        setError(
          "This document is no longer available. Open Archived chats to review saved conversations.",
        );
        return;
      }

      try {
        const created = await createChatSession(documentId);
        if (cancelled) {
          return;
        }

        setSessions([created]);
        setActiveSessionId(created.session_id);
        setMessages([]);
        navigate(`/chat/${documentId}/${created.session_id}`, { replace: true });
      } catch (err) {
        if (!cancelled) {
          setError(err.message || "Failed to start a chat session.");
        }
      }
    }

    bootstrap();

    return () => {
      cancelled = true;
    };
  }, [documentId, routeSessionId, loadSessions, loadMessages, navigate]);

  const handleSelectSession = async (sessionId) => {
    if (sessionId === activeSessionId) {
      return;
    }

    setActiveSessionId(sessionId);
    setLastFailed(null);
    navigate(`/chat/${documentId}/${sessionId}`);
    await loadMessages(sessionId);
  };

  const handleNewChat = async () => {
    setError("");
    try {
      const created = await createChatSession(documentId);
      setSessions((current) => [created, ...current]);
      setActiveSessionId(created.session_id);
      setMessages([]);
      setLastFailed(null);
      navigate(`/chat/${documentId}/${created.session_id}`);
    } catch (err) {
      setError(err.message || "Failed to create chat.");
    }
  };

  const handleRenameSession = async (session) => {
    const nextTitle = window.prompt("Rename conversation", session.title);
    if (!nextTitle || !nextTitle.trim()) {
      return;
    }

    try {
      const updated = await renameChatSession(session.session_id, nextTitle.trim());
      setSessions((current) =>
        current.map((item) =>
          item.session_id === updated.session_id ? updated : item,
        ),
      );
    } catch (err) {
      setError(err.message || "Failed to rename conversation.");
    }
  };

  const handleDeleteSession = (session) => {
    setPendingDeleteSession(session);
  };

  const confirmDeleteSession = async () => {
    if (!pendingDeleteSession) {
      return;
    }

    const session = pendingDeleteSession;

    try {
      setDeletingSession(true);
      setError("");
      await deleteChatSession(session.session_id);
      const remaining = sessions.filter(
        (item) => item.session_id !== session.session_id,
      );
      setSessions(remaining);
      setPendingDeleteSession(null);

      if (session.session_id === activeSessionId) {
        if (remaining.length > 0) {
          await handleSelectSession(remaining[0].session_id);
        } else {
          await handleNewChat();
        }
      }
    } catch (err) {
      setError(err.message || "Failed to delete conversation.");
    } finally {
      setDeletingSession(false);
    }
  };

  const submitQuestion = async (trimmedQuestion, requestId) => {
    if (!activeSessionId || sending) {
      return;
    }

    const sessionAtSend = activeSessionId;

    setMessages((current) => [
      ...current,
      {
        role: "user",
        content: trimmedQuestion,
        created_at: new Date().toISOString(),
      },
    ]);
    setSending(true);
    setError("");
    setLastFailed(null);

    try {
      const response = await sendChatMessage(
        sessionAtSend,
        trimmedQuestion,
        requestId,
      );

      if (activeSessionIdRef.current !== sessionAtSend) {
        return;
      }

      setMessages((current) => [
        ...current,
        {
          role: "assistant",
          content: response.answer,
          sources: response.sources || [],
          created_at: new Date().toISOString(),
          message_id: response.message_id,
        },
      ]);

      setSessions((current) => {
        const updated = current.map((session) =>
          session.session_id === sessionAtSend
            ? {
                ...session,
                title:
                  session.title === "New chat"
                    ? trimmedQuestion.slice(0, 60)
                    : session.title,
                updated_at: new Date().toISOString(),
              }
            : session,
        );

        return [...updated].sort(
          (left, right) =>
            new Date(right.updated_at).getTime() -
            new Date(left.updated_at).getTime(),
        );
      });
    } catch (err) {
      if (activeSessionIdRef.current === sessionAtSend) {
        setError(err.message || "Failed to get answer.");
        setLastFailed({ question: trimmedQuestion, requestId });
        setMessages((current) => {
          const next = [...current];
          if (
            next.length > 0 &&
            next[next.length - 1].role === "user" &&
            next[next.length - 1].content === trimmedQuestion
          ) {
            next.pop();
          }
          return next;
        });
      }
    } finally {
      if (activeSessionIdRef.current === sessionAtSend) {
        setSending(false);
      }
    }
  };

  const handleSubmit = async (event) => {
    event.preventDefault();

    const trimmedQuestion = question.trim();
    if (!trimmedQuestion || sending || !activeSessionId) {
      return;
    }

    setQuestion("");
    await submitQuestion(trimmedQuestion, createRequestId());
  };

  const handleRetry = async () => {
    if (!lastFailed) {
      return;
    }

    await submitQuestion(lastFailed.question, lastFailed.requestId);
  };

  const activeSession = sessions.find(
    (session) => session.session_id === activeSessionId,
  );

  return (
    <main className="chat-page">
      <AppShell
        showNav
        actions={
          <button
            type="button"
            className="btn btn-secondary btn-sm"
            onClick={() => navigate("/documents")}
          >
            All documents
          </button>
        }
      >
      <div className="chat-shell">
        <ChatSidebar
          sessions={sessions}
          activeSessionId={activeSessionId}
          loading={loadingSessions}
          onNewChat={handleNewChat}
          onSelectSession={handleSelectSession}
          onRenameSession={handleRenameSession}
          onDeleteSession={handleDeleteSession}
        />

        <div className="chat-main">
          <header className="chat-header">
            <button
              className="back-button"
              onClick={() => navigate("/documents")}
              aria-label="Back to documents"
            >
              ←
            </button>

            <div className="chat-document-info">
              <div className="chat-pdf-icon">PDF</div>

              <div>
                <h1>{activeSession?.title || "PDF Chat"}</h1>
                <p>{documentName}</p>
              </div>
            </div>
          </header>

          {activeSession?.document_available === false && (
            <div className="chat-archive-banner alert">
              This document was deleted. You can still read this chat, or open
              all archived chats from the Documents page.
              <button
                type="button"
                className="btn btn-ghost btn-sm"
                onClick={() => navigate("/chats/archived")}
              >
                Open archived chats
              </button>
            </div>
          )}

          <section className="chat-messages">
            {loadingMessages ? (
              <div className="chat-empty">
                <p>Loading conversation...</p>
              </div>
            ) : messages.length === 0 && !sending ? (
              <div className="chat-empty">
                <div className="chat-empty-icon">✦</div>
                <h2>Ask anything about your PDF</h2>
                <p>
                  Follow-up questions stay in this conversation. Start a new
                  chat anytime from the sidebar.
                </p>
              </div>
            ) : (
              messages.map((message, index) => (
                <div
                  key={message.message_id || `${message.role}-${index}`}
                  className={`message-row ${message.role}`}
                >
                  {message.role === "assistant" && (
                    <div className="message-avatar">AI</div>
                  )}

                  <div className="message-content">
                    <div className="message-bubble">
                      <ReactMarkdown>{message.content}</ReactMarkdown>
                    </div>

                    {message.created_at && (
                      <p className="message-time">
                        {formatMessageTime(message.created_at)}
                      </p>
                    )}

                    {message.sources && message.sources.length > 0 && (
                      <div className="sources">
                        <p className="sources-title">Sources</p>
                        <div className="source-list">
                          {message.sources.map((source, sourceIndex) => (
                            <div className="source-item" key={sourceIndex}>
                              <span>Page {source.page}</span>
                              <span>{source.document}</span>
                            </div>
                          ))}
                        </div>
                      </div>
                    )}
                  </div>
                </div>
              ))
            )}

            {sending && (
              <div className="message-row assistant">
                <div className="message-avatar">AI</div>
                <div className="message-bubble typing">Thinking...</div>
              </div>
            )}

            <div ref={messagesEndRef} />
          </section>

          {error && (
            <div className="chat-error alert alert-error">
              <span>{error}</span>
              {lastFailed && (
                <button
                  type="button"
                  className="btn btn-ghost btn-sm"
                  onClick={handleRetry}
                  disabled={sending}
                >
                  Retry
                </button>
              )}
            </div>
          )}

          <form className="chat-input-container" onSubmit={handleSubmit}>
            <input
              type="text"
              value={question}
              onChange={(event) => setQuestion(event.target.value)}
              placeholder={
                activeSession?.document_available === false
                  ? "Document deleted — chat is read-only"
                  : "Ask something about your PDF..."
              }
              disabled={
                sending ||
                !activeSessionId ||
                activeSession?.document_available === false
              }
            />

            <button
              type="submit"
              disabled={
                sending ||
                !question.trim() ||
                !activeSessionId ||
                activeSession?.document_available === false
              }
            >
              {sending ? "..." : "↑"}
            </button>
          </form>

          <p className="chat-disclaimer">
            Answers are generated from your uploaded document. Conversation
            history is saved for this chat only.
          </p>
        </div>
      </div>

      <ConfirmDialog
        open={Boolean(pendingDeleteSession)}
        title="Delete conversation?"
        message={
          pendingDeleteSession
            ? `Delete "${pendingDeleteSession.title}"? Messages in this chat will be permanently removed.`
            : ""
        }
        confirmLabel="Delete chat"
        busy={deletingSession}
        onCancel={() => {
          if (!deletingSession) {
            setPendingDeleteSession(null);
          }
        }}
        onConfirm={confirmDeleteSession}
      />
      </AppShell>
    </main>
  );
}

export default ChatPage;
