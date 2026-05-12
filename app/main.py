from datetime import datetime

from fastapi import FastAPI
from pydantic import BaseModel

from app.database import (
    add_document,
    add_feedback,
    create_tables,
    get_documents,
    get_feedback_counts,
    get_feedback_records,
)
from app.vector_store import refresh_vector_store, search_sops


app = FastAPI(title="Retail SOP Assistant")
create_tables()


class FeedbackRequest(BaseModel):
    question: str
    answer: str = ""
    feedback_type: str
    role: str = ""
    issue: str = ""
    suggestion: str = ""
    rating: int | None = None
    citations: str = ""


class DocumentRecordRequest(BaseModel):
    file_name: str
    version: str
    uploaded_by: str = "Admin"


GREETINGS = {"hi", "hello", "hey", "good morning", "good evening"}
ROLE_NAMES = {"Customer", "Cashier", "Manager", "Admin"}
ROLE_TOPICS = {
    "Customer": {"order", "cancel", "return"},
    "Cashier": {"order", "cancel", "return", "billing"},
    "Manager": {"order", "cancel", "return", "billing", "stock"},
    "Admin": {"order", "cancel", "return", "billing", "stock"},
}


def _detect_topic(query):
    q_lower = query.lower()
    topic_keywords = {
        "billing": ["billing", "bill", "barcode", "payment", "invoice", "receipt"],
        "stock": ["stock", "inventory", "warehouse", "shelf", "shelves", "low-stock"],
        "return": ["return", "returns", "refund", "damaged"],
        "cancel": ["cancel", "cancellation"],
        "order": ["order", "ordering", "delivery"],
    }

    for topic, keywords in topic_keywords.items():
        if any(keyword in q_lower for keyword in keywords):
            return topic

    return None


def _normalize_query(query):
    menu_mapping = {
        "order": "ordering process",
        "ordering": "ordering process",
        "cancel": "cancellation process",
        "cancellation": "cancellation process",
        "return": "return process",
        "returns": "return process",
        "refund": "return refund process",
        "refunds": "return refund process",
        "billing": "billing process exceptions",
        "stock": "stock process inventory",
        "inventory": "stock process inventory",
    }
    return menu_mapping.get(query.lower().strip(), query)


def _format_answer(results):
    chunks = []
    citations = []
    seen_sources = set()

    for number, (doc, _score) in enumerate(results, start=1):
        source = doc.metadata.get("source", "Unknown source")
        version = doc.metadata.get("version", "unknown")
        chunks.append(f"{number}. {doc.page_content.strip()}")

        citation_key = (source, version)
        if citation_key not in seen_sources:
            seen_sources.add(citation_key)
            citations.append(f"- {source} (version {version})")

    return (
        "Answer:\n\n"
        "Based on the accessible SOP documents, follow these steps:\n\n"
        + "\n\n".join(chunks)
        + "\n\nCitations:\n"
        + "\n".join(citations)
    )


@app.get("/")
def home():
    return {"message": "Retail SOP Assistant Running Successfully"}


@app.get("/ask")
def ask(q: str, role: str = "Customer"):
    role = role if role in ROLE_NAMES else "Customer"
    q_lower = q.lower().strip()

    if q_lower in GREETINGS:
        return {
            "question": q,
            "role": role,
            "answer": (
                "Hi. Welcome to Retail SOP Assistant.\n\n"
                "You can ask about ordering, cancellations, returns, billing exceptions, or stock SOPs. "
                "Your role controls which SOPs you can access."
            ),
            "citations": [],
        }

    topic = _detect_topic(q)
    if topic and topic not in ROLE_TOPICS[role]:
        return {
            "question": q,
            "role": role,
            "answer": f"Access denied for role: {role}. This topic requires a higher access level.",
            "citations": [],
        }

    query = _normalize_query(q)
    results = search_sops(query, role, top_k=3, topic=topic)

    if not results:
        return {
            "question": q,
            "role": role,
            "answer": f"No accessible SOP information was found for role: {role}.",
            "citations": [],
        }

    citations = [
        {
            "source": doc.metadata.get("source", "Unknown source"),
            "version": doc.metadata.get("version", "unknown"),
        }
        for doc, _score in results
    ]

    return {
        "question": q,
        "role": role,
        "answer": _format_answer(results),
        "citations": citations,
    }


@app.post("/feedback")
def feedback(payload: FeedbackRequest):
    feedback_type = payload.feedback_type.upper()
    if feedback_type not in {"GOOD", "BAD"}:
        feedback_type = "BAD"

    add_feedback(
        question=payload.question,
        answer=payload.answer,
        feedback_type=feedback_type,
        issue=payload.issue,
        suggestion=payload.suggestion,
        role=payload.role,
        rating=payload.rating,
        citations=payload.citations,
        review_status="Pending Review" if feedback_type == "BAD" else "Reviewed",
        timestamp=datetime.now().isoformat(timespec="seconds"),
    )

    good, bad = get_feedback_counts()
    return {"message": "Feedback saved", "good": good, "bad": bad}


@app.get("/feedback")
def feedback_records():
    good, bad = get_feedback_counts()
    return {
        "summary": {
            "good": good,
            "bad": bad,
            "total": good + bad,
        },
        "feedback": get_feedback_records(),
    }


@app.post("/documents")
def record_document(payload: DocumentRecordRequest):
    add_document(
        file_name=payload.file_name,
        version=payload.version,
        uploaded_by=payload.uploaded_by,
        uploaded_at=datetime.now().isoformat(timespec="seconds"),
    )
    return {"message": "Document version recorded"}


@app.get("/documents")
def documents():
    return {"documents": get_documents()}


@app.post("/refresh")
def refresh():
    refresh_vector_store()
    return {"message": "Vector store refreshed"}
