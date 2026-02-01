"""
AI-powered task breakdown API using OpenAI.
"""
import os
import json
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from openai import OpenAI

from app.database import get_db
from app.models import Task
from app.schemas import (
    AIBreakdownRequest,
    AIBreakdownResponse,
    AIGenerateRequest,
    AIGenerateResponse,
    TaskResponse,
)

router = APIRouter(prefix="/ai", tags=["ai"])


def get_openai_client() -> OpenAI:
    """Get OpenAI client with API key from environment."""
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="OpenAI API key not configured. Set OPENAI_API_KEY environment variable."
        )
    return OpenAI(api_key=api_key)


def generate_subtasks_with_ai(task_text: str, num_subtasks: int, client: OpenAI) -> List[str]:
    """Use OpenAI to generate subtasks for a given task."""
    prompt = f"""タスクを具体的なサブタスクに分解してください。

タスク: {task_text}

{num_subtasks}個のサブタスクを生成してください。
各サブタスクは具体的で実行可能なものにしてください。

JSON形式で回答してください:
{{"subtasks": ["サブタスク1", "サブタスク2", ...]}}
"""

    try:
        response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {
                    "role": "system",
                    "content": "あなたはタスク管理の専門家です。タスクを具体的で実行可能なサブタスクに分解する手助けをします。"
                },
                {"role": "user", "content": prompt}
            ],
            temperature=0.7,
            max_tokens=1000,
            response_format={"type": "json_object"}
        )

        result = json.loads(response.choices[0].message.content)
        return result.get("subtasks", [])[:num_subtasks]

    except json.JSONDecodeError:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to parse AI response"
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"OpenAI API error: {str(e)}"
        )


@router.post("/breakdown", response_model=AIBreakdownResponse)
def breakdown_task(
    request: AIBreakdownRequest,
    db: Session = Depends(get_db)
):
    """
    Break down an existing task into subtasks using AI.

    - **task_id**: ID of the task to break down
    - **num_subtasks**: Number of subtasks to generate (1-10, default 3)

    The generated subtasks will be automatically created as children of the specified task.
    """
    # Get the task
    task = db.query(Task).filter(Task.id == request.task_id).first()
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Task with ID {request.task_id} not found"
        )

    # Get OpenAI client
    client = get_openai_client()

    # Generate subtasks
    subtask_texts = generate_subtasks_with_ai(task.text, request.num_subtasks, client)

    if not subtask_texts:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="AI failed to generate subtasks"
        )

    # Create subtasks in database
    created_subtasks = []
    new_subtask_ids = []

    for subtask_text in subtask_texts:
        subtask = Task(
            text=subtask_text,
            parent_id=task.id,
            level=task.level + 1,
            completed=False,
            expanded=True,
            subtasks_order=[]
        )
        db.add(subtask)
        db.flush()  # Get the ID
        created_subtasks.append(subtask)
        new_subtask_ids.append(subtask.id)

    # Update parent's subtasks_order
    current_order = task.subtasks_order or []
    task.subtasks_order = current_order + new_subtask_ids

    db.commit()

    # Refresh to get final state
    for subtask in created_subtasks:
        db.refresh(subtask)

    return AIBreakdownResponse(
        original_task_id=task.id,
        subtasks=[TaskResponse.model_validate(st) for st in created_subtasks],
        message=f"Successfully created {len(created_subtasks)} subtasks"
    )


@router.post("/generate", response_model=AIGenerateResponse)
def generate_subtasks(request: AIGenerateRequest):
    """
    Generate subtask suggestions for a task text (without creating them).

    - **text**: Task description to break down
    - **num_subtasks**: Number of subtasks to generate (1-10, default 3)

    Returns a list of suggested subtask texts without saving to database.
    Useful for preview before creating tasks.
    """
    # Get OpenAI client
    client = get_openai_client()

    # Generate subtasks
    subtask_texts = generate_subtasks_with_ai(request.text, request.num_subtasks, client)

    if not subtask_texts:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="AI failed to generate subtasks"
        )

    return AIGenerateResponse(
        subtasks=subtask_texts,
        message=f"Generated {len(subtask_texts)} subtask suggestions"
    )


@router.get("/status")
def check_ai_status():
    """
    Check if OpenAI API is configured and accessible.
    """
    api_key = os.getenv("OPENAI_API_KEY")

    if not api_key:
        return {
            "configured": False,
            "message": "OPENAI_API_KEY environment variable not set"
        }

    # Check if key looks valid (starts with sk-)
    if not api_key.startswith("sk-"):
        return {
            "configured": True,
            "valid_format": False,
            "message": "API key format may be invalid"
        }

    return {
        "configured": True,
        "valid_format": True,
        "message": "OpenAI API key is configured"
    }
