from hashlib import sha256
import math
import re
from typing import Any

from sqlalchemy.orm import Session

from .config import get_settings
from .models import Link, Note, VoiceSample

DIMENSIONS = 64


class HashEmbeddingFunction:
    def name(self) -> str:
        return "agent-x-hash-embeddings"

    def __call__(self, input: list[str]) -> list[list[float]]:
        return [hash_embedding(text) for text in input]

    def embed_query(self, input: list[str]) -> list[list[float]]:
        return self(input)

    def embed_documents(self, input: list[str]) -> list[list[float]]:
        return self(input)


def hash_embedding(text: str) -> list[float]:
    vector = [0.0] * DIMENSIONS
    tokens = re.findall(r"[a-zA-Z0-9_]+", text.lower())
    for token in tokens:
        digest = sha256(token.encode("utf-8")).digest()
        idx = int.from_bytes(digest[:2], "big") % DIMENSIONS
        vector[idx] += 1.0
    norm = math.sqrt(sum(value * value for value in vector)) or 1.0
    return [value / norm for value in vector]


class MemoryStore:
    def __init__(self) -> None:
        self.available = False
        self.error = ""
        self.collection: Any | None = None
        try:
            import chromadb

            settings = get_settings()
            client = chromadb.PersistentClient(path=settings.chroma_path)
            self.collection = client.get_or_create_collection(
                "agent_x_memory",
                embedding_function=HashEmbeddingFunction(),
                metadata={"hnsw:space": "cosine"},
            )
            self.available = True
        except Exception as exc:  # pragma: no cover - depends on local chroma runtime
            self.error = str(exc)

    def upsert_note(self, note: Note, topic_name: str) -> None:
        self._upsert(
            doc_id=f"note:{note.id}",
            document=f"{topic_name}\n{note.title}\n{note.body}\n{note.source}",
            metadata={"kind": "note", "record_id": note.id, "topic_id": note.topic_id},
        )

    def upsert_link(self, link: Link, topic_name: str) -> None:
        self._upsert(
            doc_id=f"link:{link.id}",
            document=f"{topic_name}\n{link.title}\n{link.summary}\n{link.extracted_text}\n{link.url}",
            metadata={"kind": "link", "record_id": link.id, "topic_id": link.topic_id},
        )

    def upsert_voice_sample(self, sample: VoiceSample) -> None:
        self._upsert(
            doc_id=f"voice_sample:{sample.id}",
            document=f"{sample.title}\n{sample.body}",
            metadata={"kind": "voice_sample", "record_id": sample.id},
        )

    def _upsert(self, doc_id: str, document: str, metadata: dict[str, Any]) -> None:
        if not self.available or self.collection is None:
            return
        self.collection.upsert(ids=[doc_id], documents=[document], metadatas=[metadata])

    def query(self, text: str, topic_id: int | None = None, limit: int = 6) -> list[dict[str, Any]]:
        if not self.available or self.collection is None:
            return []
        where = {"topic_id": topic_id} if topic_id is not None else None
        result = self.collection.query(query_texts=[text], n_results=limit, where=where)
        documents = result.get("documents", [[]])[0]
        metadatas = result.get("metadatas", [[]])[0]
        distances = result.get("distances", [[]])[0]
        return [
            {"document": doc, "metadata": meta or {}, "distance": distance}
            for doc, meta, distance in zip(documents, metadatas, distances, strict=False)
        ]


memory_store = MemoryStore()


def fallback_topic_context(db: Session, topic_id: int, limit: int = 6) -> list[dict[str, Any]]:
    notes = db.query(Note).filter(Note.topic_id == topic_id).order_by(Note.updated_at.desc()).limit(limit).all()
    links = db.query(Link).filter(Link.topic_id == topic_id).order_by(Link.created_at.desc()).limit(2).all()
    items: list[dict[str, Any]] = []
    for note in notes:
        items.append(
            {
                "document": f"{note.title}\n{note.body}\n{note.source}",
                "metadata": {"kind": "note", "record_id": note.id, "topic_id": note.topic_id},
            }
        )
    for link in links:
        items.append(
            {
                "document": f"{link.title}\n{link.summary}\n{link.extracted_text}\n{link.url}",
                "metadata": {"kind": "link", "record_id": link.id, "topic_id": link.topic_id},
            }
        )
    return items[:limit]
