"""
Pydantic schemas for request/response validation.
"""
from typing import Optional, List
from pydantic import BaseModel, Field


# ============== Task Schemas ==============

class TaskBase(BaseModel):
    """Base schema for task data."""
    text: str = Field(..., max_length=200, description="Task description")
    completed: bool = Field(default=False, description="Task completion status")
    level: int = Field(default=0, ge=0, description="Hierarchy level")
    parent_id: Optional[int] = Field(default=None, description="Parent task ID")
    expanded: bool = Field(default=True, description="UI expansion state")
    subtasks_order: List[int] = Field(default_factory=list, description="Ordered subtask IDs")


class TaskCreate(BaseModel):
    """Schema for creating a new task."""
    text: str = Field(..., max_length=200, description="Task description")
    parent_id: Optional[int] = Field(default=None, description="Parent task ID")


class TaskUpdate(BaseModel):
    """Schema for updating an existing task."""
    text: Optional[str] = Field(None, max_length=200, description="Task description")
    completed: Optional[bool] = Field(None, description="Task completion status")
    expanded: Optional[bool] = Field(None, description="UI expansion state")
    subtasks_order: Optional[List[int]] = Field(None, description="Ordered subtask IDs")


class TaskResponse(TaskBase):
    """Schema for task response with ID."""
    id: int

    class Config:
        from_attributes = True


class TaskTreeResponse(BaseModel):
    """Schema for hierarchical task tree response."""
    id: int
    text: str
    completed: bool
    level: int
    parent_id: Optional[int]
    expanded: bool
    subtasks_order: List[int]
    subtasks: List["TaskTreeResponse"] = []

    class Config:
        from_attributes = True


# ============== AI Schemas ==============

class AIBreakdownRequest(BaseModel):
    """Schema for AI task breakdown request."""
    task_id: int = Field(..., description="ID of the task to break down")
    num_subtasks: int = Field(default=3, ge=1, le=10, description="Number of subtasks to generate")


class AIBreakdownResponse(BaseModel):
    """Schema for AI task breakdown response."""
    original_task_id: int
    subtasks: List[TaskResponse]
    message: str


class AIGenerateRequest(BaseModel):
    """Schema for AI task generation from text."""
    text: str = Field(..., max_length=500, description="Task description to break down")
    num_subtasks: int = Field(default=3, ge=1, le=10, description="Number of subtasks to generate")


class AIGenerateResponse(BaseModel):
    """Schema for AI task generation response."""
    subtasks: List[str]
    message: str


# ============== Export Schemas ==============

class ExportRequest(BaseModel):
    """Schema for export request."""
    format: str = Field(..., pattern="^(json|excel|markdown)$", description="Export format")
    task_ids: Optional[List[int]] = Field(None, description="Specific task IDs to export (all if None)")


# ============== Common Schemas ==============

class MessageResponse(BaseModel):
    """Generic message response."""
    message: str
    success: bool = True


class ErrorResponse(BaseModel):
    """Error response schema."""
    detail: str
    error_code: Optional[str] = None


# Enable forward references for recursive model
TaskTreeResponse.model_rebuild()
