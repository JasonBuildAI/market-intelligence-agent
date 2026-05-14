import axios, { AxiosInstance, AxiosResponse } from 'axios';
import {
  Task,
  TaskCreate,
  AgentExecution,
  Report,
  ReportCreate,
  DAGNode,
  DAGEdge,
  ApiResponse,
  TaskStatus,
  AgentStatus,
} from '../types';

const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000/api/v1';

const apiClient: AxiosInstance = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
});

apiClient.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

apiClient.interceptors.response.use(
  (response: AxiosResponse) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('token');
      window.location.href = '/login';
    }
    return Promise.reject(error);
  }
);

export const taskApi = {
  getTasks: (skip = 0, limit = 100): Promise<AxiosResponse<ApiResponse<Task[]>>> =>
    apiClient.get('/tasks', { params: { skip, limit } }),

  getTask: (id: string): Promise<AxiosResponse<ApiResponse<Task>>> =>
    apiClient.get(`/tasks/${id}`),

  createTask: (data: TaskCreate): Promise<AxiosResponse<ApiResponse<Task>>> =>
    apiClient.post('/tasks', data),

  updateTask: (id: string, data: Partial<Task>): Promise<AxiosResponse<ApiResponse<Task>>> =>
    apiClient.put(`/tasks/${id}`, data),

  deleteTask: (id: string): Promise<AxiosResponse<ApiResponse<void>>> =>
    apiClient.delete(`/tasks/${id}`),

  startTask: (id: string): Promise<AxiosResponse<ApiResponse<Task>>> =>
    apiClient.post(`/tasks/${id}/start`),

  cancelTask: (id: string): Promise<AxiosResponse<ApiResponse<Task>>> =>
    apiClient.post(`/tasks/${id}/cancel`),

  getTaskDAG: (id: string): Promise<AxiosResponse<ApiResponse<{ nodes: DAGNode[]; edges: DAGEdge[] }>>> =>
    apiClient.get(`/tasks/${id}/dag`),
};

export const agentApi = {
  getExecutions: (taskId?: string, skip = 0, limit = 100): Promise<AxiosResponse<ApiResponse<AgentExecution[]>>> =>
    apiClient.get('/agents/executions', { params: { task_id: taskId, skip, limit } }),

  getExecution: (id: string): Promise<AxiosResponse<ApiResponse<AgentExecution>>> =>
    apiClient.get(`/agents/executions/${id}`),

  getExecutionLogs: (id: string): Promise<AxiosResponse<ApiResponse<string[]>>> =>
    apiClient.get(`/agents/executions/${id}/logs`),

  retryExecution: (id: string): Promise<AxiosResponse<ApiResponse<AgentExecution>>> =>
    apiClient.post(`/agents/executions/${id}/retry`),
};

export const reportApi = {
  getReports: (taskId?: string, skip = 0, limit = 100): Promise<AxiosResponse<ApiResponse<Report[]>>> =>
    apiClient.get('/reports', { params: { task_id: taskId, skip, limit } }),

  getReport: (id: string): Promise<AxiosResponse<ApiResponse<Report>>> =>
    apiClient.get(`/reports/${id}`),

  createReport: (data: ReportCreate): Promise<AxiosResponse<ApiResponse<Report>>> =>
    apiClient.post('/reports', data),

  updateReport: (id: string, data: Partial<Report>): Promise<AxiosResponse<ApiResponse<Report>>> =>
    apiClient.put(`/reports/${id}`, data),

  deleteReport: (id: string): Promise<AxiosResponse<ApiResponse<void>>> =>
    apiClient.delete(`/reports/${id}`),

  exportReport: (id: string, format: 'pdf' | 'docx' | 'markdown'): Promise<AxiosResponse<Blob>> =>
    apiClient.get(`/reports/${id}/export`, {
      params: { format },
      responseType: 'blob',
    }),
};

export const dashboardApi = {
  getStats: (): Promise<AxiosResponse<ApiResponse<{
    totalTasks: number;
    activeTasks: number;
    completedTasks: number;
    totalReports: number;
    agentExecutions: number;
  }>>> =>
    apiClient.get('/dashboard/stats'),

  getRecentTasks: (limit = 5): Promise<AxiosResponse<ApiResponse<Task[]>>> =>
    apiClient.get('/dashboard/recent-tasks', { params: { limit } }),

  getRecentExecutions: (limit = 10): Promise<AxiosResponse<ApiResponse<AgentExecution[]>>> =>
    apiClient.get('/dashboard/recent-executions', { params: { limit } }),
};

// 统一的 API 对象
export const api = {
  get: apiClient.get.bind(apiClient),
  post: apiClient.post.bind(apiClient),
  put: apiClient.put.bind(apiClient),
  delete: apiClient.delete.bind(apiClient),
};

export default apiClient;
