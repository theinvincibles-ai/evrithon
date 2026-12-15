"""
core/schemas.py - The "shape" every AI answer must have.

We use Pydantic models. Think of each one as a form with fixed boxes.
The AI must fill in the form as JSON. If the AI's answer doesn't fit the form
(missing boxes, wrong types), Pydantic rejects it and we never show a broken answer.
"""

from typing import List

from pydantic import BaseModel, Field, field_validator

# ---------------- Context Intelligence ----------------

CATEGORIES = {
    "harmless_or_supportive": "Harmless or supportive",
    "potentially_hurtful": "Potentially hurtful",
    "harassment_or_threat": "Direct harassment or threat",
    "repeated_targeting": "Repeated targeting (evidenced)",
    "social_exclusion": "Social exclusion",
    "unverified_rumour": "Unverified claim or rumour",
    "manipulation": "Manipulative communication",
    "emotional_distress": "Signs of emotional distress",
    "unclear_context": "Ambiguous / not enough context",
}
LEVELS = ["okay", "unclear", "concerning", "serious"]
CONFIDENCE = ["low", "medium", "high"]


class CategoryFinding(BaseModel):
    category: str
    confidence: str = "low"
    evidence: str = Field("", description="a SHORT quote from the conversation")
    reason: str = ""

    @field_validator("category")
    @classmethod
    def known_category(cls, value):
        value = str(value).strip().lower().replace(" ", "_")
        return value if value in CATEGORIES else "unclear_context"

    @field_validator("confidence")
    @classmethod
    def known_confidence(cls, value):
        value = str(value).strip().lower()
        return value if value in CONFIDENCE else "low"


class ContextAnalysis(BaseModel):
    summary: str
    overall_level: str = "unclear"
    categories: List[CategoryFinding] = []
    observed_facts: List[str] = []
    assumptions_to_avoid: List[str] = []
    missing_context: List[str] = []
    uncertainty: str = ""
    possible_impact: str = ""
    next_steps: List[str] = []
    trusted_adult_suggested: bool = False

    @field_validator("overall_level")
    @classmethod
    def known_level(cls, value):
        value = str(value).strip().lower()
        return value if value in LEVELS else "unclear"


# ---------------- Rumour Mutation Tracker ----------------

class MutationExplanation(BaseModel):
    overall_change: str
    step_explanations: List[str] = []
    questions_to_ask: List[str] = []


# ---------------- AI Integrity Mirror ----------------

class MirrorAnswer(BaseModel):
    answer: str
    assumptions: List[str] = []
    advice: List[str] = []


class MirrorSummary(BaseModel):
    known: List[str] = []
    disputed: List[str] = []
    missing: List[str] = []
    balanced_summary: str


# ---------------- Empathy & Repair Studio ----------------

class RewriteResult(BaseModel):
    rewrite: str
    intent_kept: str = ""
    what_changed: List[str] = []
    why_it_helps: str = ""


class PerspectiveResult(BaseModel):
    questions: List[str]
    possible_feelings: List[str] = []
    reminder: str = ""


class ScenarioChoice(BaseModel):
    text: str
    outcome: str
    kindness: int = 1   # 0 = makes things worse, 1 = neutral, 2 = helpful

    @field_validator("kindness")
    @classmethod
    def in_range(cls, value):
        return max(0, min(2, int(value)))


class Scenario(BaseModel):
    title: str
    situation: str
    choices: List[ScenarioChoice]
    lesson: str = ""

    @field_validator("choices")
    @classmethod
    def enough_choices(cls, value):
        if len(value) < 2:
            raise ValueError("a scenario needs at least 2 choices")
        return value


# ---------------- Practice chat: simulated classmates ----------------

class SimReply(BaseModel):
    speaker: str
    text: str


class ClassmateReplies(BaseModel):
    replies: List[SimReply]


# ---------------- AI coach pieces (New UI) ----------------

class MessageCoaching(BaseModel):
    """The coach's reading of ONE message the student just typed."""
    categories: List[CategoryFinding] = []
    how_it_might_land: List[str] = []
    risk_level: str = "unclear"
    kinder_version: str = ""
    why_it_helps: str = ""
    uncertainty: str = ""


class SimulationExplanation(BaseModel):
    what_happened: str
    why_it_spread: List[str] = []
    what_made_the_difference: str = ""
    what_to_try: List[str] = []


class ReplyItem(BaseModel):
    speaker: str
    text: str
    effect: str = "unclear"      # helps, hurts or unclear
    why: str = ""

    @field_validator("effect")
    @classmethod
    def known_effect(cls, value):
        value = str(value).strip().lower()
        return value if value in ("helps", "hurts", "unclear") else "unclear"


class ReplyReview(BaseModel):
    items: List[ReplyItem] = []
    summary: str = ""


class CaseSummary(BaseModel):
    summary: str
    what_helped_or_hurt: List[str] = []
    next_steps: List[str] = []
