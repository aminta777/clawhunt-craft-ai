import { useState } from 'react'
import { Alert, Button, Card, Form, Input, InputNumber, Select, Space, Table, Tag, Typography } from 'antd'
import { api } from '../api'

const { Title, Text } = Typography

const CRAFTS = [
  { value: 'jewelry', label: '黄金珠宝' },
  { value: 'woodwork', label: '古典硬木家具 / 传统雕刻' },
]

const TECHNIQUES = {
  jewelry: [
    { value: 'setting', label: '镶嵌' },
    { value: 'casting', label: '铸造' },
    { value: 'engraving', label: '錾刻' },
  ],
  woodwork: [
    { value: 'joinery', label: '榫卯' },
    { value: 'carving', label: '雕刻' },
    { value: 'finishing', label: '表面处理' },
  ],
}

// Numeric fields per technique, shown as inputs in the form.
const PARAM_FIELDS = {
  setting: [
    { name: 'stone_diameter_mm', label: '石径 (mm)', min: 0 },
    { name: 'prong_width_mm', label: '爪宽 (mm)', min: 0 },
  ],
  casting: [
    { name: 'wall_thickness_mm', label: '壁厚 (mm)', min: 0 },
    { name: 'min_feature_mm', label: '最小特征 (mm)', min: 0 },
  ],
  engraving: [
    { name: 'wall_thickness_mm', label: '壁厚 (mm)', min: 0 },
    { name: 'engraving_depth_mm', label: '錾刻深度 (mm)', min: 0 },
    { name: 'line_width_mm', label: '线宽 (mm)', min: 0 },
  ],
  joinery: [
    { name: 'thickness_mm', label: '构件厚度 (mm)', min: 0 },
    { name: 'tenon_width_mm', label: '榫头宽度 (mm)', min: 0 },
    { name: 'tenon_thickness_mm', label: '榫头厚度 (mm)', min: 0 },
    { name: 'mortise_depth_mm', label: '榫槽深度 (mm)', min: 0 },
    { name: 'joint_gap_mm', label: '配合间隙 (mm)', min: 0, step: 0.01 },
  ],
  carving: [
    { name: 'thickness_mm', label: '板厚 (mm)', min: 0 },
    { name: 'carving_depth_mm', label: '雕刻深度 (mm)', min: 0 },
  ],
  finishing: [
    { name: 'moisture_pct', label: '含水率 (%)', min: 0 },
    { name: 'sandpaper_grit', label: '打磨目数', min: 0 },
  ],
}

const VERDICT_TAG = {
  manufacturable: <Tag color="green">可制造</Tag>,
  needs_revision: <Tag color="orange">需修改后复核</Tag>,
  not_manufacturable: <Tag color="red">不可制造</Tag>,
}

const PRESETS = [
  { label: '示例：爪镶主石 10mm（反例）', craft: 'jewelry', technique: 'setting', setting_style: 'claw', params: { stone_diameter_mm: 10, prong_width_mm: 1.2 } },
  { label: '示例：浮雕 9mm / 板厚 12mm（反例）', craft: 'woodwork', technique: 'carving', params: { thickness_mm: 12, carving_depth_mm: 9 } },
  { label: '示例：上漆含水率 10% / 240目', craft: 'woodwork', technique: 'finishing', params: { moisture_pct: 10, sandpaper_grit: 240 } },
]

export default function AssessForm() {
  const [form] = Form.useForm()
  const [craft, setCraft] = useState('jewelry')
  const [technique, setTechnique] = useState('setting')
  const [result, setResult] = useState(null)
  const [error, setError] = useState(null)
  const [loading, setLoading] = useState(false)

  const fields = PARAM_FIELDS[technique] || []

  async function onFinish(values) {
    setError(null)
    setResult(null)
    setLoading(true)
    try {
      const params = {}
      for (const f of fields) {
        if (values[f.name] !== undefined && values[f.name] !== null) params[f.name] = values[f.name]
      }
      if (technique === 'setting' && values.setting_style) params.setting_style = values.setting_style
      const out = await api.assess({ craft, technique, params })
      setResult(out)
    } catch (e) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }

  function loadPreset(p) {
    setCraft(p.craft)
    setTechnique(p.technique)
    form.setFieldsValue({ craft: p.craft, technique: p.technique, setting_style: p.setting_style, ...p.params })
    setResult(null)
    setError(null)
  }

  return (
    <Card title="工艺可制造性评估助手" extra={<Text type="secondary">规则见 backend/rules/*.json，可直接改阈值</Text>}>
      <Space wrap style={{ marginBottom: 16 }}>
        {PRESETS.map((p) => (
          <Button key={p.label} size="small" onClick={() => loadPreset(p)}>{p.label}</Button>
        ))}
      </Space>
      <Form form={form} layout="inline" initialValues={{ craft: 'jewelry', technique: 'setting', setting_style: 'claw' }} onFinish={onFinish} style={{ rowGap: 12 }}>
        <Form.Item label="产业" name="craft">
          <Select style={{ width: 220 }} options={CRAFTS} onChange={(v) => { setCraft(v); const t = TECHNIQUES[v][0].value; setTechnique(t); form.setFieldsValue({ technique: t }) }} />
        </Form.Item>
        <Form.Item label="工艺" name="technique">
          <Select style={{ width: 140 }} options={TECHNIQUES[craft]} onChange={(v) => setTechnique(v)} />
        </Form.Item>
        {technique === 'setting' && (
          <Form.Item label="镶嵌方式" name="setting_style">
            <Select style={{ width: 120 }} options={[{ value: 'claw', label: '爪镶' }, { value: 'pave', label: '密镶' }]} />
          </Form.Item>
        )}
        {fields.map((f) => (
          <Form.Item key={f.name} label={f.label} name={f.name}>
            <InputNumber min={f.min} step={f.step || 0.1} style={{ width: 120 }} />
          </Form.Item>
        ))}
        <Form.Item>
          <Button type="primary" htmlType="submit" loading={loading}>评估</Button>
        </Form.Item>
      </Form>

      {error && <Alert type="error" message={error} style={{ marginTop: 16 }} />}
      {result && (
        <div style={{ marginTop: 16 }}>
          <Space>
            <Text strong>结论：</Text>
            {VERDICT_TAG[result.verdict]}
            <Text type="secondary">共检查 {result.checked} 条规则，通过 {result.passed.length} 条；跳过 {result.skipped.length} 条（缺少参数）</Text>
          </Space>
          {result.failed.length > 0 && (
            <Table
              style={{ marginTop: 12 }}
              size="small"
              rowKey="rule_id"
              pagination={false}
              dataSource={result.failed}
              columns={[
                { title: '规则', dataIndex: 'rule_id', width: 110 },
                { title: '严重程度', dataIndex: 'severity', width: 90, render: (s) => (s === 'hard' ? <Tag color="red">硬规则</Tag> : <Tag color="orange">软规则</Tag>) },
                { title: '不通过原因', dataIndex: 'reason' },
                { title: '可改方向', dataIndex: 'fix' },
              ]}
            />
          )}
          {result.failed.length === 0 && <Alert type="success" message="全部规则通过，可以制造。" style={{ marginTop: 12 }} />}
        </div>
      )}
    </Card>
  )
}
