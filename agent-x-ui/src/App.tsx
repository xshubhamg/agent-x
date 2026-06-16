import { useEffect, useMemo, useState } from 'react'
import type { FormEvent } from 'react'
import { 
  Sparkles, PenTool, Hash, BookOpen, Send, History, 
  Settings2, Copy, Save, Wand2, Plus, Volume2, 
  MessageSquare, FileText, Zap, ChevronRight
} from 'lucide-react'
import { api } from './lib/api'
import type { Draft, GeneratedDraft, Note, Topic, VoiceRule, VoiceSample } from './lib/api'
import './App.css'

type DraftFormat = 'post' | 'thread'

const emptyTopic = { name: '', description: '', tags: '', learning_status: 'learning' }
const emptyNote = { title: '', body: '', source: '' }

function App() {
  const [topics, setTopics] = useState<Topic[]>([])
  const [notes, setNotes] = useState<Note[]>([])
  const [voiceRules, setVoiceRules] = useState<VoiceRule[]>([])
  const [voiceSamples, setVoiceSamples] = useState<VoiceSample[]>([])
  const [drafts, setDrafts] = useState<Draft[]>([])
  const [selectedTopicId, setSelectedTopicId] = useState<number | null>(null)
  const [topicForm, setTopicForm] = useState(emptyTopic)
  const [noteForm, setNoteForm] = useState(emptyNote)
  const [rule, setRule] = useState('')
  const [sample, setSample] = useState({ title: '', body: '' })
  const [format, setFormat] = useState<DraftFormat>('post')
  const [prompt, setPrompt] = useState('')
  const [variants, setVariants] = useState(3)
  const [generated, setGenerated] = useState<GeneratedDraft[]>([])
  const [editing, setEditing] = useState<Record<number, string>>({})
  const [modelStatus, setModelStatus] = useState('checking')
  const [busy, setBusy] = useState('')
  const [error, setError] = useState('')

  const selectedTopic = useMemo(
    () => topics.find((topic) => topic.id === selectedTopicId) ?? topics[0],
    [selectedTopicId, topics],
  )

  useEffect(() => {
    let active = true

    Promise.all([api.topics(), api.voiceRules(), api.voiceSamples(), api.drafts()])
      .then(([loadedTopics, loadedRules, loadedSamples, loadedDrafts]) => {
        if (!active) return
        setTopics(loadedTopics)
        setVoiceRules(loadedRules)
        setVoiceSamples(loadedSamples)
        setDrafts(loadedDrafts)
        if (loadedTopics[0]) setSelectedTopicId(loadedTopics[0].id)
      })
      .catch((err) => {
        if (active) setError(err.message)
      })

    api
      .ollamaHealth()
      .then((status) => {
        if (active) setModelStatus(status.ok ? `${status.model} ready` : status.error)
      })
      .catch((err) => {
        if (active) setModelStatus(err.message)
      })

    return () => {
      active = false
    }
  }, [])

  useEffect(() => {
    if (!selectedTopic?.id) return
    api.notes(selectedTopic.id).then(setNotes).catch((err) => setError(err.message))
  }, [selectedTopic?.id])

  async function submitTopic(event: FormEvent) {
    event.preventDefault()
    setError('')
    const topic = await api.createTopic(topicForm)
    setTopics((current) => [topic, ...current])
    setSelectedTopicId(topic.id)
    setTopicForm(emptyTopic)
  }

  async function submitNote(event: FormEvent) {
    event.preventDefault()
    if (!selectedTopic) return
    setBusy('note')
    setError('')
    try {
      const note = await api.createNote({ ...noteForm, topic_id: selectedTopic.id })
      setNotes((current) => [note, ...current])
      setNoteForm(emptyNote)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to save note')
    } finally {
      setBusy('')
    }
  }

  async function submitRule(event: FormEvent) {
    event.preventDefault()
    if (!rule.trim()) return
    const created = await api.createVoiceRule({ rule })
    setVoiceRules((current) => [created, ...current])
    setRule('')
  }

  async function submitSample(event: FormEvent) {
    event.preventDefault()
    if (!sample.body.trim()) return
    const created = await api.createVoiceSample(sample)
    setVoiceSamples((current) => [created, ...current])
    setSample({ title: '', body: '' })
  }

  async function generateDrafts(event: FormEvent) {
    event.preventDefault()
    if (!selectedTopic) return
    setBusy('generate')
    setError('')
    setGenerated([])
    try {
      const response = await api.generate(format, {
        topic_id: selectedTopic.id,
        prompt,
        variants,
      })
      setGenerated(response.drafts)
      setEditing(Object.fromEntries(response.drafts.map((draft, index) => [index, draft.body])))
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Generation failed')
    } finally {
      setBusy('')
    }
  }

  async function saveGenerated(draft: GeneratedDraft, index: number) {
    if (!selectedTopic) return
    const body = editing[index] ?? draft.body
    const saved = await api.saveDraft({
      topic_id: selectedTopic.id,
      format,
      status: 'editing',
      angle: draft.angle,
      hook: draft.hook,
      body,
      source_note_ids: draft.source_note_ids.join(','),
    })
    setDrafts((current) => [saved, ...current])
  }

  async function copyText(text: string) {
    await navigator.clipboard.writeText(text)
  }

  async function refineSaved(draft: Draft, preset: string) {
    setBusy(`refine-${draft.id}`)
    try {
      const updated = await api.refineDraft(draft.id, preset)
      setDrafts((current) => current.map((item) => (item.id === updated.id ? updated : item)))
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Refine failed')
    } finally {
      setBusy('')
    }
  }

  const topicNotes = selectedTopic ? notes.filter((note) => note.topic_id === selectedTopic.id) : []

  return (
    <main className="workspace">
      <header className="topbar">
        <div className="topbar-left">
          <div className="app-icon">
            <PenTool size={28} />
          </div>
          <div>
            <p className="eyebrow">Agent X</p>
            <h1>Personal draft desk for X</h1>
          </div>
        </div>
        <div className="model-pill">
          <span className={modelStatus.includes('ready') ? 'dot live' : 'dot'} />
          {modelStatus}
        </div>
      </header>

      {error && <div className="error"><Zap size={18} /> {error}</div>}

      <section className="grid">
        <aside className="rail panel">
          <div className="panel-head">
            <h2><Hash size={18} /> Topics</h2>
            <span className="badge">{topics.length}</span>
          </div>
          <form className="stack" onSubmit={submitTopic}>
            <input
              required
              placeholder="Topic name"
              value={topicForm.name}
              onChange={(event) => setTopicForm({ ...topicForm, name: event.target.value })}
            />
            <textarea
              placeholder="What makes this interesting to you?"
              value={topicForm.description}
              onChange={(event) => setTopicForm({ ...topicForm, description: event.target.value })}
            />
            <input
              placeholder="tags: ai, systems, indie hacking"
              value={topicForm.tags}
              onChange={(event) => setTopicForm({ ...topicForm, tags: event.target.value })}
            />
            <button type="submit" className="primary"><Plus size={16} /> Add topic</button>
          </form>

          <div className="topic-list">
            {topics.map((topic) => (
              <button
                key={topic.id}
                className={topic.id === selectedTopic?.id ? 'topic active' : 'topic'}
                type="button"
                onClick={() => setSelectedTopicId(topic.id)}
              >
                <strong>{topic.name}</strong>
                <span>{topic.tags || topic.learning_status}</span>
              </button>
            ))}
          </div>
        </aside>

        <section className="panel notes-panel">
          <div className="panel-head">
            <h2><BookOpen size={18} /> {selectedTopic ? selectedTopic.name : 'Knowledge base'}</h2>
            <span className="badge">{topicNotes.length} notes</span>
          </div>
          <form className="stack note-form" onSubmit={submitNote}>
            <input
              required
              disabled={!selectedTopic}
              placeholder="Note title"
              value={noteForm.title}
              onChange={(event) => setNoteForm({ ...noteForm, title: event.target.value })}
            />
            <textarea
              required
              disabled={!selectedTopic}
              placeholder="Add a claim, question, observation, quote, or rough thought."
              value={noteForm.body}
              onChange={(event) => setNoteForm({ ...noteForm, body: event.target.value })}
            />
            <input
              disabled={!selectedTopic}
              placeholder="Source or link label"
              value={noteForm.source}
              onChange={(event) => setNoteForm({ ...noteForm, source: event.target.value })}
            />
            <button disabled={!selectedTopic || busy === 'note'} type="submit" className="primary">
              <Save size={16} /> {busy === 'note' ? 'Saving...' : 'Save note'}
            </button>
          </form>
          <div className="note-list">
            {topicNotes.map((note) => (
              <article key={note.id} className="note">
                <h3>{note.title || 'Untitled note'}</h3>
                <p>{note.body}</p>
                {note.source && <span>{note.source}</span>}
              </article>
            ))}
          </div>
        </section>

        <section className="panel studio">
          <div className="panel-head">
            <h2><Sparkles size={18} /> Draft studio</h2>
            <span className="badge">{format}</span>
          </div>
          <form className="stack" onSubmit={generateDrafts}>
            <div className="segmented">
              <button className={format === 'post' ? 'selected' : ''} type="button" onClick={() => setFormat('post')}>
                <FileText size={16} /> Post
              </button>
              <button
                className={format === 'thread' ? 'selected' : ''}
                type="button"
                onClick={() => setFormat('thread')}
              >
                <MessageSquare size={16} /> Thread
              </button>
            </div>
            <textarea
              placeholder="Direction for this batch: angle, mood, target people, or what you want to figure out."
              value={prompt}
              onChange={(event) => setPrompt(event.target.value)}
            />
            <label className="range">
              Variants
              <input
                min={1}
                max={5}
                type="range"
                value={variants}
                onChange={(event) => setVariants(Number(event.target.value))}
              />
              <strong>{variants}</strong>
            </label>
            <button disabled={!selectedTopic || busy === 'generate'} type="submit" className="primary">
              <Wand2 size={16} /> {busy === 'generate' ? 'Generating...' : 'Generate drafts'}
            </button>
          </form>

          <div className="generated-list">
            {generated.map((draft, index) => (
              <article className="draft-card" key={`${draft.hook}-${index}`}>
                <div>
                  <p className="eyebrow">{draft.angle}</p>
                  <h3>{draft.hook || 'Draft variant'}</h3>
                </div>
                <textarea
                  value={editing[index] ?? draft.body}
                  onChange={(event) => setEditing({ ...editing, [index]: event.target.value })}
                />
                <div className="actions">
                  <button type="button" onClick={() => copyText(editing[index] ?? draft.body)}>
                    <Copy size={14} /> Copy
                  </button>
                  <button type="button" onClick={() => saveGenerated(draft, index)}>
                    <Save size={14} /> Save
                  </button>
                </div>
              </article>
            ))}
          </div>
        </section>

        <section className="panel voice">
          <div className="panel-head">
            <h2><Volume2 size={18} /> Voice profile</h2>
            <span className="badge">{voiceRules.length + voiceSamples.length} rules</span>
          </div>
          <form className="stack" onSubmit={submitRule}>
            <input
              placeholder="Rule: avoid hype, use concrete tradeoffs..."
              value={rule}
              onChange={(event) => setRule(event.target.value)}
            />
            <button type="submit" className="primary"><Settings2 size={16} /> Add rule</button>
          </form>
          <form className="stack" onSubmit={submitSample}>
            <input
              placeholder="Sample title"
              value={sample.title}
              onChange={(event) => setSample({ ...sample, title: event.target.value })}
            />
            <textarea
              placeholder="Paste something that sounds like you."
              value={sample.body}
              onChange={(event) => setSample({ ...sample, body: event.target.value })}
            />
            <button type="submit" className="primary"><Send size={16} /> Add sample</button>
          </form>
          <div className="chips">
            {voiceRules.map((item) => (
              <span key={item.id}>{item.rule}</span>
            ))}
          </div>
        </section>

        <section className="panel history">
          <div className="panel-head">
            <h2><History size={18} /> Draft history</h2>
            <span className="badge">{drafts.length} drafts</span>
          </div>
          <div className="history-list">
            {drafts.map((draft) => (
              <article className="saved-draft" key={draft.id}>
                <div>
                  <p className="eyebrow">
                    {draft.format} / {draft.status}
                  </p>
                  <h3>{draft.hook || draft.angle || 'Saved draft'}</h3>
                </div>
                <p>{draft.body}</p>
                <div className="actions">
                  <button type="button" onClick={() => copyText(draft.body)}>
                    <Copy size={14} /> Copy
                  </button>
                  <button
                    disabled={busy === `refine-${draft.id}`}
                    type="button"
                    onClick={() => refineSaved(draft, 'less_generic')}
                  >
                    <ChevronRight size={14} /> Less generic
                  </button>
                  <button
                    disabled={busy === `refine-${draft.id}`}
                    type="button"
                    onClick={() => refineSaved(draft, 'sharper')}
                  >
                    <ChevronRight size={14} /> Sharper
                  </button>
                </div>
              </article>
            ))}
          </div>
        </section>
      </section>
    </main>
  )
}

export default App
