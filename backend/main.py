import json
from pathlib import Path
from typing import Annotated

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, TypeAdapter, ValidationError

DATASET_PATH = Path(__file__).resolve().parents[1] / "data" / "trending_topics.json"
EngagementCount = Annotated[int, Field(strict=True, ge=0)]


class Topic(BaseModel):
    id: str
    title: str
    views_24h: EngagementCount
    likes_24h: EngagementCount
    comments_24h: EngagementCount

    def score_in_tenths(self) -> int:
        # Rank in integer tenths so mathematically equal scores stay tied.
        return 5 * self.views_24h + 3 * self.likes_24h + 2 * self.comments_24h


class RankedTopic(BaseModel):
    id: str
    title: str
    trend_score: float


topic_list = TypeAdapter(list[Topic])
app = FastAPI()


def load_topics(path: Path) -> list[Topic]:
    return topic_list.validate_python(json.loads(path.read_text(encoding="utf-8")))


@app.get("/api/trends")
def get_trends() -> list[RankedTopic]:
    try:
        topics = load_topics(DATASET_PATH)
    except (OSError, UnicodeError, json.JSONDecodeError, ValidationError) as exc:
        # Keep filesystem paths and validation details out of the API response.
        raise HTTPException(status_code=500, detail="Could not load trending topics") from exc

    # Python's stable sort preserves dataset order when scores tie.
    ranked = sorted(topics, key=Topic.score_in_tenths, reverse=True)
    return [
        RankedTopic(id=topic.id, title=topic.title, trend_score=topic.score_in_tenths() / 10)
        for topic in ranked
    ]
