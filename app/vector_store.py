import hashlib
import math
import os
from pathlib import Path
import re

from langchain_community.document_loaders import TextLoader
from langchain_community.vectorstores import FAISS
from langchain_core.embeddings import Embeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter


BASE_DIR = Path(__file__).resolve().parent.parent
DOCS_PATH = BASE_DIR / "docs"
INDEX_PATH = BASE_DIR / "faiss_index"


class RetailHashEmbeddings(Embeddings):
    """Small deterministic embedding model for offline FAISS search demos."""

    def __init__(self, size=512):
        self.size = size

    def _embed(self, text):
        vector = [0.0] * self.size
        tokens = re.findall(r"[a-z0-9]+", text.lower())

        for token in tokens:
            digest = hashlib.sha256(token.encode("utf-8")).hexdigest()
            vector[int(digest, 16) % self.size] += 1.0

        norm = math.sqrt(sum(value * value for value in vector))
        if norm:
            vector = [value / norm for value in vector]

        return vector

    def embed_documents(self, texts):
        return [self._embed(text) for text in texts]

    def embed_query(self, text):
        return self._embed(text)


def _access_levels_for_file(file_name):
    name = file_name.lower()

    if "billing" in name:
        return ["Cashier", "Manager", "Admin"]
    if "stock" in name:
        return ["Manager", "Admin"]
    if "return" in name or "order" in name or "cancel" in name:
        return ["Customer", "Cashier", "Manager", "Admin"]

    return ["Cashier", "Manager", "Admin"]


TOPIC_KEYWORDS = {
    "billing": ["billing", "bill", "barcode", "payment", "invoice", "receipt"],
    "stock": ["stock", "inventory", "warehouse", "shelf", "shelves", "low-stock"],
    "return": ["return", "returns", "refund", "damaged"],
    "cancel": ["cancel", "cancellation"],
    "order": ["order", "ordering", "delivery"],
}


def _doc_matches_topic(doc, topic):
    if not topic:
        return True

    source = doc.metadata.get("source", "").lower()
    content = doc.page_content.lower()
    keywords = TOPIC_KEYWORDS.get(topic, [])

    return any(keyword in source or keyword in content for keyword in keywords)


def _doc_source_matches_topic(doc, topic):
    if not topic:
        return True

    source = doc.metadata.get("source", "").lower()
    keywords = TOPIC_KEYWORDS.get(topic, [])
    return any(keyword in source for keyword in keywords)


def _document_version(path):
    return str(int(path.stat().st_mtime))


def _load_documents():
    documents = []
    DOCS_PATH.mkdir(exist_ok=True)

    for path in sorted(DOCS_PATH.iterdir()):
        if path.suffix.lower() != ".txt":
            continue

        loader = TextLoader(str(path), encoding="utf-8")
        loaded_docs = loader.load()

        for doc in loaded_docs:
            doc.metadata.update(
                {
                    "source": path.name,
                    "version": _document_version(path),
                    "access_roles": _access_levels_for_file(path.name),
                }
            )
            documents.append(doc)

    return documents


def create_vector_store():
    documents = _load_documents()
    if not documents:
        raise ValueError("No .txt SOP documents found in docs folder.")

    splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=60)
    split_docs = splitter.split_documents(documents)

    embeddings = RetailHashEmbeddings()
    vectorstore = FAISS.from_documents(split_docs, embeddings)
    vectorstore.save_local(str(INDEX_PATH))

    return vectorstore


def load_vector_store():
    embeddings = RetailHashEmbeddings()

    if not (INDEX_PATH / "index.faiss").exists():
        return create_vector_store()

    try:
        return FAISS.load_local(
            str(INDEX_PATH),
            embeddings,
            allow_dangerous_deserialization=True,
        )
    except Exception:
        return create_vector_store()


def refresh_vector_store():
    return create_vector_store()


def search_sops(query, role, top_k=4, topic=None):
    vectorstore = load_vector_store()
    role = role or "Customer"
    raw_results = vectorstore.similarity_search_with_score(query, k=10)
    accessible = []

    for doc, score in raw_results:
        allowed_roles = doc.metadata.get("access_roles", [])
        has_role_access = role in allowed_roles or role == "Admin"
        if has_role_access:
            accessible.append((doc, score))

    source_matches = [
        (doc, score) for doc, score in accessible if _doc_source_matches_topic(doc, topic)
    ]
    content_matches = [
        (doc, score) for doc, score in accessible if _doc_matches_topic(doc, topic)
    ]

    if source_matches:
        return source_matches[:top_k]

    return content_matches[:top_k]
