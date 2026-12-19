function formatTimestamp(value) {
  if (!value) {
    return "";
  }

  try {
    return new Date(value).toLocaleString(undefined, {
      month: "short",
      day: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    });
  } catch {
    return "";
  }
}

function ChatSidebar({
  sessions,
  activeSessionId,
  loading,
  onNewChat,
  onSelectSession,
  onRenameSession,
  onDeleteSession,
}) {
  return (
    <aside className="chat-sidebar">
      <div className="chat-sidebar-header">
        <h2>Chats</h2>
        <button
          type="button"
          className="btn btn-secondary btn-sm"
          onClick={onNewChat}
          disabled={loading}
        >
          New chat
        </button>
      </div>

      <div className="chat-sidebar-list">
        {loading && sessions.length === 0 ? (
          <p className="chat-sidebar-empty">Loading conversations...</p>
        ) : sessions.length === 0 ? (
          <p className="chat-sidebar-empty">
            No conversations yet. Start a new chat.
          </p>
        ) : (
          sessions.map((session) => {
            const active = session.session_id === activeSessionId;

            return (
              <div
                key={session.session_id}
                className={`chat-sidebar-item${active ? " active" : ""}`}
              >
                <button
                  type="button"
                  className="chat-sidebar-item-main"
                  onClick={() => onSelectSession(session.session_id)}
                  title={session.title}
                >
                  <span className="chat-sidebar-title">{session.title}</span>
                  <span className="chat-sidebar-meta">
                    {formatTimestamp(session.updated_at)}
                  </span>
                </button>

                <div className="chat-sidebar-actions">
                  <button
                    type="button"
                    title="Rename"
                    onClick={() => onRenameSession(session)}
                  >
                    ✎
                  </button>
                  <button
                    type="button"
                    title="Delete"
                    onClick={() => onDeleteSession(session)}
                  >
                    ⌫
                  </button>
                </div>
              </div>
            );
          })
        )}
      </div>
    </aside>
  );
}

export default ChatSidebar;
