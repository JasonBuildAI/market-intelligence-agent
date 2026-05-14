import React, { useEffect, useState } from 'react';
import { Card, Table, Button, Tag, Select, Modal, Typography, Space } from 'antd';
import { DownloadOutlined, EyeOutlined } from '@ant-design/icons';
import { api } from '../services/api';

const { Option } = Select;
const { Title, Paragraph } = Typography;

interface Report {
  id: string;
  task_id: string;
  report_title: string;
  report_summary: string;
  quality_score: number;
  version: number;
  is_final: boolean;
  created_at: string;
}

const Reports: React.FC = () => {
  const [reports, setReports] = useState<Report[]>([]);
  const [selectedTask, setSelectedTask] = useState<string>('');
  const [tasks, setTasks] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);
  const [viewModalVisible, setViewModalVisible] = useState(false);
  const [currentReport, setCurrentReport] = useState<Report | null>(null);
  const [reportContent, setReportContent] = useState<string>('');

  useEffect(() => {
    fetchTasks();
  }, []);

  useEffect(() => {
    if (selectedTask) {
      fetchReports(selectedTask);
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

  const fetchReports = async (taskId: string) => {
    setLoading(true);
    try {
      const response = await api.get(`/reports/task/${taskId}`);
      setReports(response.data.items || []);
    } catch (error) {
      console.error('获取报告列表失败:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleViewReport = async (report: Report) => {
    try {
      const response = await api.get(`/reports/${report.id}`);
      setCurrentReport(report);
      setReportContent(response.data.report_content || '暂无内容');
      setViewModalVisible(true);
    } catch (error) {
      console.error('获取报告详情失败:', error);
    }
  };

  const handleExportReport = async (reportId: string, format: string) => {
    try {
      const response = await api.get(`/reports/${reportId}/export?format=${format}`, {
        responseType: 'blob',
      });
      
      const url = window.URL.createObjectURL(new Blob([response.data]));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', `report_${reportId}.${format === 'markdown' ? 'md' : format}`);
      document.body.appendChild(link);
      link.click();
      link.remove();
    } catch (error) {
      console.error('导出报告失败:', error);
    }
  };

  const getQualityTag = (score: number) => {
    if (score >= 80) return <Tag color="success">优秀 ({score}分)</Tag>;
    if (score >= 60) return <Tag color="warning">良好 ({score}分)</Tag>;
    return <Tag color="error">待改进 ({score}分)</Tag>;
  };

  const columns = [
    {
      title: '报告标题',
      dataIndex: 'report_title',
      key: 'report_title',
    },
    {
      title: '版本',
      dataIndex: 'version',
      key: 'version',
      render: (version: number, record: Report) => (
        <span>
          v{version}
          {record.is_final && <Tag color="success" style={{ marginLeft: 8 }}>最终版</Tag>}
        </span>
      ),
    },
    {
      title: '质量评分',
      dataIndex: 'quality_score',
      key: 'quality_score',
      render: (score: number) => getQualityTag(score),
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
      render: (_: any, record: Report) => (
        <Space>
          <Button
            type="primary"
            icon={<EyeOutlined />}
            size="small"
            onClick={() => handleViewReport(record)}
          >
            查看
          </Button>
          <Button
            icon={<DownloadOutlined />}
            size="small"
            onClick={() => handleExportReport(record.id, 'markdown')}
          >
            导出 Markdown
          </Button>
        </Space>
      ),
    },
  ];

  return (
    <div>
      <h1>报告中心</h1>
      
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
          <Button type="primary" onClick={() => selectedTask && fetchReports(selectedTask)}>
            刷新
          </Button>
        </div>
      </Card>

      <Card title="报告列表">
        <Table
          columns={columns}
          dataSource={reports}
          rowKey="id"
          loading={loading}
        />
      </Card>

      <Modal
        title={currentReport?.report_title}
        visible={viewModalVisible}
        onCancel={() => setViewModalVisible(false)}
        width={900}
        footer={[
          <Button key="close" onClick={() => setViewModalVisible(false)}>
            关闭
          </Button>,
          <Button
            key="export"
            type="primary"
            icon={<DownloadOutlined />}
            onClick={() => currentReport && handleExportReport(currentReport.id, 'markdown')}
          >
            导出
          </Button>,
        ]}
      >
        {currentReport && (
          <div>
            <div style={{ marginBottom: 16 }}>
              <Tag color="blue">版本 v{currentReport.version}</Tag>
              {currentReport.is_final && <Tag color="success">最终版</Tag>}
              {getQualityTag(currentReport.quality_score)}
            </div>
            {currentReport.report_summary && (
              <Paragraph type="secondary" style={{ marginBottom: 16 }}>
                {currentReport.report_summary}
              </Paragraph>
            )}
            <div style={{ 
              background: '#f5f5f5', 
              padding: 16, 
              borderRadius: 4,
              maxHeight: 500,
              overflow: 'auto',
              whiteSpace: 'pre-wrap',
              fontFamily: 'monospace',
            }}>
              {reportContent}
            </div>
          </div>
        )}
      </Modal>
    </div>
  );
};

export default Reports;
