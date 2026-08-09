import io

import pytest

from app import create_app

SAMPLE_CONTRACT = b"""CONSULTING AGREEMENT

1. Term. This Agreement may be terminated by either party upon thirty (30)
days' prior written notice, or immediately upon a material breach that
remains uncured for fifteen (15) days after notice.

2. Confidentiality. Each party shall hold the other party's Confidential
Information in strict confidence and shall not disclose it to any third
party without prior written consent of the disclosing party.

3. Indemnification. Consultant shall indemnify, defend, and hold harmless
Client from any third-party claims arising out of Consultant's negligence,
including reasonable attorneys' fees and costs of defense.

4. Governing Law. This Agreement shall be governed by the laws of the State
of New Jersey, without regard to its conflict of laws principles.
"""


@pytest.fixture()
def client():
    app = create_app()
    app.testing = True
    with app.test_client() as client:
        yield client


def upload_sample(client, filename="consulting.txt"):
    return client.post(
        "/api/documents",
        data={"file": (io.BytesIO(SAMPLE_CONTRACT), filename)},
        content_type="multipart/form-data",
    )


def test_health(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.get_json() == {"status": "ok"}


def test_upload_classifies_clauses(client):
    response = upload_sample(client)
    assert response.status_code == 201
    body = response.get_json()
    assert body["filename"] == "consulting.txt"
    assert body["clause_count"] >= 4


def test_upload_requires_a_file(client):
    response = client.post("/api/documents", data={})
    assert response.status_code == 400


def test_upload_rejects_unsupported_types(client):
    response = client.post(
        "/api/documents",
        data={"file": (io.BytesIO(b"hello"), "contract.docx")},
        content_type="multipart/form-data",
    )
    assert response.status_code == 415


def test_document_detail_includes_clauses(client):
    document_id = upload_sample(client).get_json()["id"]
    response = client.get(f"/api/documents/{document_id}")
    assert response.status_code == 200
    clauses = response.get_json()["clauses"]
    types = {c["clause_type"] for c in clauses}
    assert "indemnification" in types
    assert "governing_law" in types
    for clause in clauses:
        assert 0.0 <= clause["confidence"] <= 1.0


def test_search_by_clause_type(client):
    upload_sample(client, "search-target.txt")
    response = client.get("/api/search?type=indemnification")
    assert response.status_code == 200
    results = response.get_json()
    assert results, "expected at least one indemnification clause"
    assert all(r["clause_type"] == "indemnification" for r in results)


def test_search_with_text_query(client):
    upload_sample(client, "query-target.txt")
    response = client.get("/api/search?q=attorneys")
    results = response.get_json()
    assert results
    assert all("attorneys" in r["text"].lower() for r in results)


def test_search_validates_min_confidence(client):
    response = client.get("/api/search?min_confidence=abc")
    assert response.status_code == 400


def test_document_missing_returns_404(client):
    assert client.get("/api/documents/999999").status_code == 404


def test_delete_document(client):
    document_id = upload_sample(client, "to-delete.txt").get_json()["id"]
    assert client.delete(f"/api/documents/{document_id}").status_code == 204
    assert client.get(f"/api/documents/{document_id}").status_code == 404


def test_clause_types_lists_categories(client):
    response = client.get("/api/clause-types")
    assert response.status_code == 200
    types = {entry["type"] for entry in response.get_json()}
    assert {"indemnification", "termination", "non_compete", "other"} <= types
