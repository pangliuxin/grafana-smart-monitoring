# Grafana配置指南

本指南将帮助您配置Grafana以与智能监控系统集成。

## 📋 目录

1. [基础访问配置](#基础访问配置)
2. [数据源配置](#数据源配置)
3. [API密钥生成](#api密钥生成)
4. [仪表板配置](#仪表板配置)
5. [告警规则配置](#告警规则配置)
6. [与n8n集成](#与n8n集成)

## 🚀 基础访问配置

### 1. 启动Grafana服务

```bash
# 确保Docker服务正在运行
docker-compose up -d grafana

# 检查服务状态
docker ps | grep grafana
```

### 2. 访问Grafana界面

- **URL**: http://localhost:3000
- **默认用户名**: admin
- **默认密码**: admin

首次登录时，系统会要求您更改密码。建议设置一个强密码。

## 🔌 数据源配置

### 已预配置的数据源

系统已自动配置以下数据源：

#### Prometheus数据源
- **名称**: Prometheus
- **类型**: prometheus
- **URL**: http://prometheus:9090
- **状态**: 默认数据源

#### Loki数据源
- **名称**: Loki
- **类型**: loki
- **URL**: http://loki:3100
- **用途**: 日志聚合

### 验证数据源连接

1. 登录Grafana后，点击左侧菜单 **Configuration** → **Data sources**
2. 点击 **Prometheus** 数据源
3. 滚动到底部，点击 **Save & test** 按钮
4. 如果显示绿色的 "Data source is working"，说明连接成功

### 手动添加数据源（如需要）

如果需要添加其他数据源：

1. 点击 **Configuration** → **Data sources** → **Add data source**
2. 选择数据源类型（如MySQL、InfluxDB等）
3. 填写连接信息：
   ```
   Name: 自定义名称
   URL: 数据源地址
   Access: Server (default)
   ```
4. 配置认证信息（如需要）
5. 点击 **Save & test**

## 🔑 API密钥生成

为了让n8n能够访问Grafana API，需要生成API密钥：

### 1. 创建API密钥

1. 登录Grafana
2. 点击左侧菜单 **Configuration** → **API Keys**
3. 点击 **New API Key** 按钮
4. 填写密钥信息：
   ```
   Key name: n8n-integration
   Role: Admin (或Editor)
   Time to live: 不设置过期时间（留空）
   ```
5. 点击 **Add** 按钮
6. **重要**: 复制生成的API密钥，这个密钥只会显示一次

### 2. 测试API密钥

```bash
# 使用curl测试API密钥
curl -H "Authorization: Bearer YOUR_API_KEY" \
     http://localhost:3000/api/datasources

# 应该返回数据源列表的JSON响应
```

## 📊 仪表板配置

### 1. 导入预配置仪表板

系统已包含一个基础监控仪表板：

1. 访问 **Dashboards** → **Browse**
2. 查看 **演示监控** 文件夹中的仪表板

### 2. 创建自定义仪表板

#### CPU使用率监控面板

1. 点击 **+** → **Dashboard** → **Add new panel**
2. 在查询编辑器中输入：
   ```promql
   100 - (avg(irate(node_cpu_seconds_total{mode="idle"}[5m])) * 100)
   ```
3. 设置面板标题：`CPU使用率`
4. 配置阈值：
   - 警告: 70%
   - 临界: 85%

#### 内存使用率监控面板

1. 添加新面板
2. 查询语句：
   ```promql
   (1 - (node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes)) * 100
   ```
3. 设置面板标题：`内存使用率`
4. 配置阈值：
   - 警告: 80%
   - 临界: 90%

#### 磁盘使用率监控面板

1. 添加新面板
2. 查询语句：
   ```promql
   100 - ((node_filesystem_avail_bytes{mountpoint="/",fstype!="rootfs"} / node_filesystem_size_bytes{mountpoint="/",fstype!="rootfs"}) * 100)
   ```
3. 设置面板标题：`磁盘使用率`

#### 服务响应时间监控面板

1. 添加新面板
2. 查询语句：
   ```promql
   histogram_quantile(0.95, rate(http_request_duration_seconds_bucket[5m]))
   ```
3. 设置面板标题：`95%响应时间`

### 3. 保存仪表板

1. 点击右上角的 **Save dashboard** 按钮
2. 输入仪表板名称：`智能监控仪表板`
3. 选择文件夹：`演示监控`
4. 点击 **Save**

## 🚨 告警规则配置

### 1. 创建告警规则

1. 在仪表板中选择一个面板
2. 点击面板标题 → **Edit**
3. 切换到 **Alert** 标签页
4. 点击 **Create Alert**

### 2. 配置CPU告警规则

```yaml
# 告警条件
Query: A
Condition: IS ABOVE
Threshold: 85

# 评估频率
Evaluate every: 1m
For: 5m

# 告警标签
severity: critical
service: system
metric: cpu_usage
```

### 3. 配置通知渠道

1. 访问 **Alerting** → **Notification channels**
2. 点击 **New channel**
3. 配置Webhook通知：
   ```
   Name: n8n-webhook
   Type: Webhook
   URL: http://host.docker.internal:8002/webhook/alert
   HTTP Method: POST
   ```

## 🔗 与n8n集成

### 1. 在n8n中配置Grafana连接

在n8n工作流中使用以下配置：

#### HTTP Request节点配置

```json
{
  "method": "GET",
  "url": "http://host.docker.internal:3000/api/datasources/proxy/1/api/v1/query",
  "authentication": "genericCredentialType",
  "genericAuthType": "httpHeaderAuth",
  "httpHeaderAuth": {
    "name": "Authorization",
    "value": "Bearer YOUR_API_KEY"
  },
  "qs": {
    "query": "up{job=\"node-exporter\"}"
  }
}
```

### 2. 常用API端点

#### 查询数据源
```
GET /api/datasources
```

#### 执行Prometheus查询
```
GET /api/datasources/proxy/{datasource_id}/api/v1/query?query={promql}
```

#### 查询范围数据
```
GET /api/datasources/proxy/{datasource_id}/api/v1/query_range?query={promql}&start={start}&end={end}&step={step}
```

### 3. 示例查询

#### 获取CPU使用率
```bash
curl -H "Authorization: Bearer YOUR_API_KEY" \
  "http://localhost:3000/api/datasources/proxy/1/api/v1/query?query=100%20-%20(avg(irate(node_cpu_seconds_total{mode=\"idle\"}[5m]))%20*%20100)"
```

#### 获取内存使用率
```bash
curl -H "Authorization: Bearer YOUR_API_KEY" \
  "http://localhost:3000/api/datasources/proxy/1/api/v1/query?query=(1%20-%20(node_memory_MemAvailable_bytes%20/%20node_memory_MemTotal_bytes))%20*%20100"
```

## 🔧 故障排除

### 常见问题

1. **无法连接到数据源**
   ```bash
   # 检查Prometheus服务状态
   docker logs prometheus
   
   # 检查网络连接
   docker exec grafana ping prometheus
   ```

2. **API密钥无效**
   - 确保API密钥正确复制
   - 检查密钥权限（需要Admin或Editor权限）
   - 重新生成API密钥

3. **查询返回空数据**
   - 检查Prometheus是否有数据
   - 验证PromQL查询语法
   - 确认时间范围设置

### 日志查看

```bash
# 查看Grafana日志
docker logs grafana

# 查看Prometheus日志
docker logs prometheus

# 实时监控日志
docker logs -f grafana
```

## 📈 性能优化

### 1. 查询优化

- 使用适当的时间范围
- 避免过于复杂的PromQL查询
- 合理设置刷新间隔

### 2. 仪表板优化

- 限制面板数量（建议不超过20个）
- 使用变量减少重复查询
- 设置合理的数据保留期

## 🔐 安全配置

### 1. 更改默认密码

```bash
# 通过环境变量设置
GF_SECURITY_ADMIN_PASSWORD=your_secure_password
```

### 2. 启用HTTPS（生产环境）

```yaml
# docker-compose.yml
environment:
  - GF_SERVER_PROTOCOL=https
  - GF_SERVER_CERT_FILE=/etc/ssl/certs/grafana.crt
  - GF_SERVER_CERT_KEY=/etc/ssl/private/grafana.key
```

### 3. 配置用户权限

1. 访问 **Configuration** → **Users**
2. 创建不同角色的用户
3. 分配适当的权限

## 📚 扩展配置

### 1. 插件安装

```bash
# 安装插件
docker exec grafana grafana-cli plugins install grafana-piechart-panel

# 重启Grafana
docker restart grafana
```

### 2. 自定义主题

在 **Configuration** → **Preferences** 中可以设置：
- 主题（Light/Dark）
- 时区设置
- 语言设置

现在您的Grafana已经完全配置好，可以与n8n智能监控系统完美集成！