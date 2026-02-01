"""
SQLAlchemy ORM models for the Task Management application.
"""
from sqlalchemy import Column, Integer, String, Boolean, ForeignKey, JSON
from sqlalchemy.orm import relationship
from app.database import Base


class Task(Base):
    """
    Task model representing a hierarchical task structure.

    Attributes:
        id: Primary key
        text: Task description (max 200 characters)
        completed: Whether the task is completed
        level: Hierarchy level (0 = root, 1 = first level subtask, etc.)
        parent_id: Reference to parent task (nullable for root tasks)
        expanded: UI state for tree expansion
        subtasks_order: JSON array of subtask IDs for ordering
    """
    __tablename__ = "tasks"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    text = Column(String(200), nullable=False)
    completed = Column(Boolean, default=False, nullable=False)
    level = Column(Integer, default=0, nullable=False)
    parent_id = Column(Integer, ForeignKey("tasks.id", ondelete="CASCADE"), nullable=True)
    expanded = Column(Boolean, default=True, nullable=False)
    subtasks_order = Column(JSON, default=list, nullable=False)

    # Self-referential relationship for parent-child hierarchy
    parent = relationship(
        "Task",
        remote_side=[id],
        back_populates="subtasks",
        foreign_keys=[parent_id]
    )
    subtasks = relationship(
        "Task",
        back_populates="parent",
        cascade="all, delete-orphan",
        foreign_keys=[parent_id]
    )

    def __repr__(self):
        return f"<Task(id={self.id}, text='{self.text[:30]}...', level={self.level})>"
