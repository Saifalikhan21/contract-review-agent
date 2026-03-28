import logging
from typing import List

import chromadb

logger = logging.getLogger(__name__)

_COLLECTION_NAME = "contract_clauses"


class ContractVectorStore:
    def __init__(self, persist_dir: str) -> None:
        self._client = chromadb.PersistentClient(path=persist_dir)
        self._collection = self._client.get_or_create_collection(
            name=_COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"},
        )
        logger.info("VectorStore ready — collection '%s'", _COLLECTION_NAME)

    def add_chunks(self, contract_id: str, chunks: List[str]) -> None:
        """Embed and store chunks with contract metadata."""
        if not chunks:
            return

        ids = [f"{contract_id}_{i}" for i in range(len(chunks))]
        metadatas = [
            {"contract_id": contract_id, "chunk_index": i, "char_count": len(chunk)}
            for i, chunk in enumerate(chunks)
        ]
        self._collection.upsert(documents=chunks, ids=ids, metadatas=metadatas)
        logger.info("Stored %d chunks for contract %s", len(chunks), contract_id)

    def search(self, query: str, contract_id: str, n_results: int = 5) -> List[str]:
        """Retrieve relevant chunks filtered by contract_id."""
        results = self._collection.query(
            query_texts=[query],
            n_results=n_results,
            where={"contract_id": contract_id},
        )
        docs = results.get("documents", [[]])[0]
        return docs

    def delete_contract(self, contract_id: str) -> None:
        """Remove all chunks for a given contract."""
        results = self._collection.get(where={"contract_id": contract_id})
        ids = results.get("ids", [])
        if ids:
            self._collection.delete(ids=ids)
            logger.info("Deleted %d chunks for contract %s", len(ids), contract_id)
