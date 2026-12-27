# 工艺可制造性评估助手 + 纹样授权库（任务 1724 MVP）前端

React 18 + Vite 5 + Ant Design 5（均为 MIT 协议），仅用 `fetch` 调用后端，无 axios。

## 运行

```bash
cp .env.example .env   # 按需修改 VITE_API_BASE_URL / VITE_STAFF_TOKEN
npm install
npm run dev            # http://localhost:5173
npm run build          # 产物在 dist/
npm run preview        # http://localhost:4173
```

## 页面（4 个 Tab）

- **评估助手**：选产业/工艺，填尺寸参数，一键评估；结论分可制造 / 需修改后复核 / 不可制造，不通过的规则列出原因与可改方向；带 3 个预设反例。
- **纹样授权库**：纹样表（产业/状态筛选），入库表单；授权来源与使用范围必填，缺失时后端拒绝并在表单内显示缺失字段。
- **工艺规则库**：14 条 JSON 规则的只读视图（判定条件、严重程度、可改方向）。
- **验收评估 12/12**：12 个概念用例（含 6 个不可制造反例），一键复跑，与手工期望结论逐条比对。

## API

- 后端地址：`VITE_API_BASE_URL`，默认 `http://localhost:8000`（绝对地址，**不走 dev proxy**，
  因此 `vite preview` 与 Docker 镜像同样可用）。
- 每个请求带 `Authorization: Bearer <VITE_STAFF_TOKEN>`（默认 `demo-staff-token`）。
- 后端错误体 `{"code": "...", "message": "..."}`：非 2xx 时在页面顶部以 Alert + message
  显示，从不静默吞掉。
