"""
Task CRUD API endpoints.
"""
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Task
from app.schemas import (
    TaskCreate,
    TaskUpdate,
    TaskResponse,
    TaskTreeResponse,
    MessageResponse,
)

router = APIRouter(prefix="/tasks", tags=["tasks"])


# ============== Helper Functions ==============

def get_task_or_404(db: Session, task_id: int) -> Task:
    """Get a task by ID or raise 404 error."""
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Task with ID {task_id} not found"
        )
    return task


def build_task_tree(task: Task, db: Session) -> dict:
    """Recursively build a task tree structure."""
    subtasks = db.query(Task).filter(Task.parent_id == task.id).all()

    # Sort subtasks according to subtasks_order if available
    if task.subtasks_order:
        order_map = {id_: idx for idx, id_ in enumerate(task.subtasks_order)}
        subtasks.sort(key=lambda t: order_map.get(t.id, float('inf')))

    return {
        "id": task.id,
        "text": task.text,
        "completed": task.completed,
        "level": task.level,
        "parent_id": task.parent_id,
        "expanded": task.expanded,
        "subtasks_order": task.subtasks_order or [],
        "subtasks": [build_task_tree(st, db) for st in subtasks]
    }


def update_completion_recursive(db: Session, task: Task, completed: bool):
    """Recursively update completion status for task and all subtasks."""
    task.completed = completed
    subtasks = db.query(Task).filter(Task.parent_id == task.id).all()
    for subtask in subtasks:
        update_completion_recursive(db, subtask, completed)


# ============== CRUD Endpoints ==============

@router.get("", response_model=List[TaskResponse])
def list_tasks(
    parent_id: Optional[int] = None,
    db: Session = Depends(get_db)
):
    """
    List all tasks, optionally filtered by parent_id.

    - **parent_id**: Filter by parent task ID (None for root tasks)
    """
    query = db.query(Task)
    if parent_id is not None:
        query = query.filter(Task.parent_id == parent_id)
    else:
        query = query.filter(Task.parent_id.is_(None))
    return query.all()


@router.get("/all", response_model=List[TaskResponse])
def list_all_tasks(db: Session = Depends(get_db)):
    """List all tasks without filtering."""
    return db.query(Task).all()


@router.get("/tree", response_model=List[TaskTreeResponse])
def get_task_tree(db: Session = Depends(get_db)):
    """
    Get all tasks as a hierarchical tree structure.
    Returns root tasks with nested subtasks.
    """
    root_tasks = db.query(Task).filter(Task.parent_id.is_(None)).all()
    return [build_task_tree(task, db) for task in root_tasks]


@router.get("/{task_id}", response_model=TaskResponse)
def get_task(task_id: int, db: Session = Depends(get_db)):
    """Get a specific task by ID."""
    return get_task_or_404(db, task_id)


@router.get("/{task_id}/tree", response_model=TaskTreeResponse)
def get_task_subtree(task_id: int, db: Session = Depends(get_db)):
    """Get a specific task with its full subtask tree."""
    task = get_task_or_404(db, task_id)
    return build_task_tree(task, db)


@router.post("", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
def create_task(task_data: TaskCreate, db: Session = Depends(get_db)):
    """
    Create a new task.

    - **text**: Task description (required, max 200 chars)
    - **parent_id**: Parent task ID for subtasks (optional)
    """
    # Determine level based on parent
    level = 0
    if task_data.parent_id is not None:
        parent = get_task_or_404(db, task_data.parent_id)
        level = parent.level + 1

    # Create task
    task = Task(
        text=task_data.text,
        parent_id=task_data.parent_id,
        level=level,
        completed=False,
        expanded=True,
        subtasks_order=[]
    )
    db.add(task)
    db.commit()
    db.refresh(task)

    # Update parent's subtasks_order
    if task_data.parent_id is not None:
        parent = db.query(Task).filter(Task.id == task_data.parent_id).first()
        if parent:
            order = parent.subtasks_order or []
            order.append(task.id)
            parent.subtasks_order = order
            db.commit()

    return task


@router.put("/{task_id}", response_model=TaskResponse)
def update_task(
    task_id: int,
    task_data: TaskUpdate,
    db: Session = Depends(get_db)
):
    """
    Update an existing task.

    - **text**: New task description
    - **completed**: Completion status (cascades to subtasks)
    - **expanded**: UI expansion state
    - **subtasks_order**: Reorder subtasks
    """
    task = get_task_or_404(db, task_id)

    # Update fields if provided
    if task_data.text is not None:
        task.text = task_data.text

    if task_data.expanded is not None:
        task.expanded = task_data.expanded

    if task_data.subtasks_order is not None:
        task.subtasks_order = task_data.subtasks_order

    # Handle completion status with cascade
    if task_data.completed is not None:
        update_completion_recursive(db, task, task_data.completed)

    db.commit()
    db.refresh(task)
    return task


@router.delete("/{task_id}", response_model=MessageResponse)
def delete_task(task_id: int, db: Session = Depends(get_db)):
    """
    Delete a task and all its subtasks.
    Also removes the task from parent's subtasks_order.
    """
    task = get_task_or_404(db, task_id)

    # Remove from parent's subtasks_order
    if task.parent_id is not None:
        parent = db.query(Task).filter(Task.id == task.parent_id).first()
        if parent and parent.subtasks_order:
            order = [id_ for id_ in parent.subtasks_order if id_ != task_id]
            parent.subtasks_order = order

    # Delete task (cascade will handle subtasks)
    db.delete(task)
    db.commit()

    return MessageResponse(message=f"Task {task_id} deleted successfully")


@router.post("/{task_id}/toggle", response_model=TaskResponse)
def toggle_task_completion(task_id: int, db: Session = Depends(get_db)):
    """Toggle the completion status of a task and its subtasks."""
    task = get_task_or_404(db, task_id)
    new_status = not task.completed
    update_completion_recursive(db, task, new_status)
    db.commit()
    db.refresh(task)
    return task


@router.post("/{task_id}/move", response_model=TaskResponse)
def move_task(
    task_id: int,
    new_parent_id: Optional[int] = None,
    db: Session = Depends(get_db)
):
    """
    Move a task to a new parent.

    - **new_parent_id**: New parent task ID (None for root level)
    """
    task = get_task_or_404(db, task_id)

    # Prevent moving to self or descendant
    if new_parent_id is not None:
        if new_parent_id == task_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot move task to itself"
            )

        # Check if new_parent is a descendant of task
        def is_descendant(parent_id: int, check_id: int) -> bool:
            subtasks = db.query(Task).filter(Task.parent_id == parent_id).all()
            for st in subtasks:
                if st.id == check_id or is_descendant(st.id, check_id):
                    return True
            return False

        if is_descendant(task_id, new_parent_id):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot move task to its own descendant"
            )

    # Remove from old parent's subtasks_order
    if task.parent_id is not None:
        old_parent = db.query(Task).filter(Task.id == task.parent_id).first()
        if old_parent and old_parent.subtasks_order:
            order = [id_ for id_ in old_parent.subtasks_order if id_ != task_id]
            old_parent.subtasks_order = order

    # Update task's parent and level
    old_level = task.level
    if new_parent_id is not None:
        new_parent = get_task_or_404(db, new_parent_id)
        task.parent_id = new_parent_id
        task.level = new_parent.level + 1

        # Add to new parent's subtasks_order
        order = new_parent.subtasks_order or []
        order.append(task_id)
        new_parent.subtasks_order = order
    else:
        task.parent_id = None
        task.level = 0

    # Update levels of all descendants
    level_diff = task.level - old_level

    def update_descendant_levels(parent_id: int):
        subtasks = db.query(Task).filter(Task.parent_id == parent_id).all()
        for st in subtasks:
            st.level += level_diff
            update_descendant_levels(st.id)

    update_descendant_levels(task_id)

    db.commit()
    db.refresh(task)
    return task
