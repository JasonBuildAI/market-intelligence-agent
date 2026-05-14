import React from 'react';
import { BrowserRouter as Router, Routes, Route, Link } from 'react-router-dom';
import { Layout, Menu, ConfigProvider } from 'antd';
import {
  DashboardOutlined,
  FileTextOutlined,
  RobotOutlined,
  BarChartOutlined,
  SettingOutlined,
  MonitorOutlined,
} from '@ant-design/icons';
import zhCN from 'antd/locale/zh_CN';

import Dashboard from './pages/Dashboard';
import Tasks from './pages/Tasks';
import Agents from './pages/Agents';
import Reports from './pages/Reports';
import LLMConfig from './pages/LLMConfig';
import Observability from './pages/Observability';

const { Header, Sider, Content } = Layout;

const App: React.FC = () => {
  return (
    <ConfigProvider locale={zhCN}>
      <Router>
        <Layout style={{ minHeight: '100vh' }}>
          <Sider theme="light" width={200}>
            <div style={{ height: 64, display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 18, fontWeight: 'bold', borderBottom: '1px solid #f0f0f0' }}>
              AI 竞品分析
            </div>
            <Menu mode="inline" defaultSelectedKeys={['dashboard']}>
              <Menu.Item key="dashboard" icon={<DashboardOutlined />}>
                <Link to="/">仪表盘</Link>
              </Menu.Item>
              <Menu.Item key="tasks" icon={<FileTextOutlined />}>
                <Link to="/tasks">任务管理</Link>
              </Menu.Item>
              <Menu.Item key="agents" icon={<RobotOutlined />}>
                <Link to="/agents">Agent 监控</Link>
              </Menu.Item>
              <Menu.Item key="reports" icon={<BarChartOutlined />}>
                <Link to="/reports">报告中心</Link>
              </Menu.Item>
              <Menu.Item key="llm-config" icon={<SettingOutlined />}>
                <Link to="/llm-config">模型配置</Link>
              </Menu.Item>
            </Menu>
          </Sider>
          <Layout>
            <Header style={{ background: '#fff', padding: '0 24px', borderBottom: '1px solid #f0f0f0' }}>
              <h2 style={{ margin: 0 }}>AI 驱动的竞品分析 Agent 协作系统</h2>
            </Header>
            <Content style={{ margin: 24, padding: 24, background: '#fff', minHeight: 280 }}>
              <Routes>
                <Route path="/" element={<Dashboard />} />
                <Route path="/tasks" element={<Tasks />} />
                <Route path="/tasks/:id" element={<div>任务详情页（开发中）</div>} />
                <Route path="/agents" element={<Agents />} />
                <Route path="/reports" element={<Reports />} />
                <Route path="/llm-config" element={<LLMConfig />} />
                <Route path="/observability" element={<Observability />} />
              </Routes>
            </Content>
          </Layout>
        </Layout>
      </Router>
    </ConfigProvider>
  );
};

export default App;
