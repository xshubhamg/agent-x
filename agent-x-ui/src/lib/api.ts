const API_BASE = import.meta.env.VITE_API_BASE_URL ?? 'http://127.0.0.1:8000'

export type Topic = {
  id: number
  name: string
  description: string
  tags: string
  learning_status: string
}

export type Note = {
  id: number
  topic_id: number
  title: string
  body: string
  source: string
}

export type VoiceSample = {
  id: number
  title: string
  body: string
}

export type VoiceRule = {
  id: number
  rule: string
}

export type Draft = {
  id: number
  topic_id: number | null
  format: 'post' | 'thread'
  status: 'idea' | 'editing' | 'ready' | 'posted'
  angle: string
  hook: string
  body: string
  source_note_ids: string
}

export type GeneratedDraft = {
  angle: string
  hook: string
  body: string
  suggested_edits: string[]
  source_note_ids: number[]
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...options.headers,
    },
  })
  if (!response.ok) {
    const data = await response.json().catch(() => ({}))
    throw new Error(data.detail ?? `Request failed: ${response.status}`)
  }
  return response.json() as Promise<T>
}

export const api = {
  health: () => request<{ ok: boolean; app: string; model: string }>('/health'),
  ollamaHealth: () =>
    request<{ ok: boolean; model: string; base_url: string; error: string }>('/ollama/health'),
  topics: () => request<Topic[]>('/topics'),
  createTopic: (payload: Omit<Topic, 'id'>) =>
    request<Topic>('/topics', { method: 'POST', body: JSON.stringify(payload) }),
  notes: (topicId?: number) => request<Note[]>(topicId ? `/notes?topic_id=${topicId}` : '/notes'),
  createNote: (payload: Omit<Note, 'id'>) =>
    request<Note>('/notes', { method: 'POST', body: JSON.stringify(payload) }),
  voiceSamples: () => request<VoiceSample[]>('/voice-samples'),
  createVoiceSample: (payload: Omit<VoiceSample, 'id'>) =>
    request<VoiceSample>('/voice-samples', { method: 'POST', body: JSON.stringify(payload) }),
  voiceRules: () => request<VoiceRule[]>('/voice-rules'),
  createVoiceRule: (payload: Omit<VoiceRule, 'id'>) =>
    request<VoiceRule>('/voice-rules', { method: 'POST', body: JSON.stringify(payload) }),
  drafts: () => request<Draft[]>('/drafts'),
  saveDraft: (payload: Omit<Draft, 'id'>) =>
    request<Draft>('/drafts', { method: 'POST', body: JSON.stringify(payload) }),
  updateDraft: (id: number, payload: Partial<Draft>) =>
    request<Draft>(`/drafts/${id}`, { method: 'PATCH', body: JSON.stringify(payload) }),
  refineDraft: (id: number, preset: string, instruction = '') =>
    request<Draft>(`/drafts/${id}/refine`, {
      method: 'POST',
      body: JSON.stringify({ preset, instruction }),
    }),
  generate: (format: 'post' | 'thread', payload: { topic_id: number; prompt: string; variants: number }) =>
    request<{ model: string; format: 'post' | 'thread'; drafts: GeneratedDraft[] }>(`/generate/${format}`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
}
