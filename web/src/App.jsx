import { useState } from 'react'
import { Alert, Layout, Tabs, Typography } from 'antd'
import AssessForm from './components/AssessForm'
import PatternLibrary from './components/PatternLibrary'
import RulesList from './components/RulesList'
import EvalTable from './components/EvalTable'
import { API_BASE_URL } from './api'

const { Header, Content } = Layout
const { Title, Text } = Typography

export default function App() {
  const [tab, setTab] = useState('assess')
  return (
    <Layout style={{ minHeight: '100vh' }}>
      <Header style={{ background: '#001529', display: 'flex', alignItems: 'center', gap: 16 }}>
        <Title level={4} style={{ color: '#fff', margin: 0 }}>
          区域特色产业 AI 赋能一期 · MVP 切片
        </Title>
        <Text style={{ color: 'rgba(255,255,255,0.65)' }}>
          工艺可制造性评估助手 + 纹样授权库（ClawHunt 1724）
        </Text>
      </Header>
      <Content style={{ padding: 24, maxWidth: 1200, margin: '0 auto', width: '100%' }}>
        <Alert
          type="info"
          showIcon
          style={{ marginBottom: 16 }}
          message="本页是任务 1724 的一个可运行切片，不是全量交付：只做 A 部分的两块——可制造性评估助手与纹样授权库。C2M 预售链路、企业 AI 服务层、IP 管线见 README 的全量交付计划。"
        />
        <Tabs
          activeKey={tab}
          onChange={setTab}
          items={[
            { key: 'assess', label: '评估助手', children: <AssessForm /> },
            { key: 'patterns', label: '纹样授权库', children: <PatternLibrary /> },
            { key: 'rules', label: '工艺规则库', children: <RulesList /> },
            { key: 'eval', label: '验收评估 12/12', children: <EvalTable /> },
          ]}
        />
        <Text type="secondary" style={{ display: 'block', marginTop: 16 }}>
          后端：{API_BASE_URL} · 全部数据为合成示例，无真实工厂、客户或 IP 信息。
        </Text>
      </Content>
    </Layout>
  )
}
