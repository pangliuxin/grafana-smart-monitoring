#!/bin/bash

# n8n认证凭据配置脚本
# 此脚本将帮助您在n8n中配置正确的认证凭据

echo "🔧 n8n节点配置助手"
echo "=================="

# 检查Grafana API密钥文件
if [ -f "grafana_api_key.txt" ]; then
    API_KEY=$(cat grafana_api_key.txt)
    echo "✅ 找到Grafana API密钥: ${API_KEY:0:20}..."
else
    echo "❌ 未找到grafana_api_key.txt文件"
    echo "请先运行 ./setup_grafana.sh 生成API密钥"
    exit 1
fi

# 检查n8n是否运行
echo ""
echo "🔍 检查n8n服务状态..."
if curl -s http://localhost:5678/healthz > /dev/null; then
    echo "✅ n8n服务运行正常"
else
    echo "❌ n8n服务未运行，请先启动n8n"
    echo "运行命令: docker-compose up -d n8n"
    exit 1
fi

# 显示配置步骤
echo ""
echo "📋 请按照以下步骤在n8n中配置认证凭据："
echo ""
echo "1️⃣ 打开n8n界面: http://localhost:5678"
echo ""
echo "2️⃣ 创建Grafana API认证凭据："
echo "   - 点击右上角的 'Settings' (设置)"
echo "   - 选择 'Credentials' (凭据)"
echo "   - 点击 '+ Add Credential' (添加凭据)"
echo "   - 选择 'Header Auth' 类型"
echo "   - 填写以下信息："
echo "     Credential Name: Grafana-API-Auth"
echo "     Header Name: Authorization"
echo "     Header Value: Bearer $API_KEY"
echo "   - 点击 'Save' 保存"
echo ""
echo "3️⃣ 在HTTP请求节点中使用认证："
echo "   - 在节点的 'Authentication' 部分"
echo "   - 选择 'Predefined Credential Type'"
echo "   - 选择 'Header Auth'"
echo "   - 在下拉菜单中选择 'Grafana-API-Auth'"
echo ""

# 创建n8n配置文件
echo "📄 创建n8n配置参考文件..."
cat > n8n_node_config.json << EOF
{
  "grafana_query_node": {
    "name": "查询Grafana服务状态",
    "type": "n8n-nodes-base.httpRequest",
    "parameters": {
      "method": "GET",
      "url": "http://host.docker.internal:3000/api/datasources/proxy/1/api/v1/query",
      "authentication": "predefinedCredentialType",
      "nodeCredentialType": "httpHeaderAuth",
      "sendQuery": true,
      "queryParameters": {
        "parameters": [
          {
            "name": "query",
            "value": "up"
          }
        ]
      }
    }
  },
  "cpu_query_node": {
    "name": "查询CPU使用率",
    "type": "n8n-nodes-base.httpRequest",
    "parameters": {
      "method": "GET",
      "url": "http://host.docker.internal:3000/api/datasources/proxy/1/api/v1/query",
      "authentication": "predefinedCredentialType",
      "nodeCredentialType": "httpHeaderAuth",
      "sendQuery": true,
      "queryParameters": {
        "parameters": [
          {
            "name": "query",
            "value": "100 - (avg(irate(node_cpu_seconds_total{mode=\"idle\"}[5m])) * 100)"
          }
        ]
      }
    }
  },
  "ai_analyzer_node": {
    "name": "AI智能分析",
    "type": "n8n-nodes-base.httpRequest",
    "parameters": {
      "method": "POST",
      "url": "http://localhost:8003/analyze",
      "sendBody": true,
      "bodyContentType": "json",
      "jsonBody": "={{ { \"metrics\": { \"service_status\": \$node[\"查询Grafana服务状态\"].json, \"cpu_usage\": \$node[\"查询CPU使用率\"].json } } }}",
      "options": {
        "headers": {
          "Content-Type": "application/json"
        }
      }
    }
  },
  "alert_webhook_node": {
    "name": "发送告警",
    "type": "n8n-nodes-base.httpRequest",
    "parameters": {
      "method": "POST",
      "url": "http://localhost:8002/webhook/alert",
      "sendBody": true,
      "bodyContentType": "json",
      "jsonBody": "={{ { \"alert_id\": \$runIndex + \"_\" + \$now, \"timestamp\": \$now, \"title\": \$node[\"AI智能分析\"].json.title, \"severity\": \$node[\"AI智能分析\"].json.severity, \"summary\": \$node[\"AI智能分析\"].json.summary, \"details\": \$node[\"AI智能分析\"].json.details, \"recommendations\": \$node[\"AI智能分析\"].json.recommendations } }}",
      "options": {
        "headers": {
          "Content-Type": "application/json"
        }
      }
    }
  }
}
EOF

echo "✅ 配置文件已创建: n8n_node_config.json"
echo ""

# 测试API连接
echo "🧪 测试API连接..."
echo ""
echo "测试Grafana API连接:"
if curl -s -H "Authorization: Bearer $API_KEY" \
   "http://localhost:3000/api/datasources/proxy/1/api/v1/query?query=up" | jq . > /dev/null 2>&1; then
    echo "✅ Grafana API连接成功"
else
    echo "❌ Grafana API连接失败，请检查配置"
fi

echo ""
echo "测试AI分析器连接:"
if curl -s http://localhost:8003/health | jq . > /dev/null 2>&1; then
    echo "✅ AI分析器连接成功"
else
    echo "❌ AI分析器连接失败，请检查服务状态"
fi

echo ""
echo "测试告警Webhook连接:"
if curl -s http://localhost:8002/health | jq . > /dev/null 2>&1; then
    echo "✅ 告警Webhook连接成功"
else
    echo "❌ 告警Webhook连接失败，请检查服务状态"
fi

echo ""
echo "🎯 下一步操作："
echo "1. 访问 http://localhost:5678 打开n8n界面"
echo "2. 按照上述步骤配置认证凭据"
echo "3. 导入工作流文件: grafana-ai-monitoring-updated.json"
echo "4. 配置各个节点使用正确的认证凭据"
echo "5. 测试工作流执行"
echo ""
echo "📚 详细配置指南请参考: n8n-node-configuration-guide.md"
EOF