'use client';

import { useState } from 'react';
import type { TaskTree } from '@/types/task';

// Level-based background colors (teal gradient)
const levelColors: Record<number, string> = {
  0: '',
  1: 'bg-teal-50',
  2: 'bg-teal-100',
  3: 'bg-teal-200',
};

interface TaskItemProps {
  task: TaskTree;
  onToggleComplete: (taskId: number) => Promise<void>;
  onToggleExpand: (taskId: number) => Promise<void>;
  onEdit: (taskId: number, newText: string) => Promise<void>;
  onDelete: (taskId: number) => Promise<void>;
  onAddSubtask: (parentId: number, text: string) => Promise<void>;
  onAIBreakdown: (taskId: number) => Promise<void>;
  isLoading?: boolean;
}

export default function TaskItem({
  task,
  onToggleComplete,
  onToggleExpand,
  onEdit,
  onDelete,
  onAddSubtask,
  onAIBreakdown,
  isLoading = false,
}: TaskItemProps) {
  const [isEditing, setIsEditing] = useState(false);
  const [editText, setEditText] = useState(task.text);
  const [isAddingSubtask, setIsAddingSubtask] = useState(false);
  const [newSubtaskText, setNewSubtaskText] = useState('');
  const [isProcessing, setIsProcessing] = useState(false);

  const bgColor = levelColors[task.level] ?? 'bg-teal-300';
  const hasSubtasks = task.subtasks && task.subtasks.length > 0;

  const handleToggleComplete = async () => {
    setIsProcessing(true);
    try {
      await onToggleComplete(task.id);
    } finally {
      setIsProcessing(false);
    }
  };

  const handleToggleExpand = async () => {
    if (hasSubtasks) {
      await onToggleExpand(task.id);
    }
  };

  const handleSaveEdit = async () => {
    if (editText.trim() && editText !== task.text) {
      setIsProcessing(true);
      try {
        await onEdit(task.id, editText.trim());
      } finally {
        setIsProcessing(false);
      }
    }
    setIsEditing(false);
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter') {
      handleSaveEdit();
    } else if (e.key === 'Escape') {
      setEditText(task.text);
      setIsEditing(false);
    }
  };

  const handleAddSubtask = async () => {
    if (newSubtaskText.trim()) {
      setIsProcessing(true);
      try {
        await onAddSubtask(task.id, newSubtaskText.trim());
        setNewSubtaskText('');
        setIsAddingSubtask(false);
      } finally {
        setIsProcessing(false);
      }
    }
  };

  const handleAIBreakdown = async () => {
    setIsProcessing(true);
    try {
      await onAIBreakdown(task.id);
    } finally {
      setIsProcessing(false);
    }
  };

  const handleDelete = async () => {
    if (confirm('このタスクを削除しますか？サブタスクも全て削除されます。')) {
      setIsProcessing(true);
      try {
        await onDelete(task.id);
      } finally {
        setIsProcessing(false);
      }
    }
  };

  return (
    <div className="task-enter">
      {/* Task item row */}
      <div
        className={`flex items-center gap-2 px-3 py-2 rounded-lg ${bgColor} hover:bg-opacity-80 transition-colors group`}
        style={{ marginLeft: `${task.level * 24}px` }}
      >
        {/* Expand/Collapse button */}
        <button
          onClick={handleToggleExpand}
          className={`w-5 h-5 flex items-center justify-center text-gray-400 hover:text-gray-600 ${
            !hasSubtasks ? 'invisible' : ''
          }`}
          disabled={isLoading}
        >
          <svg
            className={`w-4 h-4 expand-icon ${task.expanded ? 'expanded' : ''}`}
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M9 5l7 7-7 7"
            />
          </svg>
        </button>

        {/* Checkbox */}
        <input
          type="checkbox"
          checked={task.completed}
          onChange={handleToggleComplete}
          disabled={isProcessing || isLoading}
          className="cursor-pointer"
        />

        {/* Task text */}
        {isEditing ? (
          <input
            type="text"
            value={editText}
            onChange={(e) => setEditText(e.target.value)}
            onBlur={handleSaveEdit}
            onKeyDown={handleKeyDown}
            className="flex-1 px-2 py-1 border border-teal-300 rounded focus:outline-none focus:ring-2 focus:ring-teal-500"
            autoFocus
            maxLength={200}
          />
        ) : (
          <span
            className={`flex-1 cursor-pointer ${
              task.completed ? 'line-through text-gray-400' : 'text-gray-800'
            }`}
            onClick={() => setIsEditing(true)}
          >
            {task.text}
          </span>
        )}

        {/* Action buttons (visible on hover) */}
        <div className="flex items-center gap-1 opacity-0 group-hover:opacity-100 transition-opacity">
          {/* Add subtask button */}
          <button
            onClick={() => setIsAddingSubtask(true)}
            className="p-1 text-gray-400 hover:text-teal-600 rounded"
            title="サブタスクを追加"
            disabled={isProcessing || isLoading}
          >
            <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" />
            </svg>
          </button>

          {/* AI Breakdown button */}
          <button
            onClick={handleAIBreakdown}
            className="p-1 text-gray-400 hover:text-purple-600 rounded"
            title="AIで分解"
            disabled={isProcessing || isLoading}
          >
            <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M13 10V3L4 14h7v7l9-11h-7z"
              />
            </svg>
          </button>

          {/* Delete button */}
          <button
            onClick={handleDelete}
            className="p-1 text-gray-400 hover:text-red-600 rounded"
            title="削除"
            disabled={isProcessing || isLoading}
          >
            <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"
              />
            </svg>
          </button>
        </div>

        {/* Loading indicator */}
        {isProcessing && (
          <div className="animate-spin w-4 h-4 border-2 border-teal-500 border-t-transparent rounded-full" />
        )}
      </div>

      {/* Add subtask input */}
      {isAddingSubtask && (
        <div
          className="flex items-center gap-2 mt-1 px-3 py-2"
          style={{ marginLeft: `${(task.level + 1) * 24}px` }}
        >
          <input
            type="text"
            value={newSubtaskText}
            onChange={(e) => setNewSubtaskText(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === 'Enter') handleAddSubtask();
              if (e.key === 'Escape') {
                setNewSubtaskText('');
                setIsAddingSubtask(false);
              }
            }}
            placeholder="サブタスクを入力..."
            className="flex-1 px-3 py-1.5 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-teal-500"
            autoFocus
            maxLength={200}
          />
          <button
            onClick={handleAddSubtask}
            className="px-3 py-1.5 bg-teal-500 text-white rounded-lg hover:bg-teal-600 disabled:opacity-50"
            disabled={!newSubtaskText.trim() || isProcessing}
          >
            追加
          </button>
          <button
            onClick={() => {
              setNewSubtaskText('');
              setIsAddingSubtask(false);
            }}
            className="px-3 py-1.5 text-gray-500 hover:text-gray-700"
          >
            キャンセル
          </button>
        </div>
      )}

      {/* Subtasks */}
      {task.expanded && hasSubtasks && (
        <div className="mt-1 space-y-1">
          {task.subtasks.map((subtask) => (
            <TaskItem
              key={subtask.id}
              task={subtask}
              onToggleComplete={onToggleComplete}
              onToggleExpand={onToggleExpand}
              onEdit={onEdit}
              onDelete={onDelete}
              onAddSubtask={onAddSubtask}
              onAIBreakdown={onAIBreakdown}
              isLoading={isLoading}
            />
          ))}
        </div>
      )}
    </div>
  );
}
