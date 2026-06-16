from datetime import datetime
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field

from .models import DraftFormat, DraftStatus, LinkStatus


class TopicBase(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    description: str = ""
    tags: str = ""
    learning_status: str = "learning"


class TopicCreate(TopicBase):
    pass


class TopicUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=160)
    description: str | None = None
    tags: str | None = None
    learning_status: str | None = None


class TopicOut(TopicBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime | None = None
    updated_at: datetime | None = None


class NoteBase(BaseModel):
    topic_id: int
    title: str = ""
    body: str = Field(min_length=1)
    source: str = ""


class NoteCreate(NoteBase):
    pass


class NoteUpdate(BaseModel):
    topic_id: int | None = None
    title: str | None = None
    body: str | None = Field(default=None, min_length=1)
    source: str | None = None


class NoteOut(NoteBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime | None = None
    updated_at: datetime | None = None


class LinkBase(BaseModel):
    topic_id: int
    url: str = Field(min_length=1, max_length=1000)
    title: str = ""
    summary: str = ""


class LinkCreate(LinkBase):
    pass


class LinkOut(LinkBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    extracted_text: str = ""
    status: LinkStatus
    created_at: datetime | None = None


class VoiceSampleBase(BaseModel):
    title: str = ""
    body: str = Field(min_length=1)


class VoiceSampleCreate(VoiceSampleBase):
    pass


class VoiceSampleOut(VoiceSampleBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime | None = None


class VoiceRuleBase(BaseModel):
    rule: str = Field(min_length=1)


class VoiceRuleCreate(VoiceRuleBase):
    pass


class VoiceRuleOut(VoiceRuleBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime | None = None


class DraftCreate(BaseModel):
    topic_id: int | None = None
    format: DraftFormat = DraftFormat.post
    status: DraftStatus = DraftStatus.idea
    angle: str = ""
    hook: str = ""
    body: str = Field(min_length=1)
    source_note_ids: str = ""


class DraftUpdate(BaseModel):
    topic_id: int | None = None
    status: DraftStatus | None = None
    angle: str | None = None
    hook: str | None = None
    body: str | None = Field(default=None, min_length=1)


class DraftOut(DraftCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime | None = None
    updated_at: datetime | None = None


class GenerateRequest(BaseModel):
    topic_id: int
    prompt: str = ""
    variants: int = Field(default=3, ge=1, le=5)


class RefinePreset(str, Enum):
    less_generic = "less_generic"
    sharper = "sharper"
    more_technical = "more_technical"
    more_casual = "more_casual"
    custom = "custom"


class RefineRequest(BaseModel):
    preset: RefinePreset = RefinePreset.less_generic
    instruction: str = ""


class GeneratedDraft(BaseModel):
    angle: str
    hook: str
    body: str
    suggested_edits: list[str] = []
    source_note_ids: list[int] = []


class GenerateResponse(BaseModel):
    model: str
    format: DraftFormat
    drafts: list[GeneratedDraft]


class HealthResponse(BaseModel):
    ok: bool
    app: str
    model: str


class OllamaHealthResponse(BaseModel):
    ok: bool
    model: str
    base_url: str
    error: str = ""
