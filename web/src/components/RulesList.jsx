import { useEffect, useState } from 'react'
import { Alert, Card, Select, Space, Table, Tag } from 'antd'
import { api } from '../api'

export default function RulesList() {
  const [rows, setRows] = useState([])
  const [total, setTotal] = useState(0)
  const [craft, setCraft] = useState('')
  const [error, setError] = useState(null)
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    setLoading(true)
    api.rules({ craft: craft || undefined })
      .then((d) => { setRows(d.rules); setTotal(d.total) })
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false))
  }, [craft])

  function checkText(r) {
    const c = r.check
    if (c.kind === 'le') return `${c.field} ≤ ${c.value}${c.unit || ''}`
    if (c.kind === 'ge') return `${c.field} ≥ ${c.value}${c.unit || ''}`
    if (c.kind === 'between') return `${c.min} ≤ ${c.field} ≤ ${c.max}${c.unit || ''}`
    if (c.kind === 'ratio_le') return `${c.field} ≤ ${c.factor} × ${c.ratio_of}`
    if (c.kind === 'ratio_ge') return `${c.field} ≥ ${c.factor} × ${c.ratio_of}`
    if (c.kind === 'remaining_ge') return `${c.base} − ${c.field} ≥ ${c.value}${c.unit || ''}`
    return c.kind
  }

  return (
    <Card title={`工艺规则库（共 ${total} 条，JSON 配置，非程序员可维护）`}>
      <Space style={{ marginBottom: 12 }}>
        <Select placeholder="产业：全部" allowClear style={{ width: 220 }} value={craft || undefined} onChange={(v) => setCraft(v || '')} options={[{ value: 'jewelry', label: '黄金珠宝' }, { value: 'woodwork', label: '古典硬木家具 / 传统雕刻' }]} />
      </Space>
      {error && <Alert type="error" message={error} style={{ marginBottom: 12 }} />}
      <Table
        size="small"
        rowKey="id"
        loading={loading}
        dataSource={rows}
        pagination={false}
        columns={[
          { title: '规则', dataIndex: 'id', width: 110 },
          { title: '工艺', dataIndex: 'technique_name', width: 80 },
          { title: '严重程度', dataIndex: 'severity', width: 90, render: (s) => (s === 'hard' ? <Tag color="red">硬规则</Tag> : <Tag color="orange">软规则</Tag>) },
          { title: '名称', dataIndex: 'name', width: 150 },
          { title: '判定条件', render: (_, r) => checkText(r) },
          { title: '说明', dataIndex: 'description' },
          { title: '可改方向', dataIndex: 'fix', width: 220 },
        ]}
      />
    </Card>
  )
}
