from fastapi.testclient import TestClient

from app.main import app
from app.services.document_processor import _chunk_pages

client = TestClient(app)


def test_health():
    assert client.get("/health").json() == {"status": "ok"}


def test_upload_rejects_non_pdf():
    r = client.post("/api/upload", files={"file": ("notes.txt", b"hello", "text/plain")})
    assert r.status_code == 400


def test_chat_rejects_bad_memory_mode():
    r = client.post(
        "/api/chat",
        json={"session_id": "s1", "message": "hi", "memory_mode": "bogus"},
    )
    assert r.status_code == 400


def test_trim_leading_tool_msgs():
    from app.services.agent import _trim_leading_tool_msgs

    msgs = [
        {"role": "tool", "content": "orphan"},
        {"role": "user", "content": "q"},
        {"role": "tool", "content": "ok after assistant"},
    ]
    assert _trim_leading_tool_msgs(msgs)[0]["role"] == "user"
    assert len(_trim_leading_tool_msgs(msgs)) == 2


def test_chunking_overlaps_and_keeps_pages():
    chunks = _chunk_pages([(1, "a" * 2500), (2, "short page")])
    assert all(c["page"] in (1, 2) for c in chunks)
    assert len([c for c in chunks if c["page"] == 1]) >= 3
    assert chunks[-1]["text"] == "short page"
