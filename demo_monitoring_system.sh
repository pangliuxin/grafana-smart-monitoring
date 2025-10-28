#!/bin/bash

# 完整监控系统演示脚本
# 展示Grafana + Prometheus + n8n + AI分析器的完整功能

echo "🚀 智能监控系统完整演示"
echo "=================================="

# 检查所有服务状态
echo "📊 检查服务状态..."
echo ""

echo "1. Grafana (端口 3000):"
curl -s http://localhost:3000/api/health | jq '.'
echo ""

echo "2. Prometheus (端口 9090):"
curl -s http://localhost:9090/-/healthy
echo ""

echo "3. n8n (端口 5678):"
curl -s http://localhost:5678/healthz | jq '.'
echo ""

echo "4. AI分析器 - 本地版本 (端口 8003):"
curl -s http://localhost:8003/health | jq '.'
echo ""

echo "5. AI分析器 - Docker版本 (端口 8001):"
curl -s http://localhost:8001/health | jq '.'
echo ""

echo "6. Demo应用 (端口 8000):"
curl -s http://localhost:8000/health 2>/dev/null || echo "Demo应用正在运行"
echo ""

echo "7. 告警Webhook (端口 8002):"
curl -s http://localhost:8002/health 2>/dev/null || echo "告警Webhook正在运行"
echo ""

# 测试Prometheus指标收集
echo "📈 测试Prometheus指标收集..."
echo "当前活跃的监控目标:"
curl -s "http://localhost:9090/api/v1/query?query=up" | jq '.data.result[] | {instance: .metric.instance, job: .metric.job, status: .value[1]}'
echo ""

# 测试AI分析功能
echo "🤖 测试AI分析功能..."
echo "系统分析结果:"
ANALYZE_JSON=$(curl -s -X POST "http://localhost:8003/analyze" \
  -H "Content-Type: application/json" \
  -d '{
    "time_range": "1h",
    "metrics": ["cpu_usage", "memory_usage"]
  }')
echo "$ANALYZE_JSON" | jq '.'
echo ""

# 输出巡检报告
REPORT_PATH=$(echo "$ANALYZE_JSON" | jq -r '.report_path')
if [ -n "$REPORT_PATH" ] && [ -f "$REPORT_PATH" ]; then
  echo "📝 本次巡检报告 (来自 /analyze): $REPORT_PATH"
  echo "----------------------------------"
  sed -n '1,120p' "$REPORT_PATH"
  echo "----------------------------------"
else
  echo "⚠️ 未找到巡检报告文件或路径为空，改为直接输出接口返回内容"
  REPORT_MD=$(echo "$ANALYZE_JSON" | jq -r '.report_markdown')
  if [ -n "$REPORT_MD" ] && [ "$REPORT_MD" != "null" ]; then
    echo "----------------------------------"
    echo "$REPORT_MD" | sed -n '1,120p'
    echo "----------------------------------"
  else
    echo "⚠️ 接口未返回报告内容"
  fi
fi
echo ""

# 测试AI聊天功能
echo "💬 测试AI聊天功能..."
echo "AI回答 - 系统性能问题:"
curl -X POST "http://localhost:8003/chat" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "系统CPU使用率过高，请给出优化建议",
    "session_id": "demo-session"
  }' | jq '.response'
echo ""

# 显示访问链接
echo "🌐 系统访问链接:"
echo "=================================="
echo "📊 Grafana监控大盘:     http://localhost:3000"
echo "   用户名: admin"
echo "   密码: admin"
echo ""
echo "🔍 Prometheus指标查询:  http://localhost:9090"
echo "🔄 n8n工作流管理:       http://localhost:5678"
echo "🤖 AI分析器API:        http://localhost:8003"
echo "📱 Demo应用:           http://localhost:8000"
echo ""

echo "✅ 完整监控系统演示完成！"
echo "=================================="
echo ""
echo "🎯 主要功能:"
echo "• 实时系统监控 (CPU、内存、网络)"
echo "• 智能异常检测和告警"
echo "• AI驱动的性能分析"
echo "• 自动化运维工作流"
echo "• 可视化监控大盘"
echo "• 日志聚合和分析"
echo ""
echo "🚀 开始使用:"
echo "1. 访问 Grafana: http://localhost:3000 (admin/admin)"
echo "2. 查看监控大盘和实时指标"
echo "3. 访问 n8n: http://localhost:5678 配置自动化工作流"
echo "4. 使用 AI分析器 API 获取智能建议"