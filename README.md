# Enterprise AI Chatbot (`Ai-aiistance`)

An enterprise-grade AI assistant and Retrieval-Augmented Generation (RAG) platform built with **Next.js 16** and **FastAPI**, powered by **Google Gemini 2.5 Flash**, **Pinecone**, and **PostgreSQL (Neon)** with local SQLite fallback.

---

## Features

- **Fast Path & RAG Pipeline**: Combines instant intent/quick-action handling (`fast_path_service`) with semantic document retrieval via Pinecone (`gemini-embedding-001`) and Gemini 2.5 Flash generation.
- **Document Ingestion**: Upload and chunk `.pdf`, `.docx`, and `.txt` files (up to 50 MB) using PyMuPDF and `python-docx`, with local storage or optional AWS S3 support.
- **Modern Chat UI**: Built with Next.js 16, React 19, Tailwind CSS v4, and Framer Motion—featuring streaming responses, syntax-highlighted Markdown (`react-markdown`, `remark-gfm`, `react-syntax-highlighter`), conversation export, and quick actions (*Book Meeting*, *Our Services*, *Career Opportunities*, *Talk to Human*).
- **Voice Support**: Integrated voice input, audio pulse visualization, and text-to-speech playback components.
- **Enterprise Security**: JWT authentication (`bcrypt` + `PyJWT`), rate limiting (`60` req/min default), security headers middleware, and audit logging.
- **Versioned REST API**: Endpoints mounted at both root and `/api/v1` for `health`, `auth`, `chat`, `documents`, and `search`.

---

## Tech Stack

| Layer | Technologies |
| :--- | :--- |
| **Frontend** | Next.js 16.4, React 19.3, Tailwind CSS v4, Framer Motion, Axios, Lucide React |
| **Backend** | FastAPI, Uvicorn, SQLAlchemy 2.0, Alembic, Pydantic v2 |
| **AI & Vector DB** | Google GenAI (`gemini-2.5-flash`, `gemini-embedding-001`), Pinecone |
| **Database & Storage** | PostgreSQL (Neon) / SQLite, Local Disk / AWS S3 (`boto3`) |
| **DevOps & Testing** | Docker (multi-stage builds), Pytest, ESLint |

---

## Project Structure

```text
.
├── backend/
│   ├── alembic/              # Database migrations
│   ├── app/
│   │   ├── api/              # Route handlers (auth, chat, documents, health, search)
│   │   ├── config/           # Pydantic settings
│   │   ├── core/             # Dependencies & custom exceptions
│   │   ├── database/         # SQLAlchemy base & session
│   │   ├── middleware/       # Error handler, rate limiter, security headers
│   │   ├── models/           # ORM models (User, Conversation, Message, Document, AuditLog)
│   │   ├── schemas/          # Pydantic request/response schemas
│   │   ├── services/         # Gemini, Pinecone, RAG, Fast Path, Storage, Auth
│   │   ├── utils/            # Hashing, logging, sanitization, security
│   │   └── main.py           # FastAPI application entrypoint
│   ├── tests/                # Pytest suite (auth, chat, fast path)
│   ├── .env.example          # Environment variable template
│   ├── Dockerfile            # Multi-stage FastAPI production image
│   ├── requirements.txt      # Python dependencies
│   └── seed.py               # Database seeding script
└── frontend/
    ├── app/                  # Next.js App Router pages & layouts
    ├── components/           # Chat, Markdown, and Voice UI components
    ├── hooks/                # Custom React hooks
    ├── lib/                  # Shared frontend utilities
    ├── services/             # Axios API client & service modules
    ├── utils/                # Constants & formatters
    ├── Dockerfile            # Multi-stage Next.js standalone image
    └── package.json          # Node.js dependencies
```

---

## Getting Started

### Prerequisites

- **Python** 3.12+
- **Node.js** 20+
- **Google Gemini API Key**
- **Pinecone API Key & Index** (default index name: `enterprise-knowledge-base`)
- **PostgreSQL** (e.g., Neon) or use the built-in SQLite fallback for local development

---

### 1. Backend Setup

```bash
cd backend

# Create and activate a virtual environment
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
# source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Configure environment variables
cp .env.example .env
```

Update `backend/.env` with your credentials:

```env
DATABASE_URL=sqlite:///./enterprise_chatbot.db
GEMINI_API_KEY=your_gemini_api_key_here
GEMINI_MODEL=gemini-2.5-flash
GEMINI_EMBEDDING_MODEL=gemini-embedding-001
PINECONE_API_KEY=your_pinecone_api_key_here
PINECONE_INDEX=enterprise-knowledge-base
JWT_SECRET=your-32-byte-secret-key
RATE_LIMIT_PER_MINUTE=60
UPLOAD_DIR=./uploads
USE_S3=false
```

Run the backend server:

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

- API Base URL: `http://localhost:8000`
- Interactive Docs (Swagger): `http://localhost:8000/docs`
- Health Check: `http://localhost:8000/health`

> **Default Demo Account**: On startup, the backend seeds a demo admin user (`demo@mobiloitte.com` / `DemoPass123!`) if it does not already exist. Change or disable this in production.

---

### 2. Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Run development server
npm run dev
```

Optionally, create `frontend/.env.local` if your backend is running on a non-default URL:

```env
NEXT_PUBLIC_API_URL=http://localhost:8000
```

- Frontend URL: `http://localhost:3000`

---

## Running with Docker

Both services include production-ready multi-stage `Dockerfile`s:

```bash
# Build & run backend
cd backend
docker build -t ai-assistance-backend .
docker run -p 8000:8000 --env-file .env ai-assistance-backend

# Build & run frontend
cd ../frontend
docker build -t ai-assistance-frontend .
docker run -p 3000:3000 -e NEXT_PUBLIC_API_URL=http://localhost:8000 ai-assistance-frontend
```

---

## Running Tests

From the `backend/` directory:

```bash
pytest
```

---

## License

This project is open source. Add a `LICENSE` file to specify your preferred license (e.g., MIT).
