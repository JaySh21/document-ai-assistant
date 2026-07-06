"""Tests for POST /chat and /chat/sync.

Note: these tests do not require a real GEMINI_API_KEY to validate the
document-not-uploaded guard rail, but generation tests are skipped if no
key is configured (they would otherwise fail purely on missing credentials
in CI).
"""

import os

import pytest


def test_chat_without_uploaded_document_returns_400(client):
    response = client.post("/chat/sync", json={"question": "What is this about?"})
    assert response.status_code == 400
    assert "No document" in response.json()["error"]


def test_chat_rejects_empty_question(client):
    response = client.post("/chat/sync", json={"question": ""})
    assert response.status_code == 422


@pytest.mark.skipif(
    not os.getenv("GEMINI_API_KEY"),
    reason="GEMINI_API_KEY not set; skipping live generation test.",
)
def test_chat_sync_after_upload(client, sample_txt_file):
    with open(sample_txt_file, "rb") as f:
        client.post("/upload", files={"file": ("sample.txt", f, "text/plain")})

    response = client.post(
        "/chat/sync", json={"question": "What generates power from moving air?"}
    )
    assert response.status_code == 200
    data = response.json()
    assert "answer" in data
    assert isinstance(data["sources"], list)
