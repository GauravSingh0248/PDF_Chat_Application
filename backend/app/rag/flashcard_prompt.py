
from langchain_core.prompts import ChatPromptTemplate


FLASHCARD_PROMPT = ChatPromptTemplate.from_template(
    """
    You are an educational flashcard evaluator for an academic PDF app.

    Evaluate the student's question, assistant's answer, and retrieved
    PDF context.

    Create a flashcard only when the interaction contains a useful
    educational concept, definition, principle, process, formula, fact,
    or important relationship worth revising.

    Do not create cards for greetings, thanks, vague follow-ups,
    formatting requests, or unsupported information.

    If appropriate:
    - Write one clear, standalone question for the front.
    - Write a concise, accurate answer for the back.
    - Ground the answer in the supplied PDF context.
    - Do not invent facts or copy long paragraphs.

    If inappropriate, set should_create to false and leave front
    and back empty.

    STUDENT QUESTION:
    {question}

    ASSISTANT ANSWER:
    {answer}

    RETRIEVED PDF CONTEXT:
    {context}
    """
)
