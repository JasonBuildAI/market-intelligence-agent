import React, { useState, useEffect } from 'react';
import {
  Card,
  Descriptions,
  Steps,
  Timeline,
  Table,
  Tag,
  Space,
  Button,
  Spin,
  Empty,
  Collapse,
  Badge,
  Modal,
  Tree,
} from 'antd';
import {
  CheckCircleOutlined,
  CloseCircleOutlined,
  ClockCircleOutlined,
  LoadingOutlined,
  FileTextOutlined,
  RobotOutlined,
  SearchOutlined,
  EditOutlined,
  AuditOutlined,
  EyeOutlined,
} from '@ant-design/icons';
import { api } from '../services/api';

const { Panel } = Collapse;

interface TaskDetail {
  id: number;
  name: string;
  status: string;
  competitors: string[];
  created_at: string;
  started_at?: string;
  completed_at?: string;
  report_id?: number;
  agent_executions?: AgentExecution[];
  trace?: any;
}

interface AgentExecution {
  id: number;
  agent_type: string;
  agent_name: string;
  status: string;
  input_data: any;
  output_data: any;
  execution_time_ms: number;
  created_at: string;
}

interface TraceStep {
  step: string;
  timestamp: string;
  agent?: string;
  duration_ms?: number;
  details?: any;
  sources?: any[];
}

const TaskDetailPage: React.FC = () => {
  const [loading, setLoading] = useState(true);
  const [tasks, setTasks] = useState<TaskDetail[]>([]);
  const [selectedTask, setSelectedTask] = useState<TaskDetail | null>(null);
  const [agentExecutions, setAgentExecutions] = useState<AgentExecution[]>([]);
  const [traceSteps, setTraceSteps] = useState<TraceStep[]>([]);
  const [traceModalVisible, setTraceModalVisible] = useState(false);

  useEffect(() => {
    fetchTasks();
  }, []);

  const fetchTasks = async () => {
    setLoading(true);
    try {
      const response = await api.get('/tasks');
      setTasks(response.data.tasks || []);
    } catch (error) {
      console.error('获取任务失败:', error);
    } finally {
      setLoading(false);
    }
  };

  const fetchTaskDetail = async (taskId: number) => {
    try {
      const response = await api.get(`/tasks/${taskId}`);
      setSelectedTask(response.data);
      
      if (response.data.agent_executions) {
        setAgentExecutions(response.data.agent_executions);
        buildTraceSteps(response.data.agent_executions);
      }
    } catch (error) {
      console.error('获取任务详情失败:', error);
    }
  };

  const buildTraceSteps = (executions: AgentExecution[]) => {
    const steps: TraceStep[] = [];
    
    executions.forEach((exec) => {
      steps.push({
        step: exec.agent_type,
        timestamp: exec.created_at,
        agent: exec.agent_name,
        duration_ms: exec.execution_time_ms,
        details: {
          input: exec.input_data,
          output: exec.output_data,
        },
      });
    });
    
    setTraceSteps(steps);
  };

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'completed':
        return <CheckCircleOutlined style={{ color: '#52c41a' }} />;
      case 'failed':
        return <CloseCircleOutlined style={{ color: '#ff4d4f' }} />;
      case 'running':
        return <LoadingOutlined style={{ color: '#1890ff' }} />;
      default:
        return <ClockCircleOutlined style={{ color: '#999' }} />;
    }
  };

  const getAgentIcon = (agentType: string) => {
    switch (agentType) {
      case 'research':
        return <SearchOutlined />;
      case 'analysis':
        return <AuditOutlined />;
      case 'writer':
        return <EditOutlined />;
      case 'reviewer':
        return <EyeOutlined />;
      default:
        return <RobotOutlined />;
    }
  };

  const getAgentColor = (agentType: string) => {
    switch (agentType) {
      case 'research':
        return 'blue';
      case 'analysis':
        return 'purple';
      case 'writer':
        return 'green';
      case 'reviewer':
        return 'orange';
      default:
        return 'default';
    }
  };

  const taskColumns = [
    {
      title: '任务名称',
      dataIndex: 'name',
      key: 'name',
    },
    {
      title: '状态',
      dataIndex: 'status',
      key: 'status',
      render: (status: string) => (
        <Space>
          {getStatusIcon(status)}
          <Tag color={
            status === 'completed' ? 'success' :
            status === 'failed' ? 'error' :
            status === 'running' ? 'processing' : 'default'
          }>
            {status.toUpperCase()}
          </Tag>
        </Space>
      ),
    },
    {
      title: '竞品',
      dataIndex: 'competitors',
      key: 'competitors',
      render: (competitors: string[]) => (
        <Space wrap>
          {competitors.map((c) => (
            <Tag key={c}>{c}</Tag>
          ))}
        </Space>
      ),
    },
    {
      title: '创建时间',
      dataIndex: 'created_at',
      key: 'created_at',
      render: (text: string) => new Date(text).toLocaleString(),
    },
    {
      title: '操作',
      key: 'action',
      render: (_: any, record: TaskDetail) => (
        <Button
          type="link"
          onClick={() => fetchTaskDetail(record.id)}
        >
          查看详情
        </Button>
      ),
    },
  ];

  const executionColumns = [
    {
      title: 'Agent',
      dataIndex: 'agent_name',
      key: 'agent_name',
      render: (name: string, record: AgentExecution) => (
        <Space>
          {getAgentIcon(record.agent_type)}
          <Tag color={getAgentColor(record.agent_type)}>
            {record.agent_type.toUpperCase()}
          </Tag>
          <span>{name}</span>
        </Space>
      ),
    },
    {
      title: '状态',
      dataIndex: 'status',
      key: 'status',
      render: (status: string) => getStatusIcon(status),
    },
    {
      title: '执行时间',
      dataIndex: 'execution_time_ms',
      key: 'execution_time_ms',
      render: (ms: number) => `${ms}ms`,
    },
    {
      title: '时间',
      dataIndex: 'created_at',
      key: 'created_at',
      render: (text: string) => new Date(text).toLocaleString(),
    },
  ];

  return (
    <div>
      <h1>任务详情与溯源追踪</h1>

      <Card title="任务列表" style={{ marginBottom: 16 }}>
        <Table
          columns={taskColumns}
          dataSource={tasks}
          rowKey="id"
          loading={loading}
          pagination={{ pageSize: 10 }}
        />
      </Card>

      {selectedTask && (
        <Card title={`任务详情: ${selectedTask.name}`}>
          <Descriptions column={2} bordered>
            <Descriptions.Item label="任务ID">{selectedTask.id}</Descriptions.Item>
            <Descriptions.Item label="状态">
              <Tag color={
                selectedTask.status === 'completed' ? 'success' :
                selectedTask.status === 'failed' ? 'error' :
                selectedTask.status === 'running' ? 'processing' : 'default'
              }>
                {selectedTask.status.toUpperCase()}
              </Tag>
            </Descriptions.Item>
            <Descriptions.Item label="竞品">
              <Space>
                {selectedTask.competitors.map((c) => (
                  <Tag key={c}>{c}</Tag>
                ))}
              </Space>
            </Descriptions.Item>
            <Descriptions.Item label="创建时间">
              {new Date(selectedTask.created_at).toLocaleString()}
            </Descriptions.Item>
            {selectedTask.started_at && (
              <Descriptions.Item label="开始时间">
                {new Date(selectedTask.started_at).toLocaleString()}
              </Descriptions.Item>
            )}
            {selectedTask.completed_at && (
              <Descriptions.Item label="完成时间">
                {new Date(selectedTask.completed_at).toLocaleString()}
              </Descriptions.Item>
            )}
          </Descriptions>

          <Collapse style={{ marginTop: 24 }}>
            <Panel 
              header={
                <Space>
                  <RobotOutlined />
                  <span>Agent 执行过程</span>
                  <Badge count={agentExecutions.length} />
                </Space>
              }
              key="executions"
            >
              <Table
                columns={executionColumns}
                dataSource={agentExecutions}
                rowKey="id"
                pagination={false}
                expandable={{
                  expandedRowRender: (record) => (
                    <div>
                      <h4>输入数据:</h4>
                      <pre style={{ background: '#f5f5f5', padding: 8 }}>
                        {JSON.stringify(record.input_data, null, 2)}
                      </pre>
                      <h4>输出数据:</h4>
                      <pre style={{ background: '#f5f5f5', padding: 8 }}>
                        {JSON.stringify(record.output_data, null, 2)}
                      </pre>
                    </div>
                  ),
                }}
              />
            </Panel>

            <Panel 
              header={
                <Space>
                  <FileTextOutlined />
                  <span>完整溯源链路</span>
                </Space>
              }
              key="trace"
            >
              <Steps direction="vertical" size="small">
                {traceSteps.map((step, index) => (
                  <Steps.Step
                    key={index}
                    title={
                      <Space>
                        {getAgentIcon(step.step)}
                        <Tag color={getAgentColor(step.step)}>{step.step.toUpperCase()}</Tag>
                        <span>{step.agent}</span>
                        {step.duration_ms && (
                          <Tag>{step.duration_ms}ms</Tag>
                        )}
                      </Space>
                    }
                    description={
                      <div>
                        <p>{new Date(step.timestamp).toLocaleString()}</p>
                        {step.details && (
                          <Collapse size="small">
                            <Panel header="查看详情" key="details">
                              <pre style={{ background: '#f5f5f5', padding: 8, maxHeight: 300, overflow: 'auto' }}>
                                {JSON.stringify(step.details, null, 2)}
                              </pre>
                            </Panel>
                          </Collapse>
                        )}
                      </div>
                    }
                  />
                ))}
              </Steps>
            </Panel>
          </Collapse>
        </Card>
      )}

      {!selectedTask && !loading && (
        <Empty description="选择一个任务查看详情" />
      )}
    </div>
  );
};

export default TaskDetailPage;
