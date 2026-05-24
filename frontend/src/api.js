/**
 * API Client — Electoral Knowledge Management System
 *
 * Strictly follows the backend API contracts defined in schemas.py.
 * All endpoints are proxied through Vite's dev server.
 */

const API_BASE = '/api/v1';

/**
 * Semantic hybrid search.
 *
 * POST /api/v1/search
 * @param {Object} params
 * @param {string} params.query - Search query (Arabic or English)
 * @param {number} [params.top_k=5] - Number of results
 * @param {number} [params.alpha=0.7] - Dense vs sparse weight
 * @param {string|null} [params.language_filter] - Language code filter
 * @param {string|null} [params.source_filter] - Source file filter
 * @returns {Promise<{query: string, total_results: number, results: Array}>}
 */
export async function searchDocuments({
  query,
  top_k = 5,
  alpha = 0.7,
  language_filter = null,
  source_filter = null,
}) {
  const response = await fetch(`${API_BASE}/search`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      query,
      top_k,
      alpha,
      language_filter,
      source_filter,
    }),
  });

  if (!response.ok) {
    const error = await response.json().catch(() => ({}));
    throw new Error(error.detail || `Search failed (${response.status})`);
  }

  return response.json();
}

/**
 * Grounded RAG chat (non-streaming).
 *
 * POST /api/v1/chat
 * @param {Object} params
 * @param {string} params.query - User question
 * @param {number} [params.top_k=7] - Context chunks to retrieve
 * @param {Array} [params.history=[]] - Conversation history
 * @returns {Promise<{answer: string, citations: Array, grounded: boolean, context_used: number}>}
 */
export async function chatWithAssistant({
  query,
  top_k = 7,
  history = [],
}) {
  const response = await fetch(`${API_BASE}/chat`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      query,
      top_k,
      history,
      stream: false,
    }),
  });

  if (!response.ok) {
    const error = await response.json().catch(() => ({}));
    throw new Error(error.detail || `Chat failed (${response.status})`);
  }

  return response.json();
}

/**
 * Streaming RAG chat via Server-Sent Events.
 *
 * POST /api/v1/chat/stream
 * @param {Object} params
 * @param {string} params.query
 * @param {number} [params.top_k=7]
 * @param {Array} [params.history=[]]
 * @param {function} onChunk - Called with each text chunk
 * @param {function} onCitations - Called with citation data
 * @param {function} onDone - Called when stream completes
 * @param {function} onError - Called on error
 * @returns {Promise<void>}
 */
export async function chatStream({
  query,
  top_k = 7,
  history = [],
  onChunk,
  onCitations,
  onDone,
  onError,
}) {
  try {
    const response = await fetch(`${API_BASE}/chat/stream`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        query,
        top_k,
        history,
        stream: true,
      }),
    });

    if (!response.ok) {
      const error = await response.json().catch(() => ({}));
      throw new Error(error.detail || `Stream failed (${response.status})`);
    }

    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let buffer = '';

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split('\n');
      buffer = lines.pop() || '';

      for (const line of lines) {
        if (line.startsWith('data: ')) {
          const data = line.slice(6);

          if (data === '[DONE]') {
            onDone?.();
            return;
          }

          try {
            const parsed = JSON.parse(data);

            if (parsed.type === 'token' && parsed.content) {
              onChunk?.(parsed.content);
            } else if (parsed.type === 'citations' && parsed.citations) {
              onCitations?.(parsed.citations);
            } else if (parsed.type === 'error') {
              onError?.(new Error(parsed.message || 'Stream error'));
              return;
            }
          } catch {
            // Non-JSON SSE line, treat as raw text token
            if (data.trim()) {
              onChunk?.(data);
            }
          }
        }
      }
    }

    onDone?.();
  } catch (err) {
    onError?.(err);
  }
}

/**
 * Health check.
 *
 * GET /api/v1/health
 * @returns {Promise<{status: string, version: string, collection: Object|null}>}
 */
export async function checkHealth() {
  const response = await fetch(`${API_BASE}/health`);
  if (!response.ok) throw new Error('Health check failed');
  return response.json();
}
