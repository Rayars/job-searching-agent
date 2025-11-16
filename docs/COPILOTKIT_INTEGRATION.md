# CopilotKit 集成指南

## 🎯 概述

已成功将 LangGraph agents 集成到 CopilotKit 中，创建了一个交互式的求职助手界面。

## 📦 集成的 Agents

### 1. **job_agent** - 职位搜索助手
- 搜索特定城市的职位
- 过滤职位信息
- 分析职位要求

### 2. **cv_agent** - 简历分析助手
- 创建和编辑简历
- 分析简历内容
- 优化简历格式

### 3. **word_agent** - 文档操作助手
- 创建 Word 文档
- 编辑简历和求职信
- 格式化文档

## 🚀 快速开始

### 方法 1: 使用启动脚本（推荐）

```bash
bash /home/mingxuan/agent-langchain/scripts/start_copilotkit.sh
```

### 方法 2: 手动启动

```bash
# 1. 进入项目目录
cd /home/mingxuan/agent-langchain/copilotkit/co

# 2. 安装依赖
pnpm install

# 3. 配置环境变量
cp .env.local.example .env.local
# 编辑 .env.local 添加必要的 API keys

# 4. 启动开发服务器
pnpm dev
```

这将同时启动：
- LangGraph Dev Server (http://localhost:2024)
- Next.js UI (http://localhost:3000)

## 🌐 访问应用

打开浏览器访问：
- **主页**: http://localhost:3000
- **求职助手**: http://localhost:3000/jobhunting ⭐

## 💬 使用示例

### 职位搜索 (job_agent)

```
用户: 搜索北京的 Python 工程师职位，薪资 20K 以上
AI: [搜索并显示相关职位]
```

### 简历分析 (cv_agent)

```
用户: 创建一份软件工程师的简历
AI: [创建简历并显示]
```

### 文档操作 (word_agent)

```
用户: 创建一个名为 cover_letter.docx 的求职信
AI: [创建文档并确认]
```

## 🎨 功能特性

### 1. 多 Agent 支持
- 在同一个界面中切换不同的 agent
- 每个 agent 有独立的状态管理
- 实时显示 agent 的工作状态

### 2. 交互式 UI
- 实时更新搜索结果
- 动态显示简历和文档列表
- 可视化 agent 的操作过程

### 3. 共享状态
- Frontend Actions 实现前后端状态同步
- 实时反馈 agent 的操作结果

### 4. Generative UI
- 动态生成职位详情卡片
- 可扩展的组件系统

## 📁 项目结构

```
copilotkit/co/
├── src/
│   ├── app/
│   │   ├── api/
│   │   │   └── copilotkit/
│   │   │       └── route.ts          # Agent 配置
│   │   ├── jobhunting/
│   │   │   └── page.tsx              # 求职助手页面
│   │   ├── layout.tsx
│   │   └── page.tsx                  # 主页
│   └── ...
├── .env.local                        # 环境变量
├── package.json
└── ...
```

## ⚙️ 配置说明

### 环境变量 (.env.local)

```bash
# LangGraph 部署 URL
LANGGRAPH_DEPLOYMENT_URL=http://localhost:2024

# LangSmith API Key (可选，用于追踪)
LANGSMITH_API_KEY=your-key

# XAI API Key (用于 Grok 模型)
XAI_API_KEY=your-xai-key

# Next.js 配置
NEXT_PUBLIC_API_URL=http://localhost:3000
```

### Agent 配置 (route.ts)

```typescript
const runtime = new CopilotRuntime({
  agents: {
    "job_agent": new LangGraphAgent({
      deploymentUrl: "http://localhost:2024",
      graphId: "job_agent",
    }),
    // ... 其他 agents
  }
});
```

## 🔧 开发说明

### 添加新的 Agent

1. 在 `src/agent/` 中创建新的 agent
2. 在 `langgraph.json` 中注册
3. 在 `route.ts` 中添加配置
4. 在 UI 中添加相应的前端逻辑

### 添加 Frontend Actions

```typescript
useCopilotAction({
  name: "actionName",
  parameters: [
    { name: "param", type: "string", required: true }
  ],
  handler: ({ param }) => {
    // 处理逻辑
  },
});
```

### 添加 Generative UI

```typescript
useCopilotAction({
  name: "show_something",
  available: "disabled",
  render: ({ args }) => {
    return <YourComponent {...args} />
  },
});
```

## 🐛 故障排除

### LangGraph 连接失败

**问题**: `Failed to connect to LangGraph server`

**解决方案**:
1. 确保 LangGraph dev server 正在运行
2. 检查 `LANGGRAPH_DEPLOYMENT_URL` 配置
3. 验证端口 2024 未被占用

### Agent 未找到

**问题**: `Invalid assistant: 'xxx'`

**解决方案**:
1. 检查 `langgraph.json` 中是否注册了该 agent
2. 确保 agent 文件中导出了 `graph` 对象
3. 重启 LangGraph dev server

### UI 不更新

**问题**: 状态变化但 UI 不更新

**解决方案**:
1. 检查 `useState` 或 `useCoAgent` 是否正确使用
2. 确保调用了 `setState` 方法
3. 检查浏览器控制台是否有错误

## 📚 相关文档

- [CopilotKit 官方文档](https://docs.copilotkit.ai/)
- [LangGraph 文档](https://langchain-ai.github.io/langgraph/)
- [Next.js 文档](https://nextjs.org/docs)

## 🎯 下一步

1. **添加文件上传功能**
   - 支持上传简历 PDF
   - 支持上传职位描述文档

2. **增强 UI**
   - 添加更多动画效果
   - 优化移动端体验

3. **集成更多工具**
   - 添加邮件发送功能
   - 集成日历管理

4. **部署到生产环境**
   - 配置 LangGraph Cloud
   - 部署到 Vercel

## 🤝 贡献

欢迎提交 PR 和 Issue！

## 📝 更新日志

### 2025-11-17
- ✅ 集成 job_agent, cv_agent, word_agent
- ✅ 创建求职助手专用页面
- ✅ 添加多 agent 切换功能
- ✅ 实现前端状态管理
- ✅ 添加启动脚本
