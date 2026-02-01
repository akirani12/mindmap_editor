/**
 * API client for Task Breaker backend
 */
import type {
  Task,
  TaskTree,
  CreateTaskRequest,
  UpdateTaskRequest,
  AIBreakdownRequest,
  AIBreakdownResponse,
  MessageResponse,
  ApiError,
} from '@/types/task';

// Backend API base URL
const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

/**
 * Custom error class for API errors
 */
export class ApiException extends Error {
  constructor(
    public status: number,
    public detail: string,
    public errorCode?: string
  ) {
    super(detail);
    this.name = 'ApiException';
  }
}

/**
 * Generic fetch wrapper with error handling
 */
async function fetchApi<T>(
  endpoint: string,
  options: RequestInit = {}
): Promise<T> {
  const url = `${API_BASE_URL}${endpoint}`;

  const defaultHeaders: HeadersInit = {
    'Content-Type': 'application/json',
  };

  const response = await fetch(url, {
    ...options,
    headers: {
      ...defaultHeaders,
      ...options.headers,
    },
  });

  if (!response.ok) {
    let errorDetail = `HTTP error ${response.status}`;
    try {
      const errorData: ApiError = await response.json();
      errorDetail = errorData.detail || errorDetail;
    } catch {
      // Ignore JSON parse errors
    }
    throw new ApiException(response.status, errorDetail);
  }

  // Handle 204 No Content
  if (response.status === 204) {
    return {} as T;
  }

  return response.json();
}

// ============== Task API ==============

/**
 * Get all tasks as a flat list
 */
export async function getAllTasks(): Promise<Task[]> {
  return fetchApi<Task[]>('/api/tasks/all');
}

/**
 * Get root tasks (tasks without parent)
 */
export async function getRootTasks(): Promise<Task[]> {
  return fetchApi<Task[]>('/api/tasks');
}

/**
 * Get tasks as a hierarchical tree structure
 */
export async function getTaskTree(): Promise<TaskTree[]> {
  return fetchApi<TaskTree[]>('/api/tasks/tree');
}

/**
 * Get a single task by ID
 */
export async function getTask(taskId: number): Promise<Task> {
  return fetchApi<Task>(`/api/tasks/${taskId}`);
}

/**
 * Get a task with its full subtask tree
 */
export async function getTaskSubtree(taskId: number): Promise<TaskTree> {
  return fetchApi<TaskTree>(`/api/tasks/${taskId}/tree`);
}

/**
 * Create a new task
 */
export async function createTask(data: CreateTaskRequest): Promise<Task> {
  return fetchApi<Task>('/api/tasks', {
    method: 'POST',
    body: JSON.stringify(data),
  });
}

/**
 * Update an existing task
 */
export async function updateTask(
  taskId: number,
  data: UpdateTaskRequest
): Promise<Task> {
  return fetchApi<Task>(`/api/tasks/${taskId}`, {
    method: 'PUT',
    body: JSON.stringify(data),
  });
}

/**
 * Delete a task and all its subtasks
 */
export async function deleteTask(taskId: number): Promise<MessageResponse> {
  return fetchApi<MessageResponse>(`/api/tasks/${taskId}`, {
    method: 'DELETE',
  });
}

/**
 * Toggle task completion status
 */
export async function toggleTaskCompletion(taskId: number): Promise<Task> {
  return fetchApi<Task>(`/api/tasks/${taskId}/toggle`, {
    method: 'POST',
  });
}

/**
 * Move a task to a new parent
 */
export async function moveTask(
  taskId: number,
  newParentId: number | null
): Promise<Task> {
  const params = newParentId !== null ? `?new_parent_id=${newParentId}` : '';
  return fetchApi<Task>(`/api/tasks/${taskId}/move${params}`, {
    method: 'POST',
  });
}

// ============== AI API ==============

/**
 * Break down a task into subtasks using AI
 */
export async function breakdownTask(
  data: AIBreakdownRequest
): Promise<AIBreakdownResponse> {
  return fetchApi<AIBreakdownResponse>('/api/ai/breakdown', {
    method: 'POST',
    body: JSON.stringify(data),
  });
}

/**
 * Check AI API status
 */
export async function checkAIStatus(): Promise<{
  configured: boolean;
  valid_format?: boolean;
  message: string;
}> {
  return fetchApi('/api/ai/status');
}

// ============== Export API ==============

/**
 * Get export download URL
 */
export function getExportUrl(
  format: 'json' | 'excel' | 'markdown',
  taskIds?: number[]
): string {
  let url = `${API_BASE_URL}/api/export/${format}`;
  if (taskIds && taskIds.length > 0) {
    url += `?task_ids=${taskIds.join(',')}`;
  }
  return url;
}

/**
 * Trigger file download for export
 */
export function downloadExport(
  format: 'json' | 'excel' | 'markdown',
  taskIds?: number[]
): void {
  const url = getExportUrl(format, taskIds);
  window.open(url, '_blank');
}
