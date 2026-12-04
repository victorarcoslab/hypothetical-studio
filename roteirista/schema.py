"""Formato de saída do Roteirista para o próximo agente (voz/edição).

Um arquivo por dia: data/scripts/YYYY-MM-DD.json, validado por DailyScripts.
Todo texto falado/na tela é em inglês (regra do escritório).
"""
from __future__ import annotations
from typing import Literal, Optional
from pydantic import BaseModel, Field

HookType = Literal[
    "contrarian", "shocking_number", "direct_question", "story_cold_open",
    "you_are_doing_it_wrong", "pov", "secret_reveal", "countdown_list",
    "confession", "prediction", "challenge", "before_after",
]
Structure = Literal[
    "problem_agitate_solve", "story_lesson", "myth_bust", "listicle_countdown",
    "step_by_step", "case_study", "comparison_versus", "mistake_fix",
    "timeline", "thought_experiment",
]
CtaType = Literal["follow_for_part_2", "follow", "comment_prompt", "save_for_later",
                  "share_with_friend", "watch_next", "none"]


class Beat(BaseModel):
    section: Literal["hook", "setup", "rehook", "body", "payoff", "cta"]
    voiceover: str = Field(description="Exact words the narrator says in this beat (English)")
    on_screen_text: str = Field(description="Optional keyword overlay, max ~5 words, usually empty (word-by-word captions already cover the screen)")
    emotion: str = Field(default="", description="Short concrete voice tag for this beat, 1-3 words, e.g. 'whispering', 'excited', 'tense, slower'")
    visual: str = Field(description="The ONE still for this beat, in plain words: a chart, a map, a blueprint, a number, a timeline, a comparison, an icon or a title card, with the exact names and numbers to show")


class Character(BaseModel):
    name: str = Field(description="A subject of the story: a company, a structure, a place, a planet, an operation")
    look: str = Field(description="How it appears on screen, e.g. 'store icon, red awning'")


class Delivery(BaseModel):
    tone: Literal["playful", "suspenseful", "warm", "urgent", "deadpan", "inspiring", "conspiratorial", "calm_expert"] = "warm"
    pace: Literal["fast", "medium", "slow_build"] = "medium"
    note: str = Field(default="", description="One line for the narrator about the overall read")


class Cta(BaseModel):
    type: CtaType
    text: str = Field(description="CTA line as spoken; empty if type is none")
    reason: str = Field(description="Why this CTA (or none) fits this video")


class ScriptDraft(BaseModel):
    """O que o Claude entrega pela ferramenta submit_script."""
    title: str = Field(description="Post title, max ~70 chars")
    hook_type: HookType
    structure: Structure
    hook: str = Field(description="First 1-3 seconds spoken, the exact opening line")
    characters: list[Character] = Field(description="The subjects of this video (1-3): companies, structures, places, bodies")
    beats: list[Beat] = Field(description="Whole video in order; beat 1 is the hook")
    cta: Cta
    takeaway: str = Field(default="", description="The one genuinely useful, specific thing the viewer learns (one sentence)")
    story_type: Literal["character_story", "real_case", "thought_experiment", "myth_debate", "explainer_with_analogy",
                        "mini_documentary", "dialogue", "future_self"] = "character_story"
    delivery: Delivery = Field(default_factory=Delivery, description="Voice direction for the narrator")
    retention_devices: list[str] = Field(description="Open loops, re-hooks, pattern interrupts used, and where")
    caption: str = Field(description="Post caption, 1-2 lines, English")
    hashtags: list[str] = Field(description="5-8 hashtags without #")
    disclaimer: str = Field(description="always 'For education and entertainment only.' (or 'Not financial advice.')")
    fact_checks: list[str] = Field(description="Every number/claim that must be verified before posting")
    novelty_note: str = Field(description="One line: what makes this script unlike past ones")


class Script(ScriptDraft):
    slot: int
    topic_title: str = Field(description="working_title from the Trend Hunter")
    full_voiceover: str
    word_count: int
    est_duration_sec: float
    similarity_max: float = Field(description="Highest similarity to any past script (0-1)")
    similar_to: Optional[str] = None
    hunter_dialogue: list[dict] = Field(default=[], description="Questions asked to the Trend Hunter and answers")
    status: Literal["ready", "needs_review"] = "ready"
    review_notes: list[str] = []


class DailyScripts(BaseModel):
    schema_version: str = "1.0"
    agent: str = "scriptwriter"
    date: str
    generated_at: str
    language: str = "en"
    source_handoff: str
    words_per_sec_assumed: float
    scripts: list[Script]
