const API_BASE_URL = import.meta.env.VITE_API_BASE_URL;

export async function getDocuments() {
  const response = await fetch(`${API_BASE_URL}/api/documents`);

  if (!response.ok) {
    throw new Error("Failed to fetch documents.");
  }

  return response.json();
}

export async function uploadDocument(file) {
  const formData = new FormData();

  formData.append("file", file);

  const response = await fetch(`${API_BASE_URL}/api/documents/upload`, {
    method: "POST",
    body: formData,
  });

  if (!response.ok) {
    const error = await response.json();

    throw new Error(error?.error?.message || "Failed to upload document.");
  }

  return response.json();
}

export async function deleteDocument(documentId) {
  const response = await fetch(`${API_BASE_URL}/api/documents/${documentId}`, {
    method: "DELETE",
  });

  if (!response.ok) {
    throw new Error(
      await readApiError(response, "Failed to delete document."),
    );
  }
}

async function readApiError(response, fallbackMessage) {
  try {
    const error = await response.json();
    return error?.error?.message || fallbackMessage;
  } catch {
    return fallbackMessage;
  }
}

export async function createChatSession(documentId, title = null) {
  const response = await fetch(`${API_BASE_URL}/api/chat/sessions`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      document_id: documentId,
      title: title || null,
    }),
  });

  if (!response.ok) {
    throw new Error(
      await readApiError(response, "Failed to create chat session."),
    );
  }

  return response.json();
}

export async function listChatSessions(documentId, limit = 50, offset = 0) {
  const params = new URLSearchParams({
    limit: String(limit),
    offset: String(offset),
  });

  if (documentId) {
    params.set("document_id", documentId);
  }

  const response = await fetch(
    `${API_BASE_URL}/api/chat/sessions?${params.toString()}`,
  );

  if (!response.ok) {
    throw new Error(
      await readApiError(response, "Failed to load chat sessions."),
    );
  }

  return response.json();
}

export async function getChatSession(sessionId) {
  const response = await fetch(
    `${API_BASE_URL}/api/chat/sessions/${sessionId}`,
  );

  if (!response.ok) {
    throw new Error(
      await readApiError(response, "Failed to load chat session."),
    );
  }

  return response.json();
}

export async function getChatMessages(sessionId, limit = 100, offset = 0) {
  const params = new URLSearchParams({
    limit: String(limit),
    offset: String(offset),
  });

  const response = await fetch(
    `${API_BASE_URL}/api/chat/sessions/${sessionId}/messages?${params.toString()}`,
  );

  if (!response.ok) {
    throw new Error(
      await readApiError(response, "Failed to load chat messages."),
    );
  }

  return response.json();
}

export async function renameChatSession(sessionId, title) {
  const response = await fetch(
    `${API_BASE_URL}/api/chat/sessions/${sessionId}`,
    {
      method: "PATCH",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ title }),
    },
  );

  if (!response.ok) {
    throw new Error(
      await readApiError(response, "Failed to rename chat session."),
    );
  }

  return response.json();
}

export async function deleteChatSession(sessionId) {
  const response = await fetch(
    `${API_BASE_URL}/api/chat/sessions/${sessionId}`,
    {
      method: "DELETE",
    },
  );

  if (!response.ok) {
    throw new Error(
      await readApiError(response, "Failed to delete chat session."),
    );
  }
}

export async function sendChatMessage(sessionId, question, requestId) {
  const response = await fetch(`${API_BASE_URL}/api/chat`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      session_id: sessionId,
      question,
      request_id: requestId,
    }),
  });

  if (!response.ok) {
    throw new Error(await readApiError(response, "Failed to get answer."));
  }

  return response.json();
}

export async function generateQuiz(documentId, numberOfQuestions) {
  const response = await fetch(`${API_BASE_URL}/api/quiz`, {
    method: "POST",

    headers: {
      "Content-Type": "application/json",
    },

    body: JSON.stringify({
      document_id: documentId,
      number_of_questions: numberOfQuestions,
    }),
  });

  if (!response.ok) {
    const error = await response.json();

    throw new Error(error?.error?.message || "Failed to generate quiz.");
  }

  return response.json();
}

export async function submitQuiz(quizId, answers) {
  const response = await fetch(`${API_BASE_URL}/api/quiz/submit`, {
    method: "POST",

    headers: {
      "Content-Type": "application/json",
    },

    body: JSON.stringify({
      quiz_id: quizId,
      answers: answers,
    }),
  });

  if (!response.ok) {
    const error = await response.json();

    throw new Error(error?.error?.message || "Failed to submit quiz.");
  }

  return response.json();
}

export async function generateNotes(documentId) {
  const response = await fetch(`${API_BASE_URL}/api/notes`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      document_id: documentId,
    }),
  });

  if (!response.ok) {
    const error = await response.json();

    throw new Error(error?.error?.message || "Failed to generate notes.");
  }

  return response.json();
}

export async function analyzePyq(documentIds, subject) {
  const response = await fetch(`${API_BASE_URL}/api/pyq/analyze`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      document_ids: documentIds,
      subject: subject || null,
    }),
  });

  if (!response.ok) {
    const error = await response.json();

    throw new Error(
      error?.error?.message || "Failed to analyze previous year questions.",
    );
  }

  return response.json();
}