import uuid
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional, AsyncGenerator
from sqlalchemy.orm import Session
from app.models.document import Document
from app.models.document_chunk import DocumentChunk
from app.models.conversation import Conversation
from app.models.message import Message
from app.services.gemini_service import gemini_service
from app.services.pinecone_service import pinecone_service
from app.services.document_processor import document_processor
from app.config.settings import settings
from app.utils.logger import logger

class RAGService:
    @staticmethod
    def process_and_index_document(
        db: Session,
        document_id: str,
        file_path: str
    ):
        """
        Full Document Pipeline:
        Extract -> Clean -> Chunk -> Generate Embeddings -> Store in Pinecone -> Save Metadata in PostgreSQL
        """
        doc = db.query(Document).filter(Document.id == document_id).first()
        if not doc:
            logger.error(f"Document {document_id} not found for indexing.")
            return

        try:
            doc.status = "processing"
            db.commit()

            # 1. Extract, Clean, Chunk
            chunks_data = document_processor.process_file(file_path)
            doc.total_chunks = len(chunks_data)
            db.commit()

            if not chunks_data:
                doc.status = "failed"
                db.commit()
                return

            # 2. Generate Gemini Embeddings
            texts_to_embed = [c["text"] for c in chunks_data]
            embeddings = gemini_service.generate_embeddings(texts_to_embed)

            # 3. Store in Pinecone and PostgreSQL chunks
            vectors_to_upsert = []
            db_chunks = []

            for i, chunk in enumerate(chunks_data):
                chunk_id = str(uuid.uuid4())
                vector = embeddings[i]

                # Pinecone Metadata exactly as specified in requirements:
                # document_id, chunk_id, filename, page_number, user_id, created_at
                meta = {
                    "document_id": doc.id,
                    "chunk_id": chunk_id,
                    "filename": doc.filename,
                    "page_number": chunk["page_number"],
                    "user_id": doc.user_id,
                    "created_at": doc.created_at.isoformat(),
                    "text": chunk["text"]
                }

                vectors_to_upsert.append({
                    "id": chunk_id,
                    "values": vector,
                    "metadata": meta
                })

                db_chunk = DocumentChunk(
                    id=chunk_id,
                    document_id=doc.id,
                    chunk_index=chunk["chunk_index"],
                    chunk_text=chunk["text"],
                    page_number=chunk["page_number"],
                    chunk_metadata=meta
                )
                db_chunks.append(db_chunk)

            # Upsert into Pinecone under namespace user_id/document_id
            pinecone_service.upsert_vectors(
                namespace=doc.pinecone_namespace,
                vectors=vectors_to_upsert
            )

            # Save chunks into PostgreSQL
            db.bulk_save_objects(db_chunks)
            doc.status = "completed"
            db.commit()
            logger.info(f"Successfully indexed document {doc.filename} with {len(db_chunks)} chunks.")

        except Exception as e:
            logger.error(f"Error indexing document {document_id}: {e}", exc_info=True)
            doc.status = "failed"
            db.commit()

    @staticmethod
    def retrieve_context(
        user_id: str,
        query: str,
        top_k: int = 4,
        document_id: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        RAG Retrieval Step:
        Generate question embedding -> Query Pinecone -> Return top K chunks
        """
        # 1. Generate Question Embedding
        query_embeddings = gemini_service.generate_embeddings([query])
        if not query_embeddings:
            return []
        query_vector = query_embeddings[0]

        # 2. Namespace or User Filter
        namespace = None
        filter_dict = {"user_id": user_id}
        if document_id:
            namespace = pinecone_service.format_namespace(user_id, document_id)

        # 3. Top-K search
        matches = pinecone_service.query_vectors(
            query_vector=query_vector,
            namespace=namespace,
            top_k=top_k,
            filter_dict=filter_dict if not namespace else None
        )
        return matches

    @staticmethod
    async def execute_rag_pipeline(
        db: Session,
        user_id: str,
        question: str,
        conversation_id: Optional[str] = None,
        quick_intent: Optional[str] = None
    ) -> AsyncGenerator[str, None]:
        """
        Full RAG Pipeline with streaming response:
        User Question -> Conversation Memory -> Question Embedding -> Pinecone Search ->
        Top K Retrieval -> Context Builder -> Prompt Builder -> Gemini -> Streaming Response
        """
        # 1. Conversation Memory & History
        history = []
        if conversation_id:
            past_messages = db.query(Message).filter(
                Message.conversation_id == conversation_id
            ).order_by(Message.created_at.desc()).limit(6).all()
            # Reverse to chronological order
            for m in reversed(past_messages):
                history.append({"role": m.role, "content": m.content})

        # 2. Retrieve Context from Pinecone
        matches = []
        context_chunks = []
        if not quick_intent:
            matches = RAGService.retrieve_context(user_id=user_id, query=question, top_k=settings.TOP_K_RETRIEVAL)
            for m in matches:
                text = m.get("metadata", {}).get("text")
                if text:
                    filename = m.get("metadata", {}).get("filename", "Doc")
                    page = m.get("metadata", {}).get("page_number", 1)
                    context_chunks.append(f"[{filename} - Page {page}]:\n{text}")

        # 3. Stream from Gemini
        full_assistant_reply = []
        async for chunk_json in gemini_service.stream_chat_response(
            prompt=question,
            context_chunks=context_chunks,
            conversation_history=history,
            quick_intent=quick_intent
        ):
            yield chunk_json

rag_service = RAGService()
