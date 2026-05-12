from app.vector_store import refresh_vector_store, search_sops


def search_sop(query, role="Manager", k=3):
    """Compatibility helper for older code that expects a list of documents."""
    return [doc for doc, _score in search_sops(query, role=role, top_k=k)]


def generate_answer(query, role="Customer"):
    results = search_sops(query, role=role, top_k=3)

    if not results:
        return {
            "answer": "No accessible SOP information was found for this role.",
            "citations": [],
        }

    answer_parts = []
    citations = []
    seen_sources = set()

    for doc, _score in results:
        source = doc.metadata.get("source", "Unknown source")
        version = doc.metadata.get("version", "unknown")
        answer_parts.append(doc.page_content.strip())

        if source not in seen_sources:
            seen_sources.add(source)
            citations.append({"source": source, "version": version})

    return {
        "answer": "\n\n".join(answer_parts),
        "citations": citations,
    }


def refresh_knowledge_base():
    refresh_vector_store()
    return True
