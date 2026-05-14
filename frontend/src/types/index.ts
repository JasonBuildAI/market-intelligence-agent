export type TaskStatus = 'pending' | 'running' | 'completed' | 'failed' | 'cancelled';
export type AgentStatus = 'pending' | 'running' | 'completed' | 'failed' | 'retrying';
export type AgentType = 'coordinator' | 'researcher' | 'analyst' | 'writer' | 'reviewer';

export interface Task {
  id: string;
  name: string;
  description: string;
  targetCompany: string;
  competitors: string[];
  analysisDimensions: string[];
  status: TaskStatus;
  createdAt: string;
  updatedAt: string;
  startedAt?: string;
  completedAt?: string;
  progress: number;
  currentStep?: string;
  errorMessage?: string;
  dagConfig?: DAGConfig;
}

export interface TaskCreate {
  name: string;
  description: string;
  targetCompany: string;
  competitors: string[];
  analysisDimensions: string[];
}

export interface DAGConfig {
  nodes: DAGNode[];
  edges: DAGEdge[];
}

export interface DAGNode {
  id: string;
  type: AgentType;
  label: string;
  description?: string;
  position?: { x: number; y: number };
  data?: Record<string, any>;
}

export interface DAGEdge {
  id: string;
  source: string;
  target: string;
  label?: string;
  type?: 'default' | 'smoothstep' | 'step' | 'straight';
}

export interface AgentExecution {
  id: string;
  taskId: string;
  agentType: AgentType;
  agentName: string;
  status: AgentStatus;
  input: Record<string, any>;
  output?: Record<string, any>;
  logs: string[];
  startedAt?: string;
  completedAt?: string;
  retryCount: number;
  maxRetries: number;
  parentExecutionIds?: string[];
  childExecutionIds?: string[];
}

export interface Report {
  id: string;
  taskId: string;
  title: string;
  content: string;
  summary: string;
  keyFindings: KeyFinding[];
  competitiveMatrix: CompetitiveMatrix;
  charts: ChartData[];
  createdAt: string;
  updatedAt: string;
  generatedBy: string;
  version: number;
}

export interface ReportCreate {
  taskId: string;
  title: string;
  content: string;
  summary: string;
  keyFindings: KeyFinding[];
  competitiveMatrix: CompetitiveMatrix;
  charts: ChartData[];
}

export interface KeyFinding {
  id: string;
  category: string;
  title: string;
  description: string;
  impact: 'high' | 'medium' | 'low';
  evidence: string[];
}

export interface CompetitiveMatrix {
  dimensions: string[];
  competitors: CompetitorScore[];
}

export interface CompetitorScore {
  name: string;
  scores: Record<string, number>;
  overallScore: number;
}

export interface ChartData {
  id: string;
  type: 'bar' | 'line' | 'pie' | 'radar' | 'scatter';
  title: string;
  data: any[];
  config?: Record<string, any>;
}

export interface ApiResponse<T> {
  success: boolean;
  data: T;
  message?: string;
  error?: string;
}

export interface PaginationParams {
  page: number;
  pageSize: number;
}

export interface FilterParams {
  status?: TaskStatus;
  agentType?: AgentType;
  startDate?: string;
  endDate?: string;
  search?: string;
}

export interface WebSocketMessage {
  type: 'task_update' | 'agent_update' | 'execution_log' | 'report_ready';
  payload: any;
  timestamp: string;
}

export interface User {
  id: string;
  username: string;
  email: string;
  role: 'admin' | 'user' | 'viewer';
  createdAt: string;
}

export interface Notification {
  id: string;
  type: 'info' | 'success' | 'warning' | 'error';
  title: string;
  message: string;
  read: boolean;
  createdAt: string;
  link?: string;
}
