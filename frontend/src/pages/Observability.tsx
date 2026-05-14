import React, { useState, useEffect } from 'react';
import {
  Card,
  Row,
  Col,
  Statistic,
  Table,
  Tag,
  Timeline,
  Select,
  DatePicker,
  Space,
  Button,
  Descriptions,
  Badge,
  Spin,
  Alert,
} from 'antd';
import {
  DashboardOutlined,
  RobotOutlined,
  ApiOutlined,
  CloudServerOutlined,
  ThunderboltOutlined,
  WarningOutlined,
  CheckCircleOutlined,
  ClockCircleOutlined,
  SyncOutlined,
} from '@ant-design/icons';
import { api } from '../services/api';

const { RangePicker } = DatePicker;
const { Option } = Select;

interface SystemMetrics {
  tasks: {
    total_started: number;
    running: number;
    completed: number;
    failed: number;
  };
  agents: {
    total_executions: number;
  };
  api: {
    total_calls: number;
    total_errors: number;
  };
  llm: {
    total_calls: number;
    total_tokens: number;
    total_errors: number;
  };
}

interface LogEntry {
  timestamp: string;
  level: string;
  message: string;
  task_id?: string;
  agent_type?: string;
  agent_name?: string;
}

const ObservabilityPage: React.FC = () => {
  const [loading, setLoading] = useState(true);
  const [metrics, setMetrics] = useState<SystemMetrics | null>(null);
  const [logs, setLogs] = useState<LogEntry[]>([]);
  const [activeTraces, setActiveTraces] = useState<string[]>([]);
  const [errorSummary, setErrorSummary] = useState<any>(null);
  const [selectedLevel, setSelectedLevel] = useState<string | undefined>(undefined);
  const [logStats, setLogStats] = useState<any>(null);

  useEffect(() => {
    fetchAllData();
    const interval = setInterval(fetchAllData, 30000);
    return () => clearInterval(interval);
  }, []);

  const fetchAllData = async () => {
    setLoading(true);
    try {
      await Promise.all([
        fetchMetrics(),
        fetchLogs(),
        fetchActiveTraces(),
        fetchErrorSummary(),
        fetchLogStats(),
      ]);
    } catch (error) {
      console.error('获取数据失败:', error);
    } finally {
      setLoading(false);
    }
  };

  const fetchMetrics = async () => {
    try {
      const response = await api.get('/observability/metrics/system');
      setMetrics(response.data);
    } catch (error) {
      console.error('获取指标失败:', error);
    }
  };

  const fetchLogs = async () => {
    try {
      const params: any = { limit: 50 };
      if (selectedLevel) {
        params.level = selectedLevel;
      }
      const response = await api.get('/observability/logs', { params });
      setLogs(response.data.logs || []);
    } catch (error) {
      console.error('获取日志失败:', error);
    }
  };

  const fetchActiveTraces = async () => {
    try {
      const response = await api.get('/observability/traces/active');
      setActiveTraces(response.data.active_traces || []);
    } catch (error) {
      console.error('获取追踪失败:', error);
    }
  };

  const fetchErrorSummary = async () => {
    try {
      const response = await api.get('/observability/logs/errors/summary', {
        params: { hours: 24 }
      });
      setErrorSummary(response.data);
    } catch (error) {
      console.error('获取错误汇总失败:', error);
    }
  };

  const fetchLogStats = async () => {
    try {
      const response = await api.get('/observability/logs/stats');
      setLogStats(response.data);
    } catch (error) {
      console.error('获取日志统计失败:', error);
    }
  };

  const getLevelColor = (level: string) => {
    switch (level) {
      case 'ERROR':
      case 'CRITICAL':
        return 'red';
      case 'WARNING':
        return 'orange';
      case 'INFO':
        return 'blue';
      case 'DEBUG':
        return 'gray';
      default:
        return 'default';
    }
  };

  const logColumns = [
    {
      title: '时间',
      dataIndex: 'timestamp',
      key: 'timestamp',
      width: 180,
      render: (text: string) => new Date(text).toLocaleString(),
    },
    {
      title: '级别',
      dataIndex: 'level',
      key: 'level',
      width: 100,
      render: (level: string) => (
        <Tag color={getLevelColor(level)}>{level}</Tag>
      ),
    },
    {
      title: '消息',
      dataIndex: 'message',
      key: 'message',
      ellipsis: true,
    },
    {
      title: '任务ID',
      dataIndex: 'task_id',
      key: 'task_id',
      width: 120,
      render: (text: string) => text ? <code>{text}</code> : '-',
    },
    {
      title: 'Agent',
      dataIndex: 'agent_name',
      key: 'agent_name',
      width: 150,
      render: (text: string, record: LogEntry) => 
        text ? `${record.agent_type}:${text}` : '-',
    },
  ];

  return (
    <div>
      <h1>系统可观测性监控</h1>
      
      <Space style={{ marginBottom: 16 }}>
        <Button 
          icon={<SyncOutlined />} 
          onClick={fetchAllData}
          loading={loading}
        >
          刷新
        </Button>
        <Select
          placeholder="日志级别"
          allowClear
          style={{ width: 150 }}
          onChange={(value) => {
            setSelectedLevel(value);
            fetchLogs();
          }}
          value={selectedLevel}
        >
          <Option value="DEBUG">DEBUG</Option>
          <Option value="INFO">INFO</Option>
          <Option value="WARNING">WARNING</Option>
          <Option value="ERROR">ERROR</Option>
          <Option value="CRITICAL">CRITICAL</Option>
        </Select>
      </Space>

      {loading && <Spin tip="加载中..." />}

      <Row gutter={[16, 16]}>
        {/* 任务指标 */}
        <Col xs={24} md={12} lg={6}>
          <Card>
            <Statistic
              title="任务统计"
              value={metrics?.tasks.total_started || 0}
              prefix={<DashboardOutlined />}
              suffix={
                <span style={{ fontSize: 14 }}>
                  <Badge status="processing" text={`运行中: ${metrics?.tasks.running || 0}`} />
                </span>
              }
            />
            <div style={{ marginTop: 16 }}>
              <Space>
                <Tag icon={<CheckCircleOutlined />} color="success">
                  完成: {metrics?.tasks.completed || 0}
                </Tag>
                <Tag icon={<WarningOutlined />} color="error">
                  失败: {metrics?.tasks.failed || 0}
                </Tag>
              </Space>
            </div>
          </Card>
        </Col>

        {/* Agent 指标 */}
        <Col xs={24} md={12} lg={6}>
          <Card>
            <Statistic
              title="Agent 执行"
              value={metrics?.agents.total_executions || 0}
              prefix={<RobotOutlined />}
            />
            <div style={{ marginTop: 16 }}>
              <Badge status="success" text="执行中" />
            </div>
          </Card>
        </Col>

        {/* API 指标 */}
        <Col xs={24} md={12} lg={6}>
          <Card>
            <Statistic
              title="API 调用"
              value={metrics?.api.total_calls || 0}
              prefix={<ApiOutlined />}
            />
            <div style={{ marginTop: 16 }}>
              <Tag color={(metrics?.api.total_errors ?? 0) > 0 ? 'red' : 'green'}>
                错误: {metrics?.api.total_errors || 0}
              </Tag>
            </div>
          </Card>
        </Col>

        {/* LLM 指标 */}
        <Col xs={24} md={12} lg={6}>
          <Card>
            <Statistic
              title="LLM 调用"
              value={metrics?.llm.total_calls || 0}
              prefix={<CloudServerOutlined />}
            />
            <div style={{ marginTop: 16 }}>
              <Space direction="vertical" size={0}>
                <span>Tokens: {(metrics?.llm.total_tokens || 0).toLocaleString()}</span>
                <Tag color={(metrics?.llm.total_errors ?? 0) > 0 ? 'red' : 'green'}>
                  错误: {metrics?.llm.total_errors || 0}
                </Tag>
              </Space>
            </div>
          </Card>
        </Col>
      </Row>

      {/* 错误汇总 */}
      {errorSummary && errorSummary.total_errors > 0 && (
        <Alert
          message={`过去 24 小时共有 ${errorSummary.total_errors} 个错误`}
          description={
            <div>
              <p>错误类型分布:</p>
              <Space wrap>
                {Object.entries(errorSummary.errors_by_type || {}).map(([type, count]) => (
                  <Tag key={type} color="red">{type}: {count as number}</Tag>
                ))}
              </Space>
            </div>
          }
          type="error"
          showIcon
          style={{ marginTop: 16 }}
        />
      )}

      <Row gutter={[16, 16]} style={{ marginTop: 16 }}>
        {/* 日志统计 */}
        <Col xs={24} lg={12}>
          <Card title="日志统计">
            <Descriptions column={2}>
              <Descriptions.Item label="总日志数">
                {logStats?.total_logs || 0}
              </Descriptions.Item>
              <Descriptions.Item label="覆盖任务">
                {logStats?.by_task_count || 0}
              </Descriptions.Item>
              <Descriptions.Item label="覆盖Agent">
                {logStats?.by_agent_count || 0}
              </Descriptions.Item>
              <Descriptions.Item label="最早日志">
                {logStats?.oldest_log ? new Date(logStats.oldest_log).toLocaleString() : '-'}
              </Descriptions.Item>
            </Descriptions>
            <div style={{ marginTop: 16 }}>
              <p>日志级别分布:</p>
              <Space wrap>
                {logStats?.by_level && Object.entries(logStats.by_level).map(([level, count]) => (
                  <Tag key={level} color={getLevelColor(level)}>
                    {level}: {count as number}
                  </Tag>
                ))}
              </Space>
            </div>
          </Card>
        </Col>

        {/* 活跃追踪 */}
        <Col xs={24} lg={12}>
          <Card 
            title={
              <Space>
                <ThunderboltOutlined />
                <span>活跃链路追踪</span>
                <Badge count={activeTraces.length} />
              </Space>
            }
          >
            {activeTraces.length === 0 ? (
              <p>当前没有活跃的追踪</p>
            ) : (
              <Timeline>
                {activeTraces.slice(0, 10).map((traceId) => (
                  <Timeline.Item key={traceId} color="blue">
                    <code>{traceId}</code>
                    <Button 
                      type="link" 
                      size="small"
                      onClick={() => {
                        window.open(`/observability/trace/${traceId}`, '_blank');
                      }}
                    >
                      查看详情
                    </Button>
                  </Timeline.Item>
                ))}
              </Timeline>
            )}
          </Card>
        </Col>
      </Row>

      {/* 实时日志 */}
      <Card 
        title="实时日志" 
        style={{ marginTop: 16 }}
        extra={
          <Space>
            <ClockCircleOutlined />
            <span>自动刷新: 30秒</span>
          </Space>
        }
      >
        <Table
          columns={logColumns}
          dataSource={logs}
          rowKey={(record, index) => `${record.timestamp}-${index}`}
          pagination={{ pageSize: 10 }}
          size="small"
          scroll={{ x: 1000 }}
        />
      </Card>
    </div>
  );
};

export default ObservabilityPage;
