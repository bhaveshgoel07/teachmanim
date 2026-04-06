from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel


class JobCreate(BaseModel):
    topic: str
    target_audience: str = "general"
    duration_minutes: float = 2.0
    quality: str = "medium"


class StepOutputOut(BaseModel):
    id: int
    step_name: str
    status: str
    text_content: Optional[str] = None
    file_path: Optional[str] = None
    metadata_json: Optional[str] = None
    attempt_number: int
    created_at: datetime

    model_config = {"from_attributes": True}


class JobOut(BaseModel):
    id: str
    topic: str
    target_audience: str
    duration_minutes: float
    quality: str
    status: str
    current_step: Optional[str] = None
    error_message: Optional[str] = None
    final_video_path: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    step_outputs: list[StepOutputOut] = []

    model_config = {"from_attributes": True}


class JobListOut(BaseModel):
    id: str
    topic: str
    status: str
    current_step: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class StepRegenerateRequest(BaseModel):
    feedback: Optional[str] = None
    edited_content: Optional[str] = None


class WSMessage(BaseModel):
    event: str
    step: Optional[str] = None
    progress: Optional[float] = None
    message: Optional[str] = None
    data: Optional[dict[str, Any]] = None
