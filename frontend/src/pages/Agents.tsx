import React, { useEffect, useState } from 'react';
import { Card, Table, Tag, Timeline, Descriptions, Button, Select } from 'antd';
import { api } from '../services/api';

const { Option } = Select;

interface Execution {
  id: string;
  agent_type: string;
  agent_name: string;
  status: string;
  started_at: string;
  completed_at: string;
  execution_time_ms: number;
  token_usage: number;
}

const Agents: React.FC = () => {
  const [executions, setExecutions] = useState<Execution[]>([]);
  const [selectedTask, setSelectedTask] = useState<string>('');
  const [tasks, setTasks] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    fetchTasks();
  }, []);

  useEffect(() => {
    if (selectedTask) {
      fetchExecutions(selectedTask);
    }
  }, [selectedTask]);

  const fetchTasks = async () => {
    try {
      const response = await api.get('/tasks?page=1&size=100');
      setTasks(response.data.items || []);
      if (response.data.items?.length > 0) {
        setSelectedTask(response.data.items[0].id);
      }
    } catch (error) {
      console.error('获取任务列表失败:', error);
    }
  };

  const fetchExecutions = async (taskId: string) => {
    setLoading(true);
    try {
      const response = await api.get(`/agents/task/${taskId}`);
      setExecutions(response.data.items || []);
    } catch (error) {
      console.error('获取执行记录失败:', error);
    } finally {
      setLoading(false);
    }
  };

  const getStatusTag = (status: string) => {
    const statusMap: Record<string, { color: string; text: string }> = {
      pending: { color: 'default', text: '待处理' },
      running: { color: 'processing', text: '运行中' },
      completed: { color: 'success', text: '已完成' },
      failed: { color: 'error', text: '失败' },
    };
    const { color, text } = statusMap[status] || { color: 'default', text: status };
    return <Tag color={color}>{text}</Tag>;
  };

  const getAgentTypeTag = (type: string) => {
    const typeMap: Record<string, { color: string; text: string }> = {
      research: { color: 'blue', text: '采集' },
      analysis: { color: 'purple', text: '分析' },
      writer: { color: 'orange', text: '撰写' },
      reviewer: { color: 'green', text: '质检' },
    };
    const { color, text } = typeMap[type] || { color: 'default', text: type };
    return <Tag color={color}>{text}</Tag>;
  };

  const columns = [
    {
      title: 'Agent 名称',
      dataIndex: 'agent_name',
      key: 'agent_name',
    },
    {
      title: '类型',
      dataIndex: 'agent_type',
      key: 'agent_type',
      render: getAgentTypeTag,
    },
    {
      title: '状态',
      dataIndex: 'status',
      key: 'status',
      render: getStatusTag,
    },
    {
      title: '执行时间',
      dataIndex: 'execution_time_ms',
      key: 'execution_time_ms',
      render: (ms: number) => ms ? `${(ms / 1000).toFixed(1)}s` : '-',
    },
    {
      title: 'Token 使用',
      dataIndex: 'token_usage',
      key: 'token_usage',
      render: (tokens: number) => tokens ? `${tokens} tokens` : '-',
    },
    {
      title: '开始时间',
      dataIndex: 'started_at',
      key: 'started_at',
      render: (text: string) => text ? new Date(text).toLocaleString() : '-',
    },
  ];

  return (
    <div>
      <h1>Agent 监控</h1>
      
      <Card style={{ marginBottom: 24 }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 16 }}>
          <span>选择任务:</span>
          <Select
            style={{ width: 300 }}
            value={selectedTask}
            onChange={setSelectedTask}
            placeholder="选择要查看的任务"
          >
            {tasks.map(task => (
              <Option key={task.id} value={task.id}>{task.task_name}</Option>
            ))}
          </Select>
          <Button type="primary" onClick={() => selectedTask && fetchExecutions(selectedTask)}>
            刷新
          </Button>
        </div>
      </Card>

      <Card title="执行记录">
        <Table
          columns={columns}
          dataSource={executions}
          rowKey="id"
          loading={loading}
        />
      </Card>

      <Card title="执行流程" style={{ marginTop: 24 }}>
        <Timeline>
          {executions.map((execution, index) => (
            <Timeline.Item key={execution.id}>
              <Descriptions title={execution.agent_name} size="small" column={2}>
                <Descriptions.Item label="类型">
                  {getAgentTypeTag(execution.agent_type)}
                </Descriptions.Item>
                <Descriptions.Item label="状态">
                  {getStatusTag(execution.status)}
                </Descriptions.Item>
                <Descriptions.Item label="执行时间">
                  {execution.execution_time_ms ? `${(execution.execution_time_ms / 1000).toFixed(1)}s` : '-'}
                </Descriptions.Item>
                <Descriptions.Item label="Token 使用">
                  {execution.token_usage || '-'}
                </Descriptions.Item>
              </Descriptions>
            </Timeline.Item>
          ))}
          {executions.length === 0 && (
            <Timeline.Item>暂无执行记录</Timeline.Item>
          )}
        </Timeline>
      </Card>
    </div>
  );
};

export default Agents;
