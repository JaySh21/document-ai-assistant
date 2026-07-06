"""Tests for POST /upload."""


def test_upload_valid_txt_file(client, sample_txt_file):
    with open(sample_txt_file, "rb") as f:
        response = client.post(
            "/upload", files={"file": ("sample.txt", f, "text/plain")}
        )
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["pages"] == 1
    assert data["chunks"] >= 1


def test_upload_rejects_unsupported_extension(client, tmp_path):
    bad_file = tmp_path / "notes.docx"
    bad_file.write_text("hello world")
    with open(bad_file, "rb") as f:
        response = client.post(
            "/upload",
            files={"file": ("notes.docx", f, "application/octet-stream")},
        )
    assert response.status_code == 400
    assert "Unsupported file type" in response.json()["error"]


def test_upload_rejects_empty_file(client, tmp_path):
    empty_file = tmp_path / "empty.txt"
    empty_file.write_text("")
    with open(empty_file, "rb") as f:
        response = client.post(
            "/upload", files={"file": ("empty.txt", f, "text/plain")}
        )
    assert response.status_code == 400


def test_upload_no_file_provided(client):
    response = client.post("/upload")
    # FastAPI returns 422 when a required multipart field is missing entirely.
    assert response.status_code == 422
