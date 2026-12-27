import { useCallback, useEffect, useState } from 'react'
import { Alert, Button, Card, Form, Input, Modal, Select, Space, Table, Tag, Typography } from 'antd'
import { api } from '../api'

const { Text } = Typography

export default function PatternLibrary() {
  const [rows, setRows] = useState([])
  const [total, setTotal] = useState(0)
  const [byCraft, setByCraft] = useState({})
  const [craft, setCraft] = useState('')
  const [status, setStatus] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  const [modalOpen, setModalOpen] = useState(false)
  const [form] = Form.useForm()

  const load = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const data = await api.patterns({ craft: craft || undefined, status: status || undefined })
      setRows(data.patterns)
      setTotal(data.total)
      setByCraft(data.by_craft)
    } catch (e) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }, [craft, status])

  useEffect(() => { load() }, [load])

  async function onCreate(values) {
    try {
      await api.createPattern(values)
      setModalOpen(false)
      form.resetFields()
      await load()
    } catch (e) {
      // Surface the backend's missing-field message inside the modal.
      form.setFields([{ name: 'license_source', errors: [e.message] }])
    }
  }

  return (
    <Card
      title={`纹样授权库（共 ${total} 条；珠宝 ${byCraft.jewelry || 0} / 木作 ${byCraft.woodwork || 0}）`}
      extra={<Button type="primary" onClick={() => setModalOpen(true)}>入库新纹样</Button>}
    >
      <Space style={{ marginBottom: 12 }}>
        <Select placeholder="产业：全部" allowClear style={{ width: 200 }} value={craft || undefined} onChange={(v) => setCraft(v || '')} options={[{ value: 'jewelry', label: '黄金珠宝' }, { value: 'woodwork', label: '古典硬木家具 / 传统雕刻' }]} />
        <Select placeholder="状态：全部" allowClear style={{ width: 140 }} value={status || undefined} onChange={(v) => setStatus(v || '')} options={[{ value: 'active', label: '有效' }, { value: 'expired', label: '已过期' }, { value: 'pending', label: '待审核' }]} />
        <Button onClick={load}>刷新</Button>
      </Space>
      {error && <Alert type="error" message={error} style={{ marginBottom: 12 }} />}
      <Table
        size="small"
        rowKey="id"
        loading={loading}
        dataSource={rows}
        pagination={{ pageSize: 12 }}
        columns={[
          { title: '编号', dataIndex: 'code', width: 90 },
          { title: '纹样', dataIndex: 'name', width: 160 },
          { title: '产业', dataIndex: 'craft', width: 100, render: (c) => (c === 'jewelry' ? '黄金珠宝' : '木作') },
          { title: '类型', dataIndex: 'motif_type', width: 70 },
          { title: '产区', dataIndex: 'region', width: 90 },
          { title: '授权来源（必填）', dataIndex: 'license_source' },
          { title: '使用范围（必填）', dataIndex: 'usage_scope' },
          { title: '授权到期', dataIndex: 'license_expiry', width: 110 },
          { title: '状态', dataIndex: 'status', width: 80, render: (s) => (s === 'active' ? <Tag color="green">有效</Tag> : s === 'expired' ? <Tag color="red">已过期</Tag> : <Tag>待审核</Tag>) },
        ]}
      />
      <Text type="secondary">入库强制校验：缺授权来源或使用范围会被拒绝，并明确指出缺哪个字段（后端返回 missing_license_fields）。</Text>

      <Modal title="入库新纹样" open={modalOpen} onCancel={() => setModalOpen(false)} footer={null}>
        <Form form={form} layout="vertical" onFinish={onCreate} initialValues={{ craft: 'jewelry', motif_type: '几何', region: '示例产区A', status: 'active' }}>
          <Form.Item label="纹样名称" name="name" rules={[{ required: true, message: '请填写纹样名称' }]}>
            <Input placeholder="例如：海浪纹-示例25" />
          </Form.Item>
          <Form.Item label="产业" name="craft"><Select options={[{ value: 'jewelry', label: '黄金珠宝' }, { value: 'woodwork', label: '古典硬木家具 / 传统雕刻' }]} /></Form.Item>
          <Form.Item label="类型" name="motif_type"><Input /></Form.Item>
          <Form.Item label="产区" name="region"><Input /></Form.Item>
          <Form.Item label="授权来源（必填）" name="license_source" rules={[{ required: true, message: '授权来源必填，缺失会被后端拒绝入库' }]}>
            <Input placeholder="例如：自有版权 / 公共领域 / 授权-示例机构A" />
          </Form.Item>
          <Form.Item label="使用范围（必填）" name="usage_scope" rules={[{ required: true, message: '使用范围必填，缺失会被后端拒绝入库' }]}>
            <Input placeholder="例如：珠宝吊饰-限量500件" />
          </Form.Item>
          <Form.Item label="授权到期" name="license_expiry"><Input placeholder="YYYY-MM-DD，可空" /></Form.Item>
          <Form.Item><Button type="primary" htmlType="submit">入库</Button></Form.Item>
        </Form>
      </Modal>
    </Card>
  )
}
