import os
import sys
from datetime import datetime, timezone

# Add backend directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.database.session import SessionLocal, init_db
from app.models.user import User
from app.models.conversation import Conversation
from app.models.message import Message
from app.models.document import Document
from app.models.document_chunk import DocumentChunk
from app.utils.security import get_password_hash
from app.services.pinecone_service import pinecone_service
from app.utils.logger import logger

def seed_database():
    logger.info("Starting database seed process...")
    init_db()
    db = SessionLocal()

    try:
        # 1. Seed Demo User & Admin
        demo_user = db.query(User).filter(User.email == "demo@mobiloitte.com").first()
        if not demo_user:
            demo_user = User(
                name="Mobiloitte Enterprise User",
                email="demo@mobiloitte.com",
                password=get_password_hash("DemoPass123!"),
                role="admin",
                is_active=True
            )
            db.add(demo_user)
            db.commit()
            db.refresh(demo_user)
            logger.info("✓ Created Demo User: demo@mobiloitte.com / DemoPass123!")
        else:
            logger.info("Demo user already exists.")

        # 2. Seed Sample Conversations
        sample_conv = db.query(Conversation).filter(Conversation.user_id == demo_user.id).first()
        if not sample_conv:
            conv1 = Conversation(
                user_id=demo_user.id,
                title="Mobiloitte Enterprise AI Overview",
                is_pinned=True
            )
            db.add(conv1)
            db.commit()
            db.refresh(conv1)

            # Seed Messages
            msg1 = Message(
                conversation_id=conv1.id,
                role="user",
                content="What enterprise AI services does Mobiloitte offer?"
            )
            msg2 = Message(
                conversation_id=conv1.id,
                role="assistant",
                content=(
                    "### Mobiloitte Enterprise AI Capabilities\n\n"
                    "Mobiloitte delivers comprehensive Generative AI and cognitive engineering solutions:\n\n"
                    "- 🚀 **Retrieval-Augmented Generation (RAG)**: Enterprise knowledge base search using vector databases (Pinecone, Neon PostgreSQL).\n"
                    "- ⚡ **Fast Path Optimization**: Instant SHA256 document deduplication to drastically reduce embedding costs.\n"
                    "- 🤖 **Custom Autonomous Agents**: Multi-agent workflows with tool use and memory.\n"
                    "- 🔒 **Enterprise Guardrails**: Prompt injection defense, input sanitization, and OWASP compliance.\n\n"
                    "Feel free to ask about our integration frameworks or book a consultation!"
                )
            )
            db.add_all([msg1, msg2])

            conv2 = Conversation(
                user_id=demo_user.id,
                title="Cloud Architecture & Neon PostgreSQL",
                is_pinned=False
            )
            db.add(conv2)
            db.commit()
            logger.info("✓ Seeded sample conversations and messages.")

        # 3. Seed Sample Knowledge Base Document
        sample_doc = db.query(Document).filter(Document.user_id == demo_user.id).first()
        if not sample_doc:
            doc_id = "sample-enterprise-doc-001"
            doc_hash = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
            namespace = pinecone_service.format_namespace(demo_user.id, doc_id)

            doc = Document(
                id=doc_id,
                user_id=demo_user.id,
                filename="Mobiloitte_Enterprise_Services_Guide.pdf",
                file_hash=doc_hash,
                file_size=2048576,
                pinecone_namespace=namespace,
                total_chunks=2,
                status="completed"
            )
            db.add(doc)
            db.commit()

            chunk1 = DocumentChunk(
                id="chunk-001",
                document_id=doc.id,
                chunk_index=0,
                chunk_text="Mobiloitte is a global enterprise software and AI solutions company specializing in Gemini 2.5 Flash, Pinecone vector embeddings, Next.js 15, and secure cloud microservices.",
                page_number=1,
                chunk_metadata={"filename": doc.filename, "page": 1}
            )
            chunk2 = DocumentChunk(
                id="chunk-002",
                document_id=doc.id,
                chunk_index=1,
                chunk_text="Fast Path optimization leverages SHA256 checksums, filenames, and file sizes to reuse existing vector embeddings in Pinecone, cutting processing latency to milliseconds.",
                page_number=2,
                chunk_metadata={"filename": doc.filename, "page": 2}
            )
            db.add_all([chunk1, chunk2])
            db.commit()
            logger.info("✓ Seeded sample knowledge base document and chunks.")

        logger.info("🎉 Database seeding completed successfully!")

    except Exception as e:
        logger.error(f"Error seeding database: {e}", exc_info=True)
    finally:
        db.close()

if __name__ == "__main__":
    seed_database()
