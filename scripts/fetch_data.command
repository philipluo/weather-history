#!/bin/bash
# 双击执行入口
cd "$(dirname "$0")/.."
./scripts/fetch_data.sh

echo ""
echo "按 Enter 键关闭窗口..."
read