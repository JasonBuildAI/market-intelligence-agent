import React, { useState, useEffect } from 'react';
import { Table, Button, Space, Tag, Modal, Form, Input, Select, message } from 'antd';
import { PlusOutlined, PlayCircleOutlined, DeleteOutlined } from '@ant-design/icons';
import { useNavigate } from 'react-router-dom';
import { api } from '../services/api';

const { Option } = Select;

interface Task {
  id: string;
  task_name: string;
  status: string;
  competitors: string[];
  created_at: string;
}

const Tasks: React.FC = () => {
  const navigate = useNavigate();
  const [tasks, setTasks] = useState<Task[]>([]);
  const [loading, setLoading] = useState(false);
  const [isModalVisible, setIsModalVisible] = useState(false);
  const [form] = Form.useForm();

  useEffect(() => {
    fetchTasks();
  }, []);

  const fetchTasks = async () => {
    setLoading(true);
    try {
      const response = await api.get('/tasks');
      setTasks(response.data.items || []);
    } catch (error) {
      message.error('获取任务列表失败');
    } finally {
      setLoading(false);
    }
  };

  const handleCreate = async (values: any) => {
    try {
      await api.post('/tasks', {
        task_name: values.task_name,
        competitors: values.competitors.split(',').map((c: string) => c.trim()),
        analysis_dimensions: values.analysis_dimensions || ['core_features', 'pricing'],
      });
      message.success('任务创建成功');
      setIsModalVisible(false);
      form.resetFields();
      fetchTasks();
    } catch (error) {
      message.error('创建任务失败');
    }
  };

  const handleStart = async (taskId: string) => {
    try {
      await api.post(`/tasks/${taskId}/start`);
      message.success('任务已启动');
      fetchTasks();
    } catch (error) {
      message.error('启动任务失败');
    }
  };

  const handleDelete = async (taskId: string) => {
    Modal.confirm({
      title: '确认删除',
      content: '确定要删除这个任务吗？此操作不可恢复。',
      onOk: async () => {
        try {
          await api.delete(`/tasks/${taskId}`);
          message.success('任务已删除');
          fetchTasks();
        } catch (error) {
          message.error('删除任务失败');
        }
      },
    });
  };

  const getStatusTag = (status: string) => {
    const statusMap: Record<string, { color: string; text: string }> = {
      pending: { color: 'default', text: '待处理' },
      running: { color: 'processing', text: '运行中' },
      completed: { color: 'success', text: '已完成' },
      failed: { color: 'error', text: '失败' },
      stopped: { color: 'warning', text: '已停止' },
    };
    const { color, text } = statusMap[status] || { color: 'default', text: status };
    return <Tag color={color}>{text}</Tag>;
  };

  const columns = [
    {
      title: '任务名称',
      dataIndex: 'task_name',
      key: 'task_name',
    },
    {
      title: '竞品',
      dataIndex: 'competitors',
      key: 'competitors',
      render: (competitors: string[]) => competitors?.join(', ') || '-',
    },
    {
      title: '状态',
      dataIndex: 'status',
      key: 'status',
      render: getStatusTag,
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
      render: (_: any, record: Task) => (
        <Space>
          <Button
            type="primary"
            icon={<PlayCircleOutlined />}
            size="small"
            disabled={record.status === 'running'}
            onClick={() => handleStart(record.id)}
          >
            启动
          </Button>
          <Button
            type="link"
            size="small"
            onClick={() => navigate(`/tasks/${record.id}`)}
          >
            详情
          </Button>
          <Button
            type="link"
            danger
            icon={<DeleteOutlined />}
            size="small"
            onClick={() => handleDelete(record.id)}
          >
            删除
          </Button>
        </Space>
      ),
    },
  ];

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 16 }}>
        <h1>任务管理</h1>
        <Button
          type="primary"
          icon={<PlusOutlined />}
          onClick={() => setIsModalVisible(true)}
        >
          创建任务
        </Button>
      </div>

      <Table
        columns={columns}
        dataSource={tasks}
        rowKey="id"
        loading={loading}
      />

      <Modal
        title="创建竞品分析任务"
        visible={isModalVisible}
        onCancel={() => setIsModalVisible(false)}
        onOk={() => form.submit()}
      >
        <Form
          form={form}
          layout="vertical"
          onFinish={handleCreate}
        >
          <Form.Item
            label="任务名称"
            name="task_name"
            rules={[{ required: true, message: '请输入任务名称' }]}
          >
            <Input placeholder="例如：AI编程助手竞品分析" />
          </Form.Item>

          <Form.Item
            label="竞品列表"
            name="competitors"
            rules={[{ required: true, message: '请输入竞品名称' }]}
            help="多个竞品用逗号分隔，例如：GitHub Copilot, Cursor, Trae"
          >
            <Input.TextArea placeholder="输入要分析的竞品名称" />
          </Form.Item>

          <Form.Item
            label="分析维度"
            name="analysis_dimensions"
            initialValue={['core_features', 'pricing']}
          >
            <Select mode="multiple" placeholder="选择分析维度">
              <Option value="core_features">核心功能</Option>
              <Option value="pricing">定价策略</Option>
              <Option value="technical_specs">技术规格</Option>
              <Option value="market_performance">市场表现</Option>
            </Select>
          </Form.Item>
        </Form>
      </Modal>
    </div>
  );
};

export default Tasks;
