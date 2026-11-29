import math
from typing import List, Dict, Any, Optional
from app.config.settings import settings
from app.utils.logger import logger

class PineconeService:
    def __init__(self):
        self.api_key = settings.PINECONE_API_KEY
        self.index_name = settings.PINECONE_INDEX
        self.pc = None
        self.index = None
        # In-memory vector store for offline/standalone execution
        self._local_store: Dict[str, List[Dict[str, Any]]] = {}
        self._init_pinecone()

    def _init_pinecone(self):
        if self.api_key and self.api_key != "your_pinecone_api_key_here":
            try:
                from pinecone import Pinecone, ServerlessSpec
                self.pc = Pinecone(api_key=self.api_key)
                
                # Check existing indexes or connect
                existing_indexes = [idx.name for idx in self.pc.list_indexes()]
                if self.index_name not in existing_indexes:
                    try:
                        logger.info(f"Creating Pinecone index: {self.index_name}")
                        self.pc.create_index(
                            name=self.index_name,
                            dimension=768,
                            metric="cosine",
                            spec=ServerlessSpec(cloud="aws", region="us-east-1")
                        )
                    except Exception as e:
                        logger.warning(f"Could not auto-create index: {e}")

                self.index = self.pc.Index(self.index_name)
                logger.info(f"Connected to Pinecone index: {self.index_name}")
            except Exception as e:
                logger.warning(f"Could not connect to Pinecone: {e}. Using resilient local vector store.")

    def format_namespace(self, user_id: str, document_id: str) -> str:
        """Namespace format: user_id/document_id"""
        return f"{user_id}/{document_id}"

    def upsert_vectors(
        self,
        namespace: str,
        vectors: List[Dict[str, Any]]
    ) -> bool:
        """
        Upserts vectors into Pinecone under specified namespace.
        Each vector item:
        {
            "id": "chunk_uuid",
            "values": [0.1, 0.2, ...],
            "metadata": {
                "document_id": "...",
                "chunk_id": "...",
                "filename": "...",
                "page_number": 1,
                "user_id": "...",
                "created_at": "...",
                "text": "..."
            }
        }
        """
        if not vectors:
            return True

        if self.index:
            try:
                # Batch upsert in chunks of 100
                batch_size = 100
                for i in range(0, len(vectors), batch_size):
                    batch = vectors[i:i + batch_size]
                    self.index.upsert(vectors=batch, namespace=namespace)
                logger.info(f"Upserted {len(vectors)} vectors into Pinecone namespace: {namespace}")
                return True
            except Exception as e:
                logger.error(f"Pinecone upsert failed: {e}. Storing in local fallback.")

        # Local fallback store
        if namespace not in self._local_store:
            self._local_store[namespace] = []
        self._local_store[namespace].extend(vectors)
        logger.info(f"Stored {len(vectors)} vectors in local vector store for namespace: {namespace}")
        return True

    def query_vectors(
        self,
        query_vector: List[float],
        namespace: Optional[str] = None,
        top_k: int = 4,
        filter_dict: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        Performs Top-K vector similarity search.
        Returns list of matching items with score and metadata.
        """
        if self.index:
            try:
                kwargs = {
                    "vector": query_vector,
                    "top_k": top_k,
                    "include_metadata": True,
                }
                if namespace:
                    kwargs["namespace"] = namespace
                if filter_dict:
                    kwargs["filter"] = filter_dict

                result = self.index.query(**kwargs)
                matches = []
                for match in result.matches:
                    matches.append({
                        "id": match.id,
                        "score": match.score,
                        "metadata": match.metadata or {}
                    })
                return matches
            except Exception as e:
                logger.error(f"Pinecone query failed: {e}. Querying local vector store.")

        # Local cosine similarity search
        candidates = []
        namespaces_to_search = [namespace] if namespace else list(self._local_store.keys())

        for ns in namespaces_to_search:
            for item in self._local_store.get(ns, []):
                # Filter check
                if filter_dict:
                    item_meta = item.get("metadata", {})
                    match_filter = all(item_meta.get(k) == v for k, v in filter_dict.items())
                    if not match_filter:
                        continue

                # Cosine similarity
                score = self._cosine_similarity(query_vector, item.get("values", []))
                candidates.append({
                    "id": item["id"],
                    "score": score,
                    "metadata": item.get("metadata", {})
                })

        # Sort descending by score
        candidates.sort(key=lambda x: x["score"], reverse=True)
        return candidates[:top_k]

    def delete_namespace(self, namespace: str) -> bool:
        """Deletes all vectors under a namespace."""
        if self.index:
            try:
                self.index.delete(delete_all=True, namespace=namespace)
                logger.info(f"Deleted Pinecone namespace: {namespace}")
            except Exception as e:
                logger.error(f"Error deleting Pinecone namespace: {e}")

        if namespace in self._local_store:
            del self._local_store[namespace]
        return True

    @staticmethod
    def _cosine_similarity(vec_a: List[float], vec_b: List[float]) -> float:
        if not vec_a or not vec_b or len(vec_a) != len(vec_b):
            return 0.0
        dot = sum(a * b for a, b in zip(vec_a, vec_b))
        norm_a = math.sqrt(sum(a * a for a in vec_a))
        norm_b = math.sqrt(sum(b * b for b in vec_b))
        if norm_a == 0.0 or norm_b == 0.0:
            return 0.0
        return dot / (norm_a * norm_b)

pinecone_service = PineconeService()
