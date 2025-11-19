#!/bin/bash

# CopilotKit 求职助手启动脚本

echo "=================================="
echo "启动求职助手 - CopilotKit 版本"
echo "=================================="

# 颜色定义
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# 检查是否在正确的目录
if [ ! -f "package.json" ]; then
    echo -e "${YELLOW}警告: 未找到 package.json，切换到 copilotkit/co 目录${NC}"
    cd /home/mingxuan/agent-langchain/copilotkit/co
fi

echo ""
echo -e "${BLUE}步骤 1: 检查依赖${NC}"
if [ ! -d "node_modules" ]; then
    echo "安装 Node.js 依赖..."
    pnpm install
else
    echo "✓ 依赖已安装"
fi

echo ""
echo -e "${BLUE}步骤 2: 检查环境变量${NC}"
if [ ! -f ".env.local" ]; then
    echo -e "${YELLOW}创建 .env.local 文件...${NC}"
    cat > .env.local << EOF
LANGGRAPH_DEPLOYMENT_URL=http://localhost:2024
LANGSMITH_API_KEY=
XAI_API_KEY=
NEXT_PUBLIC_API_URL=http://localhost:3000
EOF
    echo "✓ .env.local 已创建"
else
    echo "✓ .env.local 已存在"
fi

echo ""
echo -e "${BLUE}步骤 3: 启动服务${NC}"
echo ""
echo "将启动以下服务:"
echo "  🔹 LangGraph Dev Server (端口 2024)"
echo "  🔹 Next.js UI (端口 3000)"
echo ""
echo -e "${GREEN}访问 http://localhost:3000/jobhunting 开始使用${NC}"
echo ""
echo "按 Ctrl+C 停止所有服务"
echo ""

# 启动开发服务器（包括 LangGraph 和 UI）
pnpm dev
