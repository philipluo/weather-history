#!/bin/bash
# scripts/fetch_data.sh
# 数据采集脚本 - 双击执行

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LOG_DIR="$PROJECT_ROOT/logs"
LOG_FILE="$LOG_DIR/fetch.log"

# 创建日志目录
mkdir -p "$LOG_DIR"

log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $1" | tee -a "$LOG_FILE"
}

# 检测后端服务是否运行
check_backend() {
    curl -s http://localhost:8000/health > /dev/null 2>&1
    return $?
}

# 后端进程 PID（如果由本脚本启动）
BACKEND_PID=""
STARTED_BY_US=false

# 启动后端服务
start_backend() {
    log "后端服务未启动，正在启动..."
    cd "$PROJECT_ROOT/backend"

    if [ ! -d "venv" ]; then
        log "错误：虚拟环境不存在，请先运行 scripts/start.sh"
        return 1
    fi

    source venv/bin/activate
    uvicorn app.main:app --host 0.0.0.0 --port 8000 > /dev/null 2>&1 &
    BACKEND_PID=$!
    STARTED_BY_US=true

    # 等待服务启动（最多等待30秒）
    for i in {1..30}; do
        sleep 1
        if check_backend; then
            log "后端服务启动成功 (PID: $BACKEND_PID)"
            return 0
        fi
    done
    log "错误：后端服务启动超时"
    return 1
}

# 清理：如果是我们启动的后端，则关闭它
cleanup() {
    if [ "$STARTED_BY_US" = true ] && [ -n "$BACKEND_PID" ]; then
        log "关闭本脚本启动的后端服务 (PID: $BACKEND_PID)..."
        kill $BACKEND_PID 2>/dev/null
        wait $BACKEND_PID 2>/dev/null
    fi
}

# 注册清理函数
trap cleanup EXIT

# 主流程
log "========== 开始数据采集 =========="

# 1. 检查并启动后端
if ! check_backend; then
    start_backend
    if [ $? -ne 0 ]; then
        exit 1
    fi
fi

# 2. 执行第一个采集命令 (Weather.com)
log "执行：Weather.com 数据采集..."
response1=$(curl -s -X POST "http://localhost:8000/api/admin/fetch?source=weathercom")
log "响应: $response1"

# 3. 执行第二个采集命令 (QWeather)
log "执行：QWeather 数据采集..."
response2=$(curl -s -X POST "http://localhost:8000/api/admin/fetch")
log "响应: $response2"

log "========== 数据采集完成 =========="