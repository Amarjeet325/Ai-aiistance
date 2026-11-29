def test_chat_stream_and_conversation_creation(client, auth_headers):
    payload = {
        "message": "What is Mobiloitte AI?",
        "stream": True
    }
    response = client.post("/chat", json=payload, headers=auth_headers)
    assert response.status_code == 200
    assert "text/event-stream" in response.headers["content-type"]
    content = response.text
    assert "data:" in content
    assert "conversation_id" in content

def test_get_conversations_history(client, auth_headers):
    # Trigger message
    client.post("/chat", json={"message": "First conversation message"}, headers=auth_headers)

    response = client.get("/chat/history", headers=auth_headers)
    assert response.status_code == 200
    conversations = response.json()
    assert len(conversations) >= 1
    assert conversations[0]["title"] is not None

def test_pin_and_rename_conversation(client, auth_headers, db_session, test_user):
    from app.models.conversation import Conversation
    conv = Conversation(user_id=test_user.id, title="Original Title", is_pinned=False)
    db_session.add(conv)
    db_session.commit()

    # Rename and Pin
    response = client.patch(
        f"/chat/{conv.id}",
        json={"title": "Updated Enterprise Architecture", "is_pinned": True},
        headers=auth_headers
    )
    assert response.status_code == 200
    data = response.json()
    assert data["title"] == "Updated Enterprise Architecture"
    assert data["is_pinned"] is True
