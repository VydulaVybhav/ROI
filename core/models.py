import uuid
from datetime import datetime, timezone
from typing import TypedDict, Optional


class ScrutinizationAnswers(TypedDict):
    assumptions: str
    failure_likelihood: int
    hours_commitment: int


class Idea(TypedDict):
    id: str
    name: str
    summary: str
    stage: str
    status: str
    submitted_at: str
    updated_at: str
    scrutinization: Optional[ScrutinizationAnswers]
    valuation: None
    execution: None
    metrics: None


SCRUTINIZATION_QUESTIONS: list[dict] = [
    {
        "key": "assumptions",
        "label": "What assumptions are you making?",
        "type": "text_area",
        "kwargs": {"height": 120, "placeholder": "List your key assumptions..."},
    },
    {
        "key": "failure_likelihood",
        "label": "What is the likelihood of failure?",
        "type": "slider",
        "kwargs": {"min_value": 0, "max_value": 100, "step": 1, "format": "%d%%"},
    },
    {
        "key": "hours_commitment",
        "label": "How many hours need to be committed?",
        "type": "number_input",
        "kwargs": {"min_value": 0, "step": 1, "value": 0},
    },
]


def new_idea(name: str, summary: str, answers: ScrutinizationAnswers) -> Idea:
    now = datetime.now(timezone.utc).isoformat()
    return Idea(
        id=str(uuid.uuid4()),
        name=name,
        summary=summary,
        stage="scrutinization",
        status="submitted",
        submitted_at=now,
        updated_at=now,
        scrutinization=answers,
        valuation=None,
        execution=None,
        metrics=None,
    )
