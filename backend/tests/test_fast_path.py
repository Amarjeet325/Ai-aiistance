import io
from app.models.document import Document
from app.utils.hasher import compute_file_sha256

def test_fast_path_optimization(client, auth_headers, test_user, db_session):
    content = b"This is confidential Mobiloitte enterprise specification data for test."
    filename = "enterprise_spec.txt"
    file_stream = io.BytesIO(content)
    file_hash = compute_file_sha256(file_stream)
    file_size = len(content)

    # 1. Pre-populate a completed document in DB
    existing_doc = Document(
        id="doc-test-12345",
        user_id=test_user.id,
        filename=filename,
        file_hash=file_hash,
        file_size=file_size,
        pinecone_namespace=f"{test_user.id}/doc-test-12345",
        total_chunks=3,
        status="completed"
    )
    db_session.add(existing_doc)
    db_session.commit()

    # 2. Upload the identical file via POST /documents/upload
    files = {"file": (filename, io.BytesIO(content), "text/plain")}
    response = client.post("/documents/upload", files=files, headers=auth_headers)

    assert response.status_code == 201
    data = response.json()
    assert data["fast_path"] is True
    assert "already processed" in data["message"].lower()
    assert data["document"]["pinecone_namespace"] == existing_doc.pinecone_namespace
    assert data["document"]["fast_path_used"] is True
