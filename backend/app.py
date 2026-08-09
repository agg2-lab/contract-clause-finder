"""Contract Clause Finder API.

Endpoints:
  GET  /api/health                     liveness check
  GET  /api/clause-types               known categories + counts in the DB
  POST /api/documents                  upload a .pdf/.txt contract (multipart "file")
  GET  /api/documents                  list uploaded documents
  GET  /api/documents/<id>             one document with all its clauses
  DELETE /api/documents/<id>           remove a document
  GET  /api/search?type=&q=&min_confidence=   search classified clauses
"""

from flask import Flask, jsonify, request
from flask_cors import CORS
from sqlalchemy import select

from classifier import OTHER_LABEL, classify_many, get_model, load_seed_data
from extract import UnsupportedFileType, extract_text
from models import Clause, Document, SessionLocal, clause_type_counts, init_db
from segmenter import segment

MAX_UPLOAD_BYTES = 16 * 1024 * 1024


def create_app() -> Flask:
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = MAX_UPLOAD_BYTES
    CORS(app)
    init_db()
    get_model()  # train/load once at startup rather than on first request

    @app.get("/api/health")
    def health():
        return {"status": "ok"}

    @app.get("/api/clause-types")
    def clause_types():
        _, labels = load_seed_data()
        known = sorted(set(labels)) + [OTHER_LABEL]
        with SessionLocal() as session:
            counts = clause_type_counts(session)
        return jsonify(
            [
                {"type": label, "count": counts.get(label, 0)}
                for label in known
            ]
        )

    @app.post("/api/documents")
    def upload_document():
        file = request.files.get("file")
        if file is None or not file.filename:
            return jsonify({"error": "Attach a contract as the 'file' field"}), 400

        try:
            text = extract_text(file.filename, file.read())
        except UnsupportedFileType as exc:
            return jsonify({"error": str(exc)}), 415

        clause_texts = segment(text)
        if not clause_texts:
            return jsonify({"error": "No text could be extracted"}), 422

        classified = classify_many(clause_texts)

        with SessionLocal() as session:
            document = Document(filename=file.filename)
            for position, (clause_text, (label, confidence)) in enumerate(
                zip(clause_texts, classified)
            ):
                document.clauses.append(
                    Clause(
                        position=position,
                        text=clause_text,
                        clause_type=label,
                        confidence=confidence,
                    )
                )
            session.add(document)
            session.commit()
            payload = document.to_dict()

        return jsonify(payload), 201

    @app.get("/api/documents")
    def list_documents():
        with SessionLocal() as session:
            documents = session.scalars(
                select(Document).order_by(Document.uploaded_at.desc())
            ).all()
            return jsonify([d.to_dict() for d in documents])

    @app.get("/api/documents/<int:document_id>")
    def get_document(document_id: int):
        with SessionLocal() as session:
            document = session.get(Document, document_id)
            if document is None:
                return jsonify({"error": "Document not found"}), 404
            payload = document.to_dict()
            payload["clauses"] = [c.to_dict() for c in document.clauses]
            return jsonify(payload)

    @app.delete("/api/documents/<int:document_id>")
    def delete_document(document_id: int):
        with SessionLocal() as session:
            document = session.get(Document, document_id)
            if document is None:
                return jsonify({"error": "Document not found"}), 404
            session.delete(document)
            session.commit()
        return "", 204

    @app.get("/api/search")
    def search():
        clause_type = request.args.get("type", "").strip()
        query = request.args.get("q", "").strip()
        try:
            min_confidence = float(request.args.get("min_confidence", 0))
        except ValueError:
            return jsonify({"error": "min_confidence must be a number"}), 400

        stmt = select(Clause).join(Document)
        if clause_type:
            stmt = stmt.where(Clause.clause_type == clause_type)
        if query:
            stmt = stmt.where(Clause.text.ilike(f"%{query}%"))
        if min_confidence:
            stmt = stmt.where(Clause.confidence >= min_confidence)
        stmt = stmt.order_by(Clause.confidence.desc()).limit(200)

        with SessionLocal() as session:
            clauses = session.scalars(stmt).all()
            return jsonify([c.to_dict() for c in clauses])

    return app


if __name__ == "__main__":
    create_app().run(debug=True, port=5000)
