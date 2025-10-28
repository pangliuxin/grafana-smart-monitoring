# Grafana智能监控系统

基于n8n的Grafana智能监控和告警系统，集成AI分析功能，实现自动化监控、异常检测和智能告警。

## 🚀 系统架构

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Grafana       │    │   Prometheus    │    │   AI Analyzer   │
│   (可视化)      │◄───┤   (指标收集)    │◄───┤   (智能分析)    │
│   :3000         │    │   :9090         │    │   :8003         │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         │              ┌─────────────────┐              │
         │              │   Node Exporter │              │
         │              │   (系统指标)    │              │
         │              │   :9100         │              │
         │              └─────────────────┘              │
         │                                               │
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Alertmanager  │    │      n8n        │    │   Demo App      │
│   (告警管理)    │    │   (工作流)      │    │   (演示应用)    │
│   :9093         │    │   :5678         │    │   :8080         │
└─────────────────┘    └─────────────────┘    └─────────────────┘
```

## 📋 功能特性

### 🔍 智能监控
- **实时指标收集**: 通过Prometheus收集系统和应用指标
- **AI异常检测**: 基于机器学习的异常检测算法
- **趋势分析**: 自动识别性能趋势和模式
- **智能告警**: 减少误报，提高告警准确性

### 💬 对话式查询
- **自然语言查询**: 支持中文对话式系统状态查询
- **智能问答**: AI驱动的监控数据解释和建议
- **会话管理**: 支持多轮对话和上下文理解

### 🔄 自动化工作流
- **n8n集成**: 可视化工作流编排
- **自动化响应**: 基于告警的自动化处理流程
- **灵活配置**: 支持自定义监控和响应策略

## 🛠️ 快速开始

### 前置要求
- Docker Desktop
- Docker Compose
- macOS (已测试)

### 1. 启动系统
```bash
# 启动所有服务
docker compose up -d

# 检查服务状态
docker compose ps
```

### 2. 访问服务

| 服务 | 地址 | 用途 |
|------|------|------|
| Grafana | http://localhost:3000 | 监控仪表板 |
| Prometheus | http://localhost:9090 | 指标查询 |
| AI分析器 | http://localhost:8003 | AI分析API |
| n8n | http://localhost:5678 | 工作流管理 |
| Alertmanager | http://localhost:9093 | 告警管理 |
| Demo App | http://localhost:8080 | 演示应用 |

### 3. 默认登录信息

**Grafana**
- 用户名: `admin`
- 密码: `admin`

## 📊 使用指南

### AI分析器API

#### 健康检查
```bash
curl http://localhost:8003/health
```

#### 系统分析
```bash
curl -X POST http://localhost:8003/analyze \
  -H "Content-Type: application/json" \
  -d '{
    "time_range": "1h",
    "metrics": ["cpu_usage", "memory_usage"]
  }'
```

#### 对话查询
```bash
curl -X POST http://localhost:8003/chat \
  -H "Content-Type: application/json" \
  -d '{
    "query": "系统状态如何？",
    "session_id": "user_session_123"
  }'
```

### n8n工作流配置

系统包含预配置的智能监控工作流：
1. **导入工作流**: 使用 `n8n-workflow-real-data.json` 文件
2. **配置节点**: 确保所有服务地址正确
3. **启动工作流**: 开始自动化监控

## 🚨 故障排除

### 常见问题

#### 端口冲突
```bash
# 检查端口占用
lsof -i :3000
lsof -i :9090
lsof -i :8003

# 停止冲突服务或修改docker-compose.yml中的端口映射
```

#### 容器启动失败
```bash
# 查看容器日志
docker logs grafana
docker logs prometheus
docker logs ai-analyzer

# 重启特定服务
docker compose restart <service-name>
```

## 📈 系统监控

当前系统正在监控以下指标：
- **系统指标**: CPU、内存、磁盘、网络
- **应用指标**: HTTP请求、响应时间、错误率
- **AI分析**: 异常检测结果、趋势分析

## 🔧 配置文件

主要配置文件位置：
- `docker-compose.yml`: 服务编排配置
- `prometheus/prometheus.yml`: Prometheus配置
- `grafana/provisioning/`: Grafana预配置
- `ai-analyzer/`: AI分析器源码
- `n8n-workflow-real-data.json`: n8n工作流配置

## 📝 API文档

### AI分析器API端点

- `GET /health`: 健康检查
- `POST /analyze`: 执行系统分析
- `POST /chat`: 对话式查询
- `GET /metrics`: Prometheus指标

## 🎯 下一步

系统已完全部署并测试通过。您可以：

1. **访问Grafana**: http://localhost:3000 查看监控仪表板
2. **使用AI分析**: 通过API或聊天界面查询系统状态
3. **配置n8n**: http://localhost:5678 设置自动化工作流
4. **自定义监控**: 添加新的指标和告警规则

---

**版本**: 1.0.0  
**状态**: ✅ 部署完成并测试通过  
**更新时间**: 2024-12-19
