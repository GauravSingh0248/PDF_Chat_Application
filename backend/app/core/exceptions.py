class AppException(Exception):
    def __init__(
        self,
        code: str,
        message: str,
        status_code: int,
        request_id: str | None = None,
    ):
        self.code = code
        self.message = message
        self.status_code = status_code
        self.request_id = request_id

        super().__init__(message)


class DocumentNotFoundException(AppException):
    def __init__(self, request_id: str | None = None):
        super().__init__(
            code="DOCUMENT_NOT_FOUND",
            message="Document not found.",
            status_code=404,
            request_id=request_id,
        )


class DocumentNotReadyException(AppException):
    def __init__(self, request_id: str | None = None):
        super().__init__(
            code="DOCUMENT_NOT_READY",
            message="Document is not ready for chat.",
            status_code=409,
            request_id=request_id,
        )


class DocumentDeletionException(AppException):
    def __init__(self, detail: str | None = None):
        super().__init__(
            code="DOCUMENT_DELETION_FAILED",
            message=detail
            or "Failed to delete the document. Please try again.",
            status_code=500,
        )


class QuizNotFoundException(AppException):
    def __init__(self, quiz_id: str):
        super().__init__(
            code="QUIZ_NOT_FOUND",
            message=f"Quiz with id '{quiz_id}' not found",
            status_code=404,
        )


class InvalidQuizQuestionException(AppException):
    def __init__(self, question_id: int):
        super().__init__(
            code="INVALID_QUIZ_QUESTION",
            message=f"Invalid question id '{question_id}'",
            status_code=400,
        )


class InsufficientPYQDocumentsException(AppException):
    def __init__(self):
        super().__init__(
            code="INSUFFICIENT_PYQ_DOCUMENTS",
            message=(
                "PYQ analysis requires at least 2 processed previous-year "
                "question papers."
            ),
            status_code=400,
        )


class DocumentContentNotFoundException(AppException):
    def __init__(self, detail: str | None = None):
        super().__init__(
            code="DOCUMENT_CONTENT_NOT_FOUND",
            message=detail or "No content found for the selected documents.",
            status_code=404,
        )


class PYQAnalysisFailedException(AppException):
    def __init__(self, detail: str | None = None):
        super().__init__(
            code="PYQ_ANALYSIS_FAILED",
            message=detail
            or "Failed to analyze previous year questions. Please try again.",
            status_code=502,
        )


# --- Auth / temporary user ---


class TemporaryAuthDisabledException(AppException):
    def __init__(self, detail: str | None = None):
        super().__init__(
            code="TEMPORARY_AUTH_DISABLED",
            message=detail
            or "Temporary development authentication is disabled in this environment.",
            status_code=403,
        )


# --- MongoDB ---


class MongoConnectionException(AppException):
    def __init__(self, detail: str | None = None):
        super().__init__(
            code="MONGODB_CONNECTION_FAILED",
            message=detail
            or "Unable to connect to the conversation database. Please try again later.",
            status_code=503,
        )


class MongoOperationException(AppException):
    def __init__(self, detail: str | None = None, request_id: str | None = None):
        super().__init__(
            code="MONGODB_OPERATION_FAILED",
            message=detail
            or "A conversation database operation failed. Please try again.",
            status_code=503,
            request_id=request_id,
        )


# --- Chat sessions / messages ---


class ChatSessionNotFoundException(AppException):
    def __init__(self, request_id: str | None = None):
        super().__init__(
            code="CHAT_SESSION_NOT_FOUND",
            message="The requested chat session does not exist.",
            status_code=404,
            request_id=request_id,
        )


class ChatSessionAccessDeniedException(AppException):
    def __init__(self, request_id: str | None = None):
        super().__init__(
            code="CHAT_SESSION_ACCESS_DENIED",
            message="You do not have access to this chat session.",
            status_code=403,
            request_id=request_id,
        )


class EmptyQuestionException(AppException):
    def __init__(self, request_id: str | None = None):
        super().__init__(
            code="EMPTY_QUESTION",
            message="Question cannot be empty.",
            status_code=400,
            request_id=request_id,
        )


class DuplicateChatRequestException(AppException):
    def __init__(self, request_id: str | None = None):
        super().__init__(
            code="DUPLICATE_CHAT_REQUEST",
            message="This request was already processed.",
            status_code=409,
            request_id=request_id,
        )


class MessagePersistenceException(AppException):
    def __init__(self, detail: str | None = None, request_id: str | None = None):
        super().__init__(
            code="MESSAGE_PERSISTENCE_FAILED",
            message=detail or "Failed to save chat messages. Please try again.",
            status_code=500,
            request_id=request_id,
        )


class InvalidPaginationException(AppException):
    def __init__(self, detail: str | None = None):
        super().__init__(
            code="INVALID_PAGINATION",
            message=detail or "Invalid pagination parameters.",
            status_code=400,
        )


# --- AI / RAG ---


class LLMServiceException(AppException):
    def __init__(
        self,
        detail: str | None = None,
        status_code: int = 502,
        request_id: str | None = None,
        code: str = "LLM_SERVICE_FAILED",
    ):
        super().__init__(
            code=code,
            message=detail or "The AI service failed to generate a response.",
            status_code=status_code,
            request_id=request_id,
        )


class LLMRateLimitException(AppException):
    def __init__(self, request_id: str | None = None):
        super().__init__(
            code="LLM_RATE_LIMIT_EXCEEDED",
            message="The AI service rate limit was exceeded. Please try again shortly.",
            status_code=429,
            request_id=request_id,
        )


class LLMTimeoutException(AppException):
    def __init__(self, request_id: str | None = None):
        super().__init__(
            code="LLM_TIMEOUT",
            message="The AI service timed out. Please try again.",
            status_code=504,
            request_id=request_id,
        )


class EmptyLLMResponseException(AppException):
    def __init__(self, request_id: str | None = None):
        super().__init__(
            code="EMPTY_LLM_RESPONSE",
            message="The AI service returned an empty response.",
            status_code=502,
            request_id=request_id,
        )


class RetrievalException(AppException):
    def __init__(self, detail: str | None = None, request_id: str | None = None):
        super().__init__(
            code="DOCUMENT_RETRIEVAL_FAILED",
            message=detail or "Failed to retrieve document context.",
            status_code=502,
            request_id=request_id,
        )


class ContextBudgetExceededException(AppException):
    def __init__(self, request_id: str | None = None):
        super().__init__(
            code="CONTEXT_TOKEN_LIMIT_EXCEEDED",
            message="Conversation context exceeds the configured token budget.",
            status_code=400,
            request_id=request_id,
        )
