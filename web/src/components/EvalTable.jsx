import { useEffect, useState } from 'react'
import { Alert, Button, Card, Space, Table, Tag, Typography } from 'antd'
import { api } from '../api'

const { Text } = Typography

const VERDICT_LABEL = {
  manufacturable: '可制造',
  needs_revision: '需修改后复核',
  not_manufacturable: '不可制造',
}

export default function EvalTable() {
  const [cases, setCases] = useState([])
  const [evalOut, setEvalOut] = useState(null)
  const [error, setError] = useState(null)
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    api.assessCases()
      .then((d) => setCases(d.cases))
      .catch((e) => setError(e.message))
  }, [])

  async function runEval() {
    setLoading(true)
    setError(null)
    try {
      const out = await api.assessEval()
      setEvalOut(out)
    } catch (e) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }

  const evalById = {}
  if (evalOut) {
    for (const r of evalOut.results) evalById[r.id] = r
  }

  return (
    <Card
      title="验收评估：12 个概念用例（含 6 个不可制造反例）"
      extra={<Button type="primary" onClick={runEval} loading={loading}>运行全部评估</Button>}
    >
      <Text type="secondary">期望结论由工艺师按 backend/rules/*.json 手工算出；一键复跑，结论必须 12/12 一致才算通过（任务验收标准 3）。</Text>
      {error && <Alert type="error" message={error} style={{ marginTop: 12 }} />}
      {evalOut && (
        <Alert
          style={{ marginTop: 12 }}
          type={evalOut.passed === evalOut.total ? 'success' : 'error'}
          message={`评估结果：${evalOut.passed}/${evalOut.total} 通过（通过率 ${(evalOut.pass_rate * 100).toFixed(0)}%）`}
        />
      )}
      <Table
        style={{ marginTop: 12 }}
        size="small"
        rowKey="id"
        dataSource={cases}
        pagination={false}
        columns={[
          { title: '用例', dataIndex: 'id', width: 60 },
          { title: '概念', dataIndex: 'name', width: 260 },
          { title: '产业', dataIndex: 'craft', width: 90, render: (c) => (c === 'jewelry' ? '珠宝' : '木作') },
          { title: '工艺', dataIndex: 'technique', width: 90 },
          { title: '期望结论', dataIndex: 'expected_verdict', width: 120, render: (v) => VERDICT_LABEL[v] },
          { title: '期望不通过规则', dataIndex: 'expected_failed_rule_ids', render: (ids) => (ids.length ? ids.join(', ') : '—') },
          {
            title: '复跑结果', width: 220,
            render: (_, c) => {
              const r = evalById[c.id]
              if (!r) return <Text type="secondary">未运行</Text>
              return (
                <Space>
                  {r.match ? <Tag color="green">一致</Tag> : <Tag color="red">不一致</Tag>}
                  <Text>{VERDICT_LABEL[r.verdict]}</Text>
                  <Text type="secondary">{r.failed_rule_ids.join(', ') || '—'}</Text>
                </Space>
              )
            },
          },
        ]}
      />
    </Card>
  )
}
