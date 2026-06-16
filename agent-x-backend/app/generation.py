import json
import re

from sqlalchemy.orm import Session

from .config import get_settings
from .memory import fallback_topic_context, memory_store
from .models import Draft, DraftFormat, DraftRevision, Topic, VoiceRule, VoiceSample
from .ollama import OllamaClient
from .schemas import GeneratedDraft, RefinePreset


def _clip(text: str, limit: int) -> str:
    clean = re.sub(r"\s+", " ", text).strip()
    return clean[:limit]


def _voice_context(db: Session) -> str:
    rules = db.query(VoiceRule).order_by(VoiceRule.created_at.desc()).limit(12).all()
    samples = db.query(VoiceSample).order_by(VoiceSample.created_at.desc()).limit(4).all()
    rule_text = "\n".join(f"- {rule.rule}" for rule in rules) or "- Write like a thoughtful builder, not a brand account."
    sample_text = "\n\n".join(f"Sample: {sample.title}\n{_clip(sample.body, 700)}" for sample in samples)
    return f"Voice rules:\n{rule_text}\n\nWriting examples:\n{sample_text or 'No examples yet.'}"


def _topic_context(db: Session, topic: Topic, user_prompt: str) -> tuple[str, list[int]]:
    query_text = f"{topic.name} {topic.description} {topic.tags} {user_prompt}"
    memories = memory_store.query(query_text, topic_id=topic.id, limit=7)
    if not memories:
        memories = fallback_topic_context(db, topic.id, limit=7)

    source_note_ids: list[int] = []
    lines = []
    for idx, item in enumerate(memories, start=1):
        metadata = item.get("metadata", {})
        if metadata.get("kind") == "note":
            source_note_ids.append(int(metadata.get("record_id")))
        lines.append(f"[{idx}] {_clip(item.get('document', ''), 850)}")
    return "\n\n".join(lines) or "No topic notes yet.", source_note_ids


def _prompt(format: DraftFormat, topic: Topic, user_prompt: str, variants: int, voice: str, context: str) -> str:
    shape = (
        "single Twitter/X posts, each under 260 characters"
        if format == DraftFormat.post
        else "short Twitter/X threads with 3 to 5 numbered tweets"
    )
    return f"""
You are helping draft for a personal Twitter/X account.
Model target: small local model, be concrete and concise.

Topic:
Name: {topic.name}
Description: {topic.description}
Tags: {topic.tags}
Learning status: {topic.learning_status}

User direction:
{user_prompt or "Use the strongest angle from the notes."}

{voice}

Relevant notes:
{context}

Task:
Create {variants} distinct {shape}.
Avoid generic AI phrasing, empty inspiration, listicle filler, and corporate tone.
Prefer lived-in wording, specific claims, useful disagreement, curiosity, or a sharp question.
Do not invent facts outside the provided context.

Return only valid JSON with this exact shape:
{{
  "drafts": [
    {{
      "angle": "the specific angle",
      "hook": "the opening line or premise",
      "body": "the complete post or thread",
      "suggested_edits": ["short edit suggestion"]
    }}
  ]
}}
""".strip()


def _parse_json_response(text: str, source_note_ids: list[int]) -> list[GeneratedDraft]:
    match = re.search(r"\{.*\}", text, flags=re.DOTALL)
    if not match:
        return [
            GeneratedDraft(
                angle="Raw model response",
                hook="Needs editing",
                body=text,
                suggested_edits=["Rewrite into a tighter post before publishing."],
                source_note_ids=source_note_ids,
            )
        ]
    try:
        data = json.loads(match.group(0))
        drafts = data.get("drafts", [])
        return [
            GeneratedDraft(
                angle=str(item.get("angle", "")).strip(),
                hook=str(item.get("hook", "")).strip(),
                body=str(item.get("body", "")).strip(),
                suggested_edits=[str(edit) for edit in item.get("suggested_edits", [])],
                source_note_ids=source_note_ids,
            )
            for item in drafts
            if str(item.get("body", "")).strip()
        ]
    except Exception:
        return [
            GeneratedDraft(
                angle="Raw model response",
                hook="Needs editing",
                body=text,
                suggested_edits=["The model returned malformed JSON; keep the useful parts manually."],
                source_note_ids=source_note_ids,
            )
        ]


def generate_drafts(db: Session, topic: Topic, format: DraftFormat, user_prompt: str, variants: int) -> list[GeneratedDraft]:
    voice = _voice_context(db)
    context, source_note_ids = _topic_context(db, topic, user_prompt)
    response = OllamaClient().generate(_prompt(format, topic, user_prompt, variants, voice, context))
    return _parse_json_response(response, source_note_ids)


def refine_draft(db: Session, draft: Draft, preset: RefinePreset, instruction: str) -> str:
    preset_text = {
        RefinePreset.less_generic: "Make this less generic. Add specificity, sharper wording, and remove AI-sounding phrases.",
        RefinePreset.sharper: "Make this more pointed and memorable without becoming rude.",
        RefinePreset.more_technical: "Make this more technically precise while staying readable on Twitter/X.",
        RefinePreset.more_casual: "Make this sound more casual and personally written.",
        RefinePreset.custom: instruction,
    }[preset]
    prompt = f"""
Rewrite this Twitter/X draft.

Instruction:
{preset_text}

Voice context:
{_voice_context(db)}

Original:
{draft.body}

Return only the rewritten draft text. No explanation.
""".strip()
    body = OllamaClient().generate(prompt)
    revision = DraftRevision(draft_id=draft.id, instruction=preset_text, body=body)
    draft.body = body
    db.add(revision)
    db.commit()
    db.refresh(draft)
    return body
