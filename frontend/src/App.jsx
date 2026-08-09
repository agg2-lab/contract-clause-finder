import { useCallback, useEffect, useState } from "react";
import {
  deleteDocument,
  fetchClauseTypes,
  fetchDocuments,
  searchClauses,
  uploadDocument,
} from "./api.js";

const TYPE_LABELS = {
  indemnification: "Indemnification",
  termination: "Termination",
  non_compete: "Non-Compete",
  confidentiality: "Confidentiality",
  governing_law: "Governing Law",
  limitation_of_liability: "Limitation of Liability",
  force_majeure: "Force Majeure",
  assignment: "Assignment",
  other: "Other",
};

function typeLabel(type) {
  return TYPE_LABELS[type] ?? type;
}

function UploadPanel({ onUploaded }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [dragOver, setDragOver] = useState(false);

  const handleFiles = useCallback(
    async (files) => {
      const file = files?.[0];
      if (!file) return;
      setBusy(true);
      setError("");
      try {
        const doc = await uploadDocument(file);
        onUploaded(doc);
      } catch (err) {
        setError(err.message);
      } finally {
        setBusy(false);
      }
    },
    [onUploaded],
  );

  return (
    <div
      className={`upload-zone ${dragOver ? "drag-over" : ""}`}
      onDragOver={(e) => {
        e.preventDefault();
        setDragOver(true);
      }}
      onDragLeave={() => setDragOver(false)}
      onDrop={(e) => {
        e.preventDefault();
        setDragOver(false);
        handleFiles(e.dataTransfer.files);
      }}
    >
      <p>
        {busy
          ? "Analyzing contract…"
          : "Drop a contract here (.pdf or .txt), or"}
      </p>
      {!busy && (
        <label className="button">
          Choose file
          <input
            type="file"
            accept=".pdf,.txt"
            hidden
            onChange={(e) => handleFiles(e.target.files)}
          />
        </label>
      )}
      {error && <p className="error">{error}</p>}
    </div>
  );
}

function DocumentList({ documents, onDelete }) {
  if (documents.length === 0) {
    return <p className="muted">No contracts uploaded yet.</p>;
  }
  return (
    <ul className="doc-list">
      {documents.map((doc) => (
        <li key={doc.id}>
          <span className="doc-name">{doc.filename}</span>
          <span className="muted">{doc.clause_count} clauses</span>
          <button className="link danger" onClick={() => onDelete(doc.id)}>
            remove
          </button>
        </li>
      ))}
    </ul>
  );
}

function highlight(text, query) {
  if (!query) return text;
  const index = text.toLowerCase().indexOf(query.toLowerCase());
  if (index === -1) return text;
  return (
    <>
      {text.slice(0, index)}
      <mark>{text.slice(index, index + query.length)}</mark>
      {text.slice(index + query.length)}
    </>
  );
}

function ResultCard({ clause, query }) {
  return (
    <article className="result">
      <header>
        <span className={`badge badge-${clause.clause_type}`}>
          {typeLabel(clause.clause_type)}
        </span>
        <span className="muted">
          {clause.document_filename} · clause {clause.position + 1} ·{" "}
          {(clause.confidence * 100).toFixed(0)}% confidence
        </span>
      </header>
      <p>{highlight(clause.text, query)}</p>
    </article>
  );
}

export default function App() {
  const [clauseTypes, setClauseTypes] = useState([]);
  const [documents, setDocuments] = useState([]);
  const [selectedType, setSelectedType] = useState("");
  const [query, setQuery] = useState("");
  const [results, setResults] = useState(null);
  const [searching, setSearching] = useState(false);
  const [error, setError] = useState("");

  const refresh = useCallback(async () => {
    const [types, docs] = await Promise.all([
      fetchClauseTypes(),
      fetchDocuments(),
    ]);
    setClauseTypes(types);
    setDocuments(docs);
  }, []);

  useEffect(() => {
    refresh().catch((err) => setError(err.message));
  }, [refresh]);

  const runSearch = useCallback(async () => {
    setSearching(true);
    setError("");
    try {
      const found = await searchClauses({ type: selectedType, q: query });
      setResults(found);
    } catch (err) {
      setError(err.message);
    } finally {
      setSearching(false);
    }
  }, [selectedType, query]);

  return (
    <div className="layout">
      <header className="masthead">
        <h1>Contract Clause Finder</h1>
        <p className="muted">
          Upload contracts, then search them by clause type — indemnification,
          termination, non-compete, and more.
        </p>
      </header>

      <section className="panel">
        <h2>Contracts</h2>
        <UploadPanel
          onUploaded={() => refresh().catch((err) => setError(err.message))}
        />
        <DocumentList
          documents={documents}
          onDelete={(id) =>
            deleteDocument(id)
              .then(refresh)
              .catch((err) => setError(err.message))
          }
        />
      </section>

      <section className="panel">
        <h2>Search clauses</h2>
        <form
          className="search-bar"
          onSubmit={(e) => {
            e.preventDefault();
            runSearch();
          }}
        >
          <select
            value={selectedType}
            onChange={(e) => setSelectedType(e.target.value)}
          >
            <option value="">All clause types</option>
            {clauseTypes.map((entry) => (
              <option key={entry.type} value={entry.type}>
                {typeLabel(entry.type)}
                {entry.count ? ` (${entry.count})` : ""}
              </option>
            ))}
          </select>
          <input
            type="search"
            placeholder="Optional text filter, e.g. attorneys' fees"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />
          <button className="button" type="submit" disabled={searching}>
            {searching ? "Searching…" : "Search"}
          </button>
        </form>

        {error && <p className="error">{error}</p>}

        {results !== null && (
          <>
            <p className="muted">
              {results.length} result{results.length === 1 ? "" : "s"}
            </p>
            {results.map((clause) => (
              <ResultCard key={clause.id} clause={clause} query={query} />
            ))}
          </>
        )}
      </section>
    </div>
  );
}
