# Chat History and Context Management

## Overview

The chat system is now a persistent, context-aware conversational RAG flow.

| Store | Responsibility |
|---|---|
| MySQL | Document metadata |
| ChromaDB | Vector embeddings / retrieval |
| MongoDB Atlas | Chat sessions and messages |

Authentication is deferred. Development uses a temporary user dependency (`DEV_USER_ID`) that is blocked when `APP_ENV=production`.

## Environment variables

See `.env.example` for the full list. Important new/updated keys:

```env
MONGODB_URI=
MONGODB_DATABASE=
MONGODB_USERNAME=
MONGODB_PASSWORD=
MONGODB_CONNECT_TIMEOUT_MS=10000
MONGODB_SERVER_SELECTION_TIMEOUT_MS=10000

APP_ENV=development
DEV_USER_ID=dev-user-001

CHAT_HISTORY_MAX_TURNS=5
CHAT_CONTEXT_TOKEN_BUDGET=2000
CHAT_RETRIEVAL_K=4
GEMINI_CHAT_MODEL=gemini-3.6-flash
GEMINI_REWRITE_MODEL=gemini-3.6-flash
```

## MongoDB collections

### `chat_sessions`

| Field | Type | Notes |
|---|---|---|
| `_id` | string UUID | Session id |
| `user_id` | string | Temporary/dev user id today |
| `document_id` | string | MySQL document id |
| `title` | string | Auto-set from first question |
| `summary` | string \| null | Reserved for future summarization |
| `created_at` | UTC datetime | |
| `updated_at` | UTC datetime | Touched on activity |

Indexes:

- `(user_id, updated_at desc)`
- `(user_id, document_id, updated_at desc)`
- `(document_id)`

### `chat_messages`

| Field | Type | Notes |
|---|---|---|
| `_id` | string UUID | Message id |
| `session_id` | string | Parent session |
| `role` | `user` \| `assistant` | |
| `content` | string | Original user text / assistant answer |
| `sources` | array | Page citations for assistant messages |
| `metadata` | object \| null | e.g. rewritten query |
| `request_id` | string \| null | Idempotency key on assistant messages |
| `created_at` | UTC datetime | |

Indexes:

- `(session_id, created_at asc)`
- unique partial `(session_id, request_id)` where `request_id` is a string

## API endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/chat/sessions` | Create session `{ document_id, title? }` |
| GET | `/api/chat/sessions` | List sessions (`document_id`, `limit`, `offset`) |
| GET | `/api/chat/sessions/{session_id}` | Session details |
| GET | `/api/chat/sessions/{session_id}/messages` | Paginated messages |
| PATCH | `/api/chat/sessions/{session_id}` | Rename `{ title }` |
| DELETE | `/api/chat/sessions/{session_id}` | Delete session + messages |
| POST | `/api/chat` | Send message |

### Chat request (breaking change)

```json
{
  "session_id": "session-uuid",
  "question": "Explain its types.",
  "request_id": "unique-request-uuid"
}
```

`document_id` is resolved from the stored session.

### Chat response

```json
{
  "answer": "...",
  "sources": [{ "document": "...", "page": 4 }],
  "session_id": "...",
  "message_id": "...",
  "request_id": "...",
  "rewritten_question": "Explain the types of normalization."
}
```

## Context-aware RAG workflow

1. Validate question + session ownership
2. Load recent messages from MongoDB
3. Select short-term context (sliding window + token budget)
4. Optionally rewrite the question with Gemini for retrieval
5. Retrieve Chroma chunks filtered by the session's `document_id`
6. Generate answer with Gemini using history + document context
7. Persist user + assistant messages
8. Update session title/activity

Conversation history helps interpret follow-ups. Document chunks remain the factual source.

## Document deletion behavior

Deleting a document removes:

1. Chroma embeddings/chunks (required before metadata delete)
2. The uploaded PDF file (best-effort)
3. MySQL document metadata

Chat history is **preserved**. Related MongoDB sessions are marked with
`document_available: false` so the UI/API can show that the source PDF is gone.
New RAG answers for those sessions will fail with `DOCUMENT_NOT_FOUND`.

The frontend exposes a read-only **Archived chats** page at `/chats/archived`
for reviewing and deleting those preserved conversations.

Vector delete failures abort the operation so embeddings are not left behind
while MySQL still thinks the document exists.

## Error shape

```json
{
  "error": {
    "code": "CHAT_SESSION_NOT_FOUND",
    "message": "The requested chat session does not exist.",
    "request_id": "request-uuid"
  }
}
```

## Testing

Unit tests:

```bash
cd backend
venv\Scripts\activate
pytest tests/unit -q
```

Mongo integration tests:

```bash
pytest tests/integration -q -m integration
```

## Known limitations

- No real authentication yet (dev user only)
- No conversation summarization / long-term semantic memory
- No streaming responses
- Token estimation is approximate (chars/4)
- Cross-DB delete is best-effort, not transactional

## Future work

- Replace `get_current_user_id` with JWT auth
- Optional conversation summarization for long threads
- Streaming chat responses
- Dedicated Mongo test database in CI
