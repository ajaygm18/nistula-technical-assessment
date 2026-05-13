from uuid import UUID

from pydantic import BaseModel, Field

from app.core.constants import Action, QueryType

# separated response and request pydantic models in different files.
class DraftResponse(BaseModel):
    message_id: UUID
    query_type: QueryType
    drafted_reply: str
    confidence_score: float = Field(..., ge=0.0, le=1.0)
    action: Action
