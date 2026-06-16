from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
import trafilatura

from .config import get_settings
from .database import get_db, init_db
from .generation import generate_drafts, refine_draft
from .memory import memory_store
from .models import Draft, DraftFormat, Link, LinkStatus, Note, Topic, VoiceRule, VoiceSample
from .ollama import OllamaClient, OllamaError
from .schemas import (
    DraftCreate,
    DraftOut,
    DraftUpdate,
    GenerateRequest,
    GenerateResponse,
    HealthResponse,
    LinkCreate,
    LinkOut,
    NoteCreate,
    NoteOut,
    NoteUpdate,
    OllamaHealthResponse,
    RefineRequest,
    TopicCreate,
    TopicOut,
    TopicUpdate,
    VoiceRuleCreate,
    VoiceRuleOut,
    VoiceSampleCreate,
    VoiceSampleOut,
)

settings = get_settings()
app = FastAPI(title=settings.app_name)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup() -> None:
    init_db()


def _get_or_404(db: Session, model: type, record_id: int):
    record = db.get(model, record_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Record not found")
    return record


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(ok=True, app=settings.app_name, model=settings.ollama_model)


@app.get("/ollama/health", response_model=OllamaHealthResponse)
def ollama_health() -> OllamaHealthResponse:
    ok, error = OllamaClient().health()
    return OllamaHealthResponse(ok=ok, model=settings.ollama_model, base_url=settings.ollama_base_url, error=error)


@app.get("/topics", response_model=list[TopicOut])
def list_topics(db: Session = Depends(get_db)):
    return db.query(Topic).order_by(Topic.updated_at.desc()).all()


@app.post("/topics", response_model=TopicOut)
def create_topic(payload: TopicCreate, db: Session = Depends(get_db)):
    topic = Topic(**payload.model_dump())
    db.add(topic)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Topic name already exists") from exc
    db.refresh(topic)
    return topic


@app.patch("/topics/{topic_id}", response_model=TopicOut)
def update_topic(topic_id: int, payload: TopicUpdate, db: Session = Depends(get_db)):
    topic = _get_or_404(db, Topic, topic_id)
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(topic, key, value)
    db.commit()
    db.refresh(topic)
    return topic


@app.delete("/topics/{topic_id}")
def delete_topic(topic_id: int, db: Session = Depends(get_db)):
    topic = _get_or_404(db, Topic, topic_id)
    db.delete(topic)
    db.commit()
    return {"ok": True}


@app.get("/notes", response_model=list[NoteOut])
def list_notes(topic_id: int | None = None, db: Session = Depends(get_db)):
    query = db.query(Note)
    if topic_id is not None:
        query = query.filter(Note.topic_id == topic_id)
    return query.order_by(Note.updated_at.desc()).all()


@app.post("/notes", response_model=NoteOut)
def create_note(payload: NoteCreate, db: Session = Depends(get_db)):
    topic = _get_or_404(db, Topic, payload.topic_id)
    note = Note(**payload.model_dump())
    db.add(note)
    db.commit()
    db.refresh(note)
    memory_store.upsert_note(note, topic.name)
    return note


@app.patch("/notes/{note_id}", response_model=NoteOut)
def update_note(note_id: int, payload: NoteUpdate, db: Session = Depends(get_db)):
    note = _get_or_404(db, Note, note_id)
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(note, key, value)
    db.commit()
    db.refresh(note)
    memory_store.upsert_note(note, note.topic.name)
    return note


@app.get("/links", response_model=list[LinkOut])
def list_links(topic_id: int | None = None, db: Session = Depends(get_db)):
    query = db.query(Link)
    if topic_id is not None:
        query = query.filter(Link.topic_id == topic_id)
    return query.order_by(Link.created_at.desc()).all()


@app.post("/links", response_model=LinkOut)
def create_link(payload: LinkCreate, db: Session = Depends(get_db)):
    topic = _get_or_404(db, Topic, payload.topic_id)
    data = payload.model_dump()
    status = LinkStatus.pending
    extracted_text = ""
    try:
        downloaded = trafilatura.fetch_url(payload.url)
        if downloaded:
            extracted_text = trafilatura.extract(downloaded) or ""
            status = LinkStatus.extracted if extracted_text else LinkStatus.pending
    except Exception:
        status = LinkStatus.failed
    link = Link(**data, status=status, extracted_text=extracted_text)
    db.add(link)
    db.commit()
    db.refresh(link)
    memory_store.upsert_link(link, topic.name)
    return link


@app.get("/voice-samples", response_model=list[VoiceSampleOut])
def list_voice_samples(db: Session = Depends(get_db)):
    return db.query(VoiceSample).order_by(VoiceSample.created_at.desc()).all()


@app.post("/voice-samples", response_model=VoiceSampleOut)
def create_voice_sample(payload: VoiceSampleCreate, db: Session = Depends(get_db)):
    sample = VoiceSample(**payload.model_dump())
    db.add(sample)
    db.commit()
    db.refresh(sample)
    memory_store.upsert_voice_sample(sample)
    return sample


@app.get("/voice-rules", response_model=list[VoiceRuleOut])
def list_voice_rules(db: Session = Depends(get_db)):
    return db.query(VoiceRule).order_by(VoiceRule.created_at.desc()).all()


@app.post("/voice-rules", response_model=VoiceRuleOut)
def create_voice_rule(payload: VoiceRuleCreate, db: Session = Depends(get_db)):
    rule = VoiceRule(**payload.model_dump())
    db.add(rule)
    db.commit()
    db.refresh(rule)
    return rule


@app.get("/drafts", response_model=list[DraftOut])
def list_drafts(topic_id: int | None = None, db: Session = Depends(get_db)):
    query = db.query(Draft)
    if topic_id is not None:
        query = query.filter(Draft.topic_id == topic_id)
    return query.order_by(Draft.updated_at.desc()).all()


@app.post("/drafts", response_model=DraftOut)
def create_draft(payload: DraftCreate, db: Session = Depends(get_db)):
    draft = Draft(**payload.model_dump())
    db.add(draft)
    db.commit()
    db.refresh(draft)
    return draft


@app.patch("/drafts/{draft_id}", response_model=DraftOut)
def update_draft(draft_id: int, payload: DraftUpdate, db: Session = Depends(get_db)):
    draft = _get_or_404(db, Draft, draft_id)
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(draft, key, value)
    db.commit()
    db.refresh(draft)
    return draft


@app.post("/generate/post", response_model=GenerateResponse)
def generate_post(payload: GenerateRequest, db: Session = Depends(get_db)):
    topic = _get_or_404(db, Topic, payload.topic_id)
    try:
        drafts = generate_drafts(db, topic, DraftFormat.post, payload.prompt, payload.variants)
    except OllamaError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return GenerateResponse(model=settings.ollama_model, format=DraftFormat.post, drafts=drafts)


@app.post("/generate/thread", response_model=GenerateResponse)
def generate_thread(payload: GenerateRequest, db: Session = Depends(get_db)):
    topic = _get_or_404(db, Topic, payload.topic_id)
    try:
        drafts = generate_drafts(db, topic, DraftFormat.thread, payload.prompt, payload.variants)
    except OllamaError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return GenerateResponse(model=settings.ollama_model, format=DraftFormat.thread, drafts=drafts)


@app.post("/drafts/{draft_id}/refine", response_model=DraftOut)
def refine(draft_id: int, payload: RefineRequest, db: Session = Depends(get_db)):
    draft = _get_or_404(db, Draft, draft_id)
    try:
        refine_draft(db, draft, payload.preset, payload.instruction)
    except OllamaError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    db.refresh(draft)
    return draft
