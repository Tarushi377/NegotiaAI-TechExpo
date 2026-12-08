// Kept configurable because Gemini model availability is account-dependent.
// This is the current lightweight model recommended by the API for new users.
const DEFAULT_MODEL = 'gemini-3.5-flash-lite';

class GeminiError extends Error {
  constructor(message, status) {
    super(message);
    this.name = 'GeminiError';
    this.status = status;
  }
}

function isConfigured() {
  return Boolean(process.env.GEMINI_API_KEY);
}

function extractText(payload) {
  const parts = payload?.candidates?.[0]?.content?.parts || [];
  const text = parts.map((part) => part.text || '').join('').trim();
  if (!text) throw new GeminiError('Gemini returned no usable content.', 502);
  return text;
}

/**
 * Calls the Gemini REST API without introducing an SDK dependency. Node 18+
 * provides fetch; the API key stays in this server process only.
 */
async function generateJson({ systemInstruction, prompt, schema }) {
  if (!isConfigured()) throw new GeminiError('GEMINI_API_KEY is not configured.', 503);

  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), Number(process.env.GEMINI_TIMEOUT_MS || 15000));
  const model = process.env.GEMINI_MODEL || DEFAULT_MODEL;
  const url = `https://generativelanguage.googleapis.com/v1beta/models/${encodeURIComponent(model)}:generateContent`;

  try {
    const response = await fetch(url, {
      method: 'POST',
      signal: controller.signal,
      headers: {
        'Content-Type': 'application/json',
        'x-goog-api-key': process.env.GEMINI_API_KEY
      },
      body: JSON.stringify({
        systemInstruction: { parts: [{ text: systemInstruction }] },
        contents: [{ role: 'user', parts: [{ text: prompt }] }],
        generationConfig: {
          temperature: 0.1,
          responseMimeType: 'application/json',
          responseSchema: schema
        }
      })
    });
    const payload = await response.json().catch(() => ({}));
    if (!response.ok) {
      throw new GeminiError(payload?.error?.message || `Gemini request failed (${response.status}).`, response.status);
    }
    try {
      return JSON.parse(extractText(payload));
    } catch (error) {
      if (error instanceof GeminiError) throw error;
      throw new GeminiError('Gemini returned invalid JSON.', 502);
    }
  } catch (error) {
    if (error.name === 'AbortError') throw new GeminiError('Gemini request timed out.', 504);
    if (error instanceof GeminiError) throw error;
    throw new GeminiError('Unable to reach Gemini.', 502);
  } finally {
    clearTimeout(timeout);
  }
}

module.exports = { GeminiError, generateJson, isConfigured };
