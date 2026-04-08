#!/bin/bash
# scripts/start.sh
# 启动脚本

set -e

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

echo "启动历史天气记录系统..."

# 启动后端
echo "启动后端服务..."
cd "$PROJECT_ROOT/backend"

# 创建虚拟环境（如果不存在）
if [ ! -d "venv" ]; then
    echo "创建虚拟环境..."
    python3 -m venv venv
fi

# 激活虚拟环境
source venv/bin/activate

# 安装依赖
echo "安装依赖..."
pip install -r requirements.txt --quiet

# 启动后端服务
echo "启动 FastAPI..."
uvicorn app.main:app --host 0.0.0.0 --port 8000 &
BACKEND_PID=$!

# 等待后端启动
sleep 3

# 启动前端
echo "启动前端服务..."
cd "$PROJECT_ROOT/frontend"

# 安装依赖
if [ ! -d "node_modules" ]; then
    echo "安装前端依赖..."
    npm install
fi

# 启动前端开发服务器
npm run dev &
FRONTEND_PID=$!

echo ""
echo "========================================="
echo "系统已启动!"
echo "后端地址: http://localhost:8000"
echo "API文档: http://localhost:8000/docs"
echo "前端地址: http://localhost:3000"
echo "========================================="
echo ""
echo "后端 PID: $BACKEND_PID"
echo "前端 PID: $FRONTEND_PID"
echo ""
echo "按 Ctrl+C 停止服务"

# 等待子进程
trap "kill $BACKEND_PID $FRONTEND_PID 2>/dev/null" EXIT
wait