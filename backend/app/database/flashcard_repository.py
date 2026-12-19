
import hashlib
import json
import re
import uuid

from mysql.connector import IntegrityError

from app.database.mysql import get_mysql_connection


def _normalize_front(front: str) -> str:
    """Normalize a flashcard question for duplicate detection."""
    return re.sub(r"\s+", " ", front).strip().casefold()


def _format_card(card: dict | None) -> dict | None:
    """Convert the database result into a consistent Python dictionary."""
    if card is None:
        return None

    pages = card.get("source_pages")

    if isinstance(pages, str):
        try:
            card["source_pages"] = json.loads(pages)
        except json.JSONDecodeError:
            card["source_pages"] = []

    return card


def create_flashcard(
    document_id: str,
    front: str,
    back: str,
    source_question: str | None = None,
    source_pages: list[int] | None = None,
) -> dict:
    
    normalized_front = _normalize_front(front)

    if not normalized_front:
        raise ValueError("Flashcard question cannot be empty.")

    if not back.strip():
        raise ValueError("Flashcard answer cannot be empty.")

    content_hash = hashlib.sha256(
        normalized_front.encode("utf-8")
    ).hexdigest()

    flashcard_id = str(uuid.uuid4())
    connection = get_mysql_connection()
    cursor = None

    try:
        cursor = connection.cursor(dictionary=True)

        query = """
            INSERT INTO flashcards (
                flashcard_id,
                document_id,
                front,
                back,
                source_question,
                source_pages,
                content_hash
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """

        values = (
            flashcard_id,
            document_id,
            front.strip(),
            back.strip(),
            source_question,
            json.dumps(source_pages or []),
            content_hash,
        )

        try:
            cursor.execute(query, values)
            connection.commit()

        except IntegrityError as error:
            connection.rollback()

            # MySQL error 1062 means a duplicate key.
            if error.errno != 1062:
                raise

            cursor.execute(
                """
                SELECT *
                FROM flashcards
                WHERE document_id = %s
                  AND content_hash = %s
                LIMIT 1
                """,
                (document_id, content_hash),
            )

            existing_card = cursor.fetchone()

            if existing_card is None:
                raise

            return _format_card(existing_card)

        cursor.execute(
            """
            SELECT *
            FROM flashcards
            WHERE flashcard_id = %s
            """,
            (flashcard_id,),
        )

        card = cursor.fetchone()

        if card is None:
            raise RuntimeError("Flashcard was saved but could not be retrieved.")

        return _format_card(card)

    finally:
        if cursor is not None:
            cursor.close()

        connection.close()


def get_flashcards_by_document(document_id: str) -> list[dict]:
    """Return all flashcards associated with one PDF."""
    connection = get_mysql_connection()
    cursor = None

    try:
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT *
            FROM flashcards
            WHERE document_id = %s
            ORDER BY created_at DESC
            """,
            (document_id,),
        )

        return [
            _format_card(card)
            for card in cursor.fetchall()
        ]

    finally:
        if cursor is not None:
            cursor.close()

        connection.close()


def get_flashcard_by_id(flashcard_id: str) -> dict | None:
    """Retrieve one flashcard using its ID."""
    connection = get_mysql_connection()
    cursor = None

    try:
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT *
            FROM flashcards
            WHERE flashcard_id = %s
            LIMIT 1
            """,
            (flashcard_id,),
        )

        return _format_card(cursor.fetchone())

    finally:
        if cursor is not None:
            cursor.close()

        connection.close()


def delete_flashcard(
    flashcard_id: str,
    document_id: str,
) -> bool:
    connection = get_mysql_connection()
    cursor = None

    try:
        cursor = connection.cursor()

        cursor.execute(
            """
            DELETE FROM flashcards
            WHERE flashcard_id = %s
              AND document_id = %s
            """,
            (flashcard_id, document_id),
        )

        deleted = cursor.rowcount > 0
        connection.commit()

        return deleted

    except Exception:
        connection.rollback()
        raise

    finally:
        if cursor is not None:
            cursor.close()

        connection.close()
