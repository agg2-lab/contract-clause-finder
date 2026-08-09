async function handle(response) {
  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    try {
      const body = await response.json();
      if (body.error) message = body.error;
    } catch {
      // keep the generic message
    }
    throw new Error(message);
  }
  if (response.status === 204) return null;
  return response.json();
}

export function fetchClauseTypes() {
  return fetch("/api/clause-types").then(handle);
}

export function fetchDocuments() {
  return fetch("/api/documents").then(handle);
}

export function fetchDocument(id) {
  return fetch(`/api/documents/${id}`).then(handle);
}

export function deleteDocument(id) {
  return fetch(`/api/documents/${id}`, { method: "DELETE" }).then(handle);
}

export function uploadDocument(file) {
  const form = new FormData();
  form.append("file", file);
  return fetch("/api/documents", { method: "POST", body: form }).then(handle);
}

export function searchClauses({ type, q, minConfidence }) {
  const params = new URLSearchParams();
  if (type) params.set("type", type);
  if (q) params.set("q", q);
  if (minConfidence) params.set("min_confidence", minConfidence);
  return fetch(`/api/search?${params}`).then(handle);
}
