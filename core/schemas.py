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
SEVERITY = ["none", "mild", "moderate", "severe"]          # how serious a sign is IN THIS CHAT (AI judgement)
PULL = ["low", "medium", "high"]                          # how tempting a chat is to forward / exaggerate
ESCALATION = ["calming", "steady", "rising", "mixed", "unclear"]   # how the chat changes over time
ROLES = ["started_it", "joined_in", "targeted", "supporter", "bystander", "neutral"]
MESSAGE_LABELS = list(CATEGORIES) + ["pressure_to_share"]


def _pick(value, allowed, default):
    value = str(value).strip().lower().replace(" ", "_")
    return value if value in allowed else default


class CategoryFinding(BaseModel):
    category: str
    confidence: str = "low"
    evidence: str = Field("", description="a SHORT quote from the conversation")
    reason: str = ""
    severity: str = Field("", description="none, mild, moderate or severe - how serious it is in THIS chat")

    @field_validator("severity")
    @classmethod
    def known_severity(cls, value):
        return _pick(value, SEVERITY, "")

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


class MessageReading(BaseModel):
    """The AI's reading of ONE numbered message, using the whole chat around it."""
    number: int = Field(0, description="the message number shown in [brackets]")
    speaker: str = ""
    role: str = Field("neutral", description="started_it, joined_in, targeted, supporter, bystander or neutral")
    tone: str = Field("", description="2-4 words, e.g. 'joking', 'mocking', 'worried'")
    labels: List[str] = Field([], description="category ids that fit THIS message (or pressure_to_share)")
    severity: str = "none"
    note: str = Field("", description="one short sentence: why, given what came before")

    @field_validator("role")
    @classmethod
    def known_role(cls, value):
        return _pick(value, ROLES, "neutral")

    @field_validator("severity")
    @classmethod
    def known_severity(cls, value):
        return _pick(value, SEVERITY, "none")

    @field_validator("labels")
    @classmethod
    def known_labels(cls, value):
        return [v for v in (_pick(x, MESSAGE_LABELS, "") for x in value) if v]


class PeopleReading(BaseModel):
    """Who is who in the chat (names exactly as written in the chat)."""
    main_sender: str = Field("", description="who started or drove the hurtful/rumour messages ('' if nobody)")
    target: str = Field("", description="who the messages are about or aimed at ('' if nobody)")
    joined_in: List[str] = []
    supporters: List[str] = []


class SpreadReading(BaseModel):
    """The AI's judgement of how this chat could spread. The simulator turns these words into numbers with FIXED rules."""
    forward_pull: str = Field("medium", description="low, medium or high: how tempting is it to forward?")
    exaggeration: str = Field("low", description="low, medium or high: how likely is it to be exaggerated when retold?")
    reason: str = ""

    @field_validator("forward_pull", "exaggeration")
    @classmethod
    def known_pull(cls, value):
        return _pick(value, PULL, "medium")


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
    # ---- the deeper AI reading (empty in offline mode; then the stages use the word rules instead)
    how_i_read_it: List[str] = Field([], description="3-6 short steps of how you reasoned about the WHOLE chat")
    escalation: str = Field("unclear", description="calming, steady, rising, mixed or unclear")
    escalation_note: str = ""
    people: PeopleReading = PeopleReading()
    message_readings: List[MessageReading] = []
    key_message: int = Field(0, description="number of the ONE message the case should follow (0 = none)")
    rumour_messages: List[int] = Field([], description="numbers of the original rumour then each retelling, in order")
    repair_messages: List[int] = Field([], description="numbers of up to 2 messages most worth rewriting kindly")
    spread: SpreadReading | None = None

    @field_validator("overall_level")
    @classmethod
    def known_level(cls, value):
        value = str(value).strip().lower()
        return value if value in LEVELS else "unclear"

    @field_validator("escalation")
    @classmethod
    def known_escalation(cls, value):
        return _pick(value, ESCALATION, "unclear")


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
