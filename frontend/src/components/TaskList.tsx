'use client';

import { useState, useEffect, useCallback } from 'react';
import type { TaskTree } from '@/types/task';
import {
  getTaskTree,
  createTask,
  updateTask,
  deleteTask,
  toggleTaskCompletion,
  breakdownTask,
  downloadExport,
  ApiException,
} from '@/lib/api';
import TaskItem from './TaskItem';

export default function TaskList() {
  const [tasks, setTasks] = useState<TaskTree[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [newTaskText, setNewTaskText] = useState('');
  const [isAddingTask, setIsAddingTask] = useState(false);

  // Fetch tasks from API
  const fetchTasks = useCallback(async () => {
    try {
      setError(null);
      const data = await getTaskTree();
      setTasks(data);
    } catch (err) {
      if (err instanceof ApiException) {
        setError(`API Error: ${err.detail}`);
      } else {
        setError('タスクの取得に失敗しました');
      }
      console.error('Failed to fetch tasks:', err);
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchTasks();
  }, [fetchTasks]);

  // Toggle task completion
  const handleToggleComplete = async (taskId: number) => {
    try {
      await toggleTaskCompletion(taskId);
      await fetchTasks();
    } catch (err) {
      console.error('Failed to toggle task:', err);
      setError('タスクの更新に失敗しました');
    }
  };

  // Toggle task expansion
  const handleToggleExpand = async (taskId: number) => {
    try {
      // Find the task and toggle its expanded state
      const findTask = (tasks: TaskTree[]): TaskTree | null => {
        for (const task of tasks) {
          if (task.id === taskId) return task;
          if (task.subtasks) {
            const found = findTask(task.subtasks);
            if (found) return found;
          }
        }
        return null;
      };

      const task = findTask(tasks);
      if (task) {
        await updateTask(taskId, { expanded: !task.expanded });
        await fetchTasks();
      }
    } catch (err) {
      console.error('Failed to toggle expand:', err);
    }
  };

  // Edit task text
  const handleEdit = async (taskId: number, newText: string) => {
    try {
      await updateTask(taskId, { text: newText });
      await fetchTasks();
    } catch (err) {
      console.error('Failed to edit task:', err);
      setError('タスクの編集に失敗しました');
    }
  };

  // Delete task
  const handleDelete = async (taskId: number) => {
    try {
      await deleteTask(taskId);
      await fetchTasks();
    } catch (err) {
      console.error('Failed to delete task:', err);
      setError('タスクの削除に失敗しました');
    }
  };

  // Add subtask
  const handleAddSubtask = async (parentId: number, text: string) => {
    try {
      await createTask({ text, parent_id: parentId });
      await fetchTasks();
    } catch (err) {
      console.error('Failed to add subtask:', err);
      setError('サブタスクの追加に失敗しました');
    }
  };

  // AI breakdown
  const handleAIBreakdown = async (taskId: number) => {
    try {
      setError(null);
      await breakdownTask({ task_id: taskId, num_subtasks: 3 });
      await fetchTasks();
    } catch (err) {
      if (err instanceof ApiException) {
        if (err.status === 503) {
          setError('OpenAI APIキーが設定されていません。バックエンドの.envファイルを確認してください。');
        } else {
          setError(`AI分解エラー: ${err.detail}`);
        }
      } else {
        setError('AIによるタスク分解に失敗しました');
      }
      console.error('Failed to breakdown task:', err);
    }
  };

  // Add new root task
  const handleAddRootTask = async () => {
    if (!newTaskText.trim()) return;

    setIsAddingTask(true);
    try {
      await createTask({ text: newTaskText.trim() });
      setNewTaskText('');
      await fetchTasks();
    } catch (err) {
      console.error('Failed to add task:', err);
      setError('タスクの追加に失敗しました');
    } finally {
      setIsAddingTask(false);
    }
  };

  // Handle export
  const handleExport = (format: 'json' | 'excel' | 'markdown') => {
    downloadExport(format);
  };

  if (isLoading) {
    return (
      <div className="flex justify-center items-center py-12">
        <div className="animate-spin w-8 h-8 border-4 border-teal-500 border-t-transparent rounded-full" />
      </div>
    );
  }

  return (
    <div className="space-y-4">
      {/* Error message */}
      {error && (
        <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-lg flex items-center justify-between">
          <span>{error}</span>
          <button
            onClick={() => setError(null)}
            className="text-red-500 hover:text-red-700"
          >
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>
      )}

      {/* Toolbar */}
      <div className="flex items-center justify-between bg-white rounded-lg shadow-sm p-4 border border-gray-200">
        {/* Add task input */}
        <div className="flex items-center gap-2 flex-1 max-w-xl">
          <input
            type="text"
            value={newTaskText}
            onChange={(e) => setNewTaskText(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && handleAddRootTask()}
            placeholder="新しいタスクを追加..."
            className="flex-1 px-4 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-teal-500"
            maxLength={200}
          />
          <button
            onClick={handleAddRootTask}
            disabled={!newTaskText.trim() || isAddingTask}
            className="px-4 py-2 bg-teal-500 text-white rounded-lg hover:bg-teal-600 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
          >
            追加
          </button>
        </div>

        {/* Export buttons */}
        <div className="flex items-center gap-2 ml-4">
          <span className="text-sm text-gray-500 mr-2">エクスポート:</span>
          <button
            onClick={() => handleExport('json')}
            className="px-3 py-1.5 text-sm border border-gray-300 rounded hover:bg-gray-50"
          >
            JSON
          </button>
          <button
            onClick={() => handleExport('excel')}
            className="px-3 py-1.5 text-sm border border-gray-300 rounded hover:bg-gray-50"
          >
            Excel
          </button>
          <button
            onClick={() => handleExport('markdown')}
            className="px-3 py-1.5 text-sm border border-gray-300 rounded hover:bg-gray-50"
          >
            Markdown
          </button>
        </div>
      </div>

      {/* Task list */}
      <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-4">
        {tasks.length === 0 ? (
          <div className="text-center py-12 text-gray-500">
            <svg
              className="w-16 h-16 mx-auto mb-4 text-gray-300"
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={1.5}
                d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2"
              />
            </svg>
            <p className="text-lg">タスクがありません</p>
            <p className="text-sm mt-1">上の入力欄から新しいタスクを追加してください</p>
          </div>
        ) : (
          <div className="space-y-1">
            {tasks.map((task) => (
              <TaskItem
                key={task.id}
                task={task}
                onToggleComplete={handleToggleComplete}
                onToggleExpand={handleToggleExpand}
                onEdit={handleEdit}
                onDelete={handleDelete}
                onAddSubtask={handleAddSubtask}
                onAIBreakdown={handleAIBreakdown}
                isLoading={isLoading}
              />
            ))}
          </div>
        )}
      </div>

      {/* Stats */}
      {tasks.length > 0 && (
        <div className="text-sm text-gray-500 text-right">
          {countTasks(tasks)} タスク
        </div>
      )}
    </div>
  );
}

// Helper function to count all tasks including subtasks
function countTasks(tasks: TaskTree[]): number {
  return tasks.reduce((count, task) => {
    return count + 1 + (task.subtasks ? countTasks(task.subtasks) : 0);
  }, 0);
}
