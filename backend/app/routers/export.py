"""
Export API for tasks in various formats (JSON, Excel, Markdown).
"""
import io
import json
from datetime import datetime
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill

from app.database import get_db
from app.models import Task

router = APIRouter(prefix="/export", tags=["export"])


# ============== Helper Functions ==============

def get_tasks_for_export(db: Session, task_ids: Optional[List[int]] = None) -> List[Task]:
    """Get tasks for export, either specific IDs or all tasks."""
    if task_ids:
        tasks = db.query(Task).filter(Task.id.in_(task_ids)).all()
        if len(tasks) != len(task_ids):
            found_ids = {t.id for t in tasks}
            missing_ids = [id_ for id_ in task_ids if id_ not in found_ids]
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Tasks not found: {missing_ids}"
            )
        return tasks
    return db.query(Task).all()


def build_task_tree_dict(task: Task, db: Session) -> dict:
    """Build a dictionary representation of task tree."""
    subtasks = db.query(Task).filter(Task.parent_id == task.id).all()

    # Sort by subtasks_order if available
    if task.subtasks_order:
        order_map = {id_: idx for idx, id_ in enumerate(task.subtasks_order)}
        subtasks.sort(key=lambda t: order_map.get(t.id, float('inf')))

    return {
        "id": task.id,
        "text": task.text,
        "completed": task.completed,
        "level": task.level,
        "subtasks": [build_task_tree_dict(st, db) for st in subtasks]
    }


def flatten_tasks_for_excel(task: Task, db: Session, rows: list, indent: int = 0):
    """Flatten task tree for Excel export."""
    rows.append({
        "id": task.id,
        "indent": indent,
        "text": task.text,
        "completed": "Yes" if task.completed else "No",
        "level": task.level,
        "parent_id": task.parent_id or ""
    })

    subtasks = db.query(Task).filter(Task.parent_id == task.id).all()
    if task.subtasks_order:
        order_map = {id_: idx for idx, id_ in enumerate(task.subtasks_order)}
        subtasks.sort(key=lambda t: order_map.get(t.id, float('inf')))

    for subtask in subtasks:
        flatten_tasks_for_excel(subtask, db, rows, indent + 1)


def task_to_markdown(task: Task, db: Session, level: int = 0) -> str:
    """Convert task tree to Markdown format."""
    indent = "  " * level
    checkbox = "[x]" if task.completed else "[ ]"
    lines = [f"{indent}- {checkbox} {task.text}"]

    subtasks = db.query(Task).filter(Task.parent_id == task.id).all()
    if task.subtasks_order:
        order_map = {id_: idx for idx, id_ in enumerate(task.subtasks_order)}
        subtasks.sort(key=lambda t: order_map.get(t.id, float('inf')))

    for subtask in subtasks:
        lines.append(task_to_markdown(subtask, db, level + 1))

    return "\n".join(lines)


# ============== Export Endpoints ==============

@router.get("/json")
def export_json(
    task_ids: Optional[str] = Query(None, description="Comma-separated task IDs"),
    tree: bool = Query(True, description="Export as tree structure"),
    db: Session = Depends(get_db)
):
    """
    Export tasks as JSON.

    - **task_ids**: Comma-separated list of task IDs (optional, exports all if not specified)
    - **tree**: If true, export as hierarchical tree; if false, flat list
    """
    # Parse task IDs
    ids = None
    if task_ids:
        try:
            ids = [int(id_.strip()) for id_ in task_ids.split(",")]
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid task_ids format. Use comma-separated integers."
            )

    if tree:
        # Export as tree structure
        if ids:
            tasks = get_tasks_for_export(db, ids)
            data = [build_task_tree_dict(t, db) for t in tasks if t.parent_id is None or t.id in ids]
        else:
            root_tasks = db.query(Task).filter(Task.parent_id.is_(None)).all()
            data = [build_task_tree_dict(t, db) for t in root_tasks]
    else:
        # Export as flat list
        tasks = get_tasks_for_export(db, ids)
        data = [
            {
                "id": t.id,
                "text": t.text,
                "completed": t.completed,
                "level": t.level,
                "parent_id": t.parent_id,
                "expanded": t.expanded,
                "subtasks_order": t.subtasks_order
            }
            for t in tasks
        ]

    # Create JSON response
    json_content = json.dumps(data, ensure_ascii=False, indent=2)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    return StreamingResponse(
        io.BytesIO(json_content.encode("utf-8")),
        media_type="application/json",
        headers={
            "Content-Disposition": f"attachment; filename=tasks_{timestamp}.json"
        }
    )


@router.get("/excel")
def export_excel(
    task_ids: Optional[str] = Query(None, description="Comma-separated task IDs"),
    db: Session = Depends(get_db)
):
    """
    Export tasks as Excel file (.xlsx).

    - **task_ids**: Comma-separated list of task IDs (optional, exports all if not specified)
    """
    # Parse task IDs
    ids = None
    if task_ids:
        try:
            ids = [int(id_.strip()) for id_ in task_ids.split(",")]
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid task_ids format. Use comma-separated integers."
            )

    # Create workbook
    wb = Workbook()
    ws = wb.active
    ws.title = "Tasks"

    # Header style
    header_font = Font(bold=True, color="FFFFFF")
    header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")

    # Headers
    headers = ["ID", "Task", "Completed", "Level", "Parent ID"]
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center")

    # Get tasks and flatten
    rows = []
    if ids:
        tasks = get_tasks_for_export(db, ids)
        for task in tasks:
            if task.parent_id is None or task.id in ids:
                flatten_tasks_for_excel(task, db, rows)
    else:
        root_tasks = db.query(Task).filter(Task.parent_id.is_(None)).all()
        for task in root_tasks:
            flatten_tasks_for_excel(task, db, rows)

    # Write data
    for row_idx, row_data in enumerate(rows, 2):
        ws.cell(row=row_idx, column=1, value=row_data["id"])

        # Add indentation to task text
        indent_str = "    " * row_data["indent"]
        ws.cell(row=row_idx, column=2, value=f"{indent_str}{row_data['text']}")

        # Completed status with color
        completed_cell = ws.cell(row=row_idx, column=3, value=row_data["completed"])
        if row_data["completed"] == "Yes":
            completed_cell.fill = PatternFill(start_color="C6EFCE", end_color="C6EFCE", fill_type="solid")

        ws.cell(row=row_idx, column=4, value=row_data["level"])
        ws.cell(row=row_idx, column=5, value=row_data["parent_id"])

    # Adjust column widths
    ws.column_dimensions["A"].width = 8
    ws.column_dimensions["B"].width = 60
    ws.column_dimensions["C"].width = 12
    ws.column_dimensions["D"].width = 8
    ws.column_dimensions["E"].width = 12

    # Save to buffer
    buffer = io.BytesIO()
    wb.save(buffer)
    buffer.seek(0)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    return StreamingResponse(
        buffer,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={
            "Content-Disposition": f"attachment; filename=tasks_{timestamp}.xlsx"
        }
    )


@router.get("/markdown")
def export_markdown(
    task_ids: Optional[str] = Query(None, description="Comma-separated task IDs"),
    db: Session = Depends(get_db)
):
    """
    Export tasks as Markdown file.

    - **task_ids**: Comma-separated list of task IDs (optional, exports all if not specified)

    Format uses checkboxes:
    - [x] Completed task
    - [ ] Incomplete task
    """
    # Parse task IDs
    ids = None
    if task_ids:
        try:
            ids = [int(id_.strip()) for id_ in task_ids.split(",")]
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid task_ids format. Use comma-separated integers."
            )

    # Build markdown content
    lines = ["# Task List", ""]
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    lines.append(f"*Exported on {timestamp}*")
    lines.append("")

    if ids:
        tasks = get_tasks_for_export(db, ids)
        for task in tasks:
            if task.parent_id is None or task.id in ids:
                lines.append(task_to_markdown(task, db))
    else:
        root_tasks = db.query(Task).filter(Task.parent_id.is_(None)).all()
        for task in root_tasks:
            lines.append(task_to_markdown(task, db))

    markdown_content = "\n".join(lines)
    timestamp_file = datetime.now().strftime("%Y%m%d_%H%M%S")

    return StreamingResponse(
        io.BytesIO(markdown_content.encode("utf-8")),
        media_type="text/markdown",
        headers={
            "Content-Disposition": f"attachment; filename=tasks_{timestamp_file}.md"
        }
    )
