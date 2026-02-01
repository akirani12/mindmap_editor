/**
 * Task type definitions for the Task Breaker application
 */

// Base task interface matching backend model
export interface Task {
  id: number;
  text: string;
  completed: boolean;
  level: number;
  parent_id: number | null;
  expanded: boolean;
  subtasks_order: number[];
}

// Task with nested subtasks for tree display
export interface TaskTree extends Task {
  subtasks: TaskTree[];
}

// Request types
export interface CreateTaskRequest {
  text: string;
  parent_id?: number | null;
}

export interface UpdateTaskRequest {
  text?: string;
  completed?: boolean;
  expanded?: boolean;
  subtasks_order?: number[];
}

export interface AIBreakdownRequest {
  task_id: number;
  num_subtasks?: number;
}

export interface AIGenerateRequest {
  text: string;
  num_subtasks?: number;
}

// Response types
export interface AIBreakdownResponse {
  original_task_id: number;
  subtasks: Task[];
  message: string;
}

export interface AIGenerateResponse {
  subtasks: string[];
  message: string;
}

export interface MessageResponse {
  message: string;
  success: boolean;
}

// API Error type
export interface ApiError {
  detail: string;
  error_code?: string;
}
