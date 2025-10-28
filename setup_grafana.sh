#!/bin/bash

# Grafana自动配置脚本
# 用于快速设置Grafana与智能监控系统的集成

set -e

echo "🚀 开始配置Grafana..."

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 配置变量
GRAFANA_URL="http://localhost:3000"
GRAFANA_USER="admin"
GRAFANA_PASS="admin"
API_KEY_FILE="grafana_api_key.txt"

# 函数：打印彩色消息
print_message() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

print_step() {
    echo -e "${BLUE}[STEP]${NC} $1"
}

# 函数：等待Grafana启动
wait_for_grafana() {
    print_step "等待Grafana服务启动..."
    local max_attempts=30
    local attempt=1
    
    while [ $attempt -le $max_attempts ]; do
        if curl -s -f "$GRAFANA_URL/api/health" > /dev/null 2>&1; then
            print_message "Grafana服务已启动"
            return 0
        fi
        
        echo -n "."
        sleep 2
        ((attempt++))
    done
    
    print_error "Grafana服务启动超时"
    return 1
}

# 函数：检查Grafana是否运行
check_grafana_status() {
    print_step "检查Grafana服务状态..."
    
    if ! docker ps | grep -q grafana; then
        print_warning "Grafana容器未运行，正在启动..."
        docker-compose up -d grafana
        wait_for_grafana
    else
        print_message "Grafana容器正在运行"
        if ! curl -s -f "$GRAFANA_URL/api/health" > /dev/null 2>&1; then
            wait_for_grafana
        fi
    fi
}

# 函数：生成API密钥
generate_api_key() {
    print_step "生成Grafana API密钥..."
    
    # 检查是否已存在API密钥文件
    if [ -f "$API_KEY_FILE" ]; then
        print_warning "API密钥文件已存在，跳过生成"
        return 0
    fi
    
    # 生成API密钥
    local response=$(curl -s -X POST \
        -H "Content-Type: application/json" \
        -u "$GRAFANA_USER:$GRAFANA_PASS" \
        -d '{
            "name": "n8n-integration",
            "role": "Admin"
        }' \
        "$GRAFANA_URL/api/auth/keys")
    
    if echo "$response" | grep -q '"key"'; then
        local api_key=$(echo "$response" | grep -o '"key":"[^"]*"' | cut -d'"' -f4)
        echo "$api_key" > "$API_KEY_FILE"
        print_message "API密钥已生成并保存到 $API_KEY_FILE"
        print_warning "请妥善保管此密钥，它只会显示一次"
    else
        print_error "API密钥生成失败: $response"
        return 1
    fi
}

# 函数：测试数据源连接
test_datasources() {
    print_step "测试数据源连接..."
    
    if [ ! -f "$API_KEY_FILE" ]; then
        print_error "API密钥文件不存在，请先生成API密钥"
        return 1
    fi
    
    local api_key=$(cat "$API_KEY_FILE")
    
    # 测试Prometheus数据源
    print_message "测试Prometheus数据源..."
    local prometheus_test=$(curl -s -H "Authorization: Bearer $api_key" \
        "$GRAFANA_URL/api/datasources/proxy/1/api/v1/query?query=up")
    
    if echo "$prometheus_test" | grep -q '"status":"success"'; then
        print_message "✅ Prometheus数据源连接正常"
    else
        print_warning "⚠️  Prometheus数据源连接异常"
    fi
    
    # 测试Loki数据源
    print_message "测试Loki数据源..."
    local loki_test=$(curl -s -H "Authorization: Bearer $api_key" \
        "$GRAFANA_URL/api/datasources/proxy/2/loki/api/v1/labels")
    
    if echo "$loki_test" | grep -q '"status":"success"'; then
        print_message "✅ Loki数据源连接正常"
    else
        print_warning "⚠️  Loki数据源连接异常"
    fi
}

# 函数：创建示例仪表板
create_dashboard() {
    print_step "创建智能监控仪表板..."
    
    if [ ! -f "$API_KEY_FILE" ]; then
        print_error "API密钥文件不存在，请先生成API密钥"
        return 1
    fi
    
    local api_key=$(cat "$API_KEY_FILE")
    
    # 创建仪表板JSON
    cat > dashboard.json << 'EOF'
{
  "dashboard": {
    "id": null,
    "title": "智能监控仪表板",
    "tags": ["monitoring", "ai"],
    "timezone": "browser",
    "panels": [
      {
        "id": 1,
        "title": "CPU使用率",
        "type": "stat",
        "targets": [
          {
            "expr": "100 - (avg(irate(node_cpu_seconds_total{mode=\"idle\"}[5m])) * 100)",
            "refId": "A"
          }
        ],
        "fieldConfig": {
          "defaults": {
            "thresholds": {
              "steps": [
                {"color": "green", "value": null},
                {"color": "yellow", "value": 70},
                {"color": "red", "value": 85}
              ]
            },
            "unit": "percent"
          }
        },
        "gridPos": {"h": 8, "w": 6, "x": 0, "y": 0}
      },
      {
        "id": 2,
        "title": "内存使用率",
        "type": "stat",
        "targets": [
          {
            "expr": "(1 - (node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes)) * 100",
            "refId": "A"
          }
        ],
        "fieldConfig": {
          "defaults": {
            "thresholds": {
              "steps": [
                {"color": "green", "value": null},
                {"color": "yellow", "value": 80},
                {"color": "red", "value": 90}
              ]
            },
            "unit": "percent"
          }
        },
        "gridPos": {"h": 8, "w": 6, "x": 6, "y": 0}
      }
    ],
    "time": {"from": "now-1h", "to": "now"},
    "refresh": "30s"
  },
  "folderId": 0,
  "overwrite": true
}
EOF
    
    # 创建仪表板
    local response=$(curl -s -X POST \
        -H "Authorization: Bearer $api_key" \
        -H "Content-Type: application/json" \
        -d @dashboard.json \
        "$GRAFANA_URL/api/dashboards/db")
    
    if echo "$response" | grep -q '"status":"success"'; then
        print_message "✅ 智能监控仪表板创建成功"
        local dashboard_url=$(echo "$response" | grep -o '"url":"[^"]*"' | cut -d'"' -f4)
        print_message "仪表板地址: $GRAFANA_URL$dashboard_url"
    else
        print_warning "⚠️  仪表板创建失败: $response"
    fi
    
    # 清理临时文件
    rm -f dashboard.json
}

# 函数：配置告警通知
setup_notification_channel() {
    print_step "配置告警通知渠道..."
    
    if [ ! -f "$API_KEY_FILE" ]; then
        print_error "API密钥文件不存在，请先生成API密钥"
        return 1
    fi
    
    local api_key=$(cat "$API_KEY_FILE")
    
    # 创建Webhook通知渠道
    local notification_config='{
        "name": "n8n-webhook",
        "type": "webhook",
        "settings": {
            "url": "http://host.docker.internal:8002/webhook/alert",
            "httpMethod": "POST",
            "title": "Grafana告警",
            "username": "Grafana"
        }
    }'
    
    local response=$(curl -s -X POST \
        -H "Authorization: Bearer $api_key" \
        -H "Content-Type: application/json" \
        -d "$notification_config" \
        "$GRAFANA_URL/api/alert-notifications")
    
    if echo "$response" | grep -q '"id"'; then
        print_message "✅ 告警通知渠道配置成功"
    else
        print_warning "⚠️  告警通知渠道配置失败: $response"
    fi
}

# 函数：显示配置信息
show_configuration_info() {
    print_step "配置完成！"
    
    echo ""
    echo "📊 Grafana访问信息:"
    echo "   URL: $GRAFANA_URL"
    echo "   用户名: $GRAFANA_USER"
    echo "   密码: $GRAFANA_PASS"
    echo ""
    
    if [ -f "$API_KEY_FILE" ]; then
        echo "🔑 API密钥信息:"
        echo "   密钥文件: $API_KEY_FILE"
        echo "   密钥内容: $(cat $API_KEY_FILE)"
        echo ""
    fi
    
    echo "🔗 重要链接:"
    echo "   仪表板: $GRAFANA_URL/dashboards"
    echo "   数据源: $GRAFANA_URL/datasources"
    echo "   告警规则: $GRAFANA_URL/alerting/list"
    echo ""
    
    echo "📝 下一步操作:"
    echo "   1. 访问Grafana界面查看仪表板"
    echo "   2. 在n8n中使用生成的API密钥"
    echo "   3. 导入n8n工作流: grafana-ai-monitoring-updated.json"
    echo "   4. 测试完整的监控流程"
    echo ""
}

# 主函数
main() {
    echo "🎯 Grafana智能监控系统配置脚本"
    echo "=================================="
    echo ""
    
    # 检查Docker是否运行
    if ! docker info > /dev/null 2>&1; then
        print_error "Docker未运行，请先启动Docker"
        exit 1
    fi
    
    # 执行配置步骤
    check_grafana_status
    generate_api_key
    test_datasources
    create_dashboard
    setup_notification_channel
    show_configuration_info
    
    print_message "🎉 Grafana配置完成！"
}

# 脚本入口
if [[ "${BASH_SOURCE[0]}" == "${0}" ]]; then
    main "$@"
fi