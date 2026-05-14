import React, { useState, useEffect } from 'react';
import {
  Card,
  Table,
  Button,
  Modal,
  Form,
  Input,
  Select,
  Switch,
  Tag,
  Space,
  message,
  Popconfirm,
  Tooltip,
  Badge,
  Divider,
  Alert,
  Descriptions,
} from 'antd';
import {
  PlusOutlined,
  EditOutlined,
  DeleteOutlined,
  CheckCircleOutlined,
  CloseCircleOutlined,
  ThunderboltOutlined,
  SettingOutlined,
  CopyOutlined,
  EyeOutlined,
  EyeInvisibleOutlined,
} from '@ant-design/icons';
import { api } from '../services/api';

const { Option } = Select;

interface LLMConfig {
  id: number;
  name: string;
  provider: string;
  model: string;
  api_key: string;
  base_url?: string;
  temperature: number;
  max_tokens: number;
  top_p: number;
  capabilities: string[];
  is_default: boolean;
  is_active: boolean;
  description?: string;
  created_at: string;
  updated_at: string;
}

interface ProviderInfo {
  provider: string;
  models: string[];
  base_url: string;
  capabilities: string[];
}

const PROVIDER_LABELS: Record<string, string> = {
  openai: 'OpenAI',
  anthropic: 'Anthropic',
  deepseek: 'DeepSeek',
  azure: 'Azure OpenAI',
  zhipu: '智谱AI',
  moonshot: 'Moonshot',
  qianwen: '通义千问',
  baichuan: '百川智能',
  custom: '自定义',
};

const PROVIDER_COLORS: Record<string, string> = {
  openai: '#10a37f',
  anthropic: '#d4a574',
  deepseek: '#4f6ef7',
  azure: '#0078d4',
  zhipu: '#1a5cff',
  moonshot: '#ff6b35',
  qianwen: '#ff6a00',
  baichuan: '#ff4d4f',
  custom: '#8c8c8c',
};

const CAPABILITY_LABELS: Record<string, string> = {
  chat: '对话',
  completion: '补全',
  embedding: '嵌入',
  image: '图像',
  code: '代码',
  analysis: '分析',
  reasoning: '推理',
};

const LLMConfigPage: React.FC = () => {
  const [configs, setConfigs] = useState<LLMConfig[]>([]);
  const [providers, setProviders] = useState<ProviderInfo[]>([]);
  const [loading, setLoading] = useState(false);
  const [modalVisible, setModalVisible] = useState(false);
  const [editingConfig, setEditingConfig] = useState<LLMConfig | null>(null);
  const [testLoading, setTestLoading] = useState<number | null>(null);
  const [showApiKey, setShowApiKey] = useState<Record<number, boolean>>({});
  const [form] = Form.useForm();

  useEffect(() => {
    fetchConfigs();
    fetchProviders();
  }, []);

  const fetchConfigs = async () => {
    setLoading(true);
    try {
      const response = await api.get('/llm-configs');
      setConfigs(response.data || []);
    } catch (error) {
      message.error('获取模型配置失败');
    } finally {
      setLoading(false);
    }
  };

  const fetchProviders = async () => {
    try {
      const response = await api.get('/llm-configs/providers');
      setProviders(response.data || []);
    } catch (error) {
      message.error('获取提供商列表失败');
    }
  };

  const handleCreate = () => {
    setEditingConfig(null);
    form.resetFields();
    setModalVisible(true);
  };

  const handleEdit = (config: LLMConfig) => {
    setEditingConfig(config);
    form.setFieldsValue({
      ...config,
      api_key: '', // 编辑时不显示原key
    });
    setModalVisible(true);
  };

  const handleDelete = async (id: number) => {
    try {
      await api.delete(`/llm-configs/${id}`);
      message.success('配置已删除');
      fetchConfigs();
    } catch (error) {
      message.error('删除失败');
    }
  };

  const handleSubmit = async (values: any) => {
    try {
      if (editingConfig) {
        // 如果API Key为空，不更新
        if (!values.api_key) {
          delete values.api_key;
        }
        await api.put(`/llm-configs/${editingConfig.id}`, values);
        message.success('配置已更新');
      } else {
        await api.post('/llm-configs', values);
        message.success('配置已创建');
      }
      setModalVisible(false);
      fetchConfigs();
    } catch (error: any) {
      message.error(error.response?.data?.detail || '操作失败');
    }
  };

  const handleTest = async (config: LLMConfig) => {
    setTestLoading(config.id);
    try {
      const response = await api.post('/llm-configs/test', {
        provider: config.provider,
        model: config.model,
        api_key: config.api_key,
        base_url: config.base_url,
      });
      if (response.data.success) {
        message.success(`测试成功！延迟: ${response.data.latency_ms}ms`);
      } else {
        message.error(response.data.message);
      }
    } catch (error) {
      message.error('测试失败');
    } finally {
      setTestLoading(null);
    }
  };

  const handleSetDefault = async (id: number) => {
    try {
      await api.post(`/llm-configs/${id}/set-default`);
      message.success('已设为默认配置');
      fetchConfigs();
    } catch (error) {
      message.error('设置失败');
    }
  };

  const toggleApiKeyVisibility = (id: number) => {
    setShowApiKey(prev => ({ ...prev, [id]: !prev[id] }));
  };

  const getProviderModels = (provider: string) => {
    const p = providers.find(p => p.provider === provider);
    return p?.models || [];
  };

  const getProviderBaseUrl = (provider: string) => {
    const p = providers.find(p => p.provider === provider);
    return p?.base_url || '';
  };

  const columns = [
    {
      title: '配置名称',
      dataIndex: 'name',
      key: 'name',
      render: (text: string, record: LLMConfig) => (
        <Space>
          <span style={{ fontWeight: 'bold' }}>{text}</span>
          {record.is_default && (
            <Badge count="默认" style={{ backgroundColor: '#52c41a' }} />
          )}
          {!record.is_active && (
            <Badge count="已停用" style={{ backgroundColor: '#999' }} />
          )}
        </Space>
      ),
    },
    {
      title: '提供商',
      dataIndex: 'provider',
      key: 'provider',
      render: (provider: string) => (
        <Tag color={PROVIDER_COLORS[provider] || 'default'}>
          {PROVIDER_LABELS[provider] || provider}
        </Tag>
      ),
    },
    {
      title: '模型',
      dataIndex: 'model',
      key: 'model',
    },
    {
      title: 'API Key',
      dataIndex: 'api_key',
      key: 'api_key',
      render: (key: string, record: LLMConfig) => (
        <Space>
          <code style={{ background: '#f5f5f5', padding: '2px 8px', borderRadius: 4 }}>
            {showApiKey[record.id] ? key : '****' + key.slice(-4)}
          </code>
          <Button
            type="text"
            size="small"
            icon={showApiKey[record.id] ? <EyeInvisibleOutlined /> : <EyeOutlined />}
            onClick={() => toggleApiKeyVisibility(record.id)}
          />
          <Button
            type="text"
            size="small"
            icon={<CopyOutlined />}
            onClick={() => {
              navigator.clipboard.writeText(key);
              message.success('已复制');
            }}
          />
        </Space>
      ),
    },
    {
      title: '能力',
      dataIndex: 'capabilities',
      key: 'capabilities',
      render: (caps: string[]) => (
        <Space wrap>
          {caps.map(cap => (
            <Tag key={cap} size="small">{CAPABILITY_LABELS[cap] || cap}</Tag>
          ))}
        </Space>
      ),
    },
    {
      title: '参数',
      key: 'params',
      render: (_: any, record: LLMConfig) => (
        <Tooltip title={`Temperature: ${record.temperature}, Max Tokens: ${record.max_tokens}`}>
          <Tag size="small">T:{record.temperature}</Tag>
          <Tag size="small">Max:{record.max_tokens}</Tag>
        </Tooltip>
      ),
    },
    {
      title: '操作',
      key: 'action',
      width: 280,
      render: (_: any, record: LLMConfig) => (
        <Space size="small">
          <Button
            type="primary"
            size="small"
            icon={<ThunderboltOutlined />}
            loading={testLoading === record.id}
            onClick={() => handleTest(record)}
          >
            测试
          </Button>
          {!record.is_default && (
            <Button
              size="small"
              onClick={() => handleSetDefault(record.id)}
            >
              设为默认
            </Button>
          )}
          <Button
            size="small"
            icon={<EditOutlined />}
            onClick={() => handleEdit(record)}
          />
          <Popconfirm
            title="确认删除"
            description="删除后无法恢复，是否继续？"
            onConfirm={() => handleDelete(record.id)}
            okText="删除"
            cancelText="取消"
            okButtonProps={{ danger: true }}
          >
            <Button
              size="small"
              danger
              icon={<DeleteOutlined />}
            />
          </Popconfirm>
        </Space>
      ),
    },
  ];

  return (
    <div>
      <h1>模型配置管理</h1>
      
      <Alert
        message="配置说明"
        description="在此页面配置您的 LLM API 密钥。支持 OpenAI、Anthropic、DeepSeek、智谱AI 等主流模型。配置后系统会自动选择合适的模型执行竞品分析任务。"
        type="info"
        showIcon
        style={{ marginBottom: 24 }}
      />

      <Card
        title={
          <Space>
            <SettingOutlined />
            <span>已配置的模型</span>
          </Space>
        }
        extra={
          <Button type="primary" icon={<PlusOutlined />} onClick={handleCreate}>
            添加配置
          </Button>
        }
      >
        <Table
          columns={columns}
          dataSource={configs}
          rowKey="id"
          loading={loading}
          pagination={false}
        />
      </Card>

      <Modal
        title={editingConfig ? '编辑模型配置' : '添加模型配置'}
        open={modalVisible}
        onOk={() => form.submit()}
        onCancel={() => setModalVisible(false)}
        width={700}
        destroyOnClose
      >
        <Form
          form={form}
          layout="vertical"
          onFinish={handleSubmit}
          initialValues={{
            temperature: 0.7,
            max_tokens: 2000,
            top_p: 1.0,
            is_default: false,
          }}
        >
          <Form.Item
            name="name"
            label="配置名称"
            rules={[{ required: true, message: '请输入配置名称' }]}
          >
            <Input placeholder="例如：DeepSeek 主账号" />
          </Form.Item>

          <Form.Item
            name="provider"
            label="提供商"
            rules={[{ required: true, message: '请选择提供商' }]}
          >
            <Select
              placeholder="选择模型提供商"
              onChange={(value) => {
                const baseUrl = getProviderBaseUrl(value);
                form.setFieldsValue({ 
                  base_url: baseUrl,
                  model: undefined,
                });
              }}
            >
              {providers.map(p => (
                <Option key={p.provider} value={p.provider}>
                  <Space>
                    <span style={{ 
                      display: 'inline-block', 
                      width: 8, 
                      height: 8, 
                      borderRadius: '50%', 
                      background: PROVIDER_COLORS[p.provider] || '#999',
                      marginRight: 8 
                    }} />
                    {PROVIDER_LABELS[p.provider] || p.provider}
                  </Space>
                </Option>
              ))}
            </Select>
          </Form.Item>

          <Form.Item
            name="model"
            label="模型"
            rules={[{ required: true, message: '请选择模型' }]}
          >
            <Select placeholder="选择模型">
              {getProviderModels(form.getFieldValue('provider')).map((model: string) => (
                <Option key={model} value={model}>{model}</Option>
              ))}
            </Select>
          </Form.Item>

          <Form.Item
            name="api_key"
            label="API Key"
            rules={[{ required: !editingConfig, message: '请输入 API Key' }]}
          >
            <Input.Password 
              placeholder="sk-..."
              visibilityToggle
            />
          </Form.Item>

          <Form.Item
            name="base_url"
            label="Base URL (可选)"
          >
            <Input placeholder="https://api.example.com/v1" />
          </Form.Item>

          <Divider>模型参数</Divider>

          <Space style={{ width: '100%' }}>
            <Form.Item
              name="temperature"
              label="Temperature"
              style={{ width: 150 }}
            >
              <Input type="number" min={0} max={2} step={0.1} />
            </Form.Item>

            <Form.Item
              name="max_tokens"
              label="Max Tokens"
              style={{ width: 150 }}
            >
              <Input type="number" min={1} max={32000} step={100} />
            </Form.Item>

            <Form.Item
              name="top_p"
              label="Top P"
              style={{ width: 150 }}
            >
              <Input type="number" min={0} max={1} step={0.1} />
            </Form.Item>
          </Space>

          <Form.Item
            name="capabilities"
            label="模型能力"
          >
            <Select mode="multiple" placeholder="选择模型支持的能力">
              {Object.entries(CAPABILITY_LABELS).map(([key, label]) => (
                <Option key={key} value={key}>{label}</Option>
              ))}
            </Select>
          </Form.Item>

          <Form.Item
            name="is_default"
            valuePropName="checked"
          >
            <Switch checkedChildren="默认" unCheckedChildren="非默认" />
          </Form.Item>

          <Form.Item
            name="description"
            label="描述"
          >
            <Input.TextArea rows={2} placeholder="可选：添加配置描述" />
          </Form.Item>
        </Form>
      </Modal>
    </div>
  );
};

export default LLMConfigPage;
