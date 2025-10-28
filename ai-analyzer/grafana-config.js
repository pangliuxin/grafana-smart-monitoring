// Grafana MCP Analyzer Configuration
module.exports = {
  // Grafana连接配置
  grafana: {
    url: process.env.GRAFANA_URL || 'http://grafana:3000',
    username: process.env.GRAFANA_USER || 'admin',
    password: process.env.GRAFANA_PASSWORD || 'admin',
    apiKey: process.env.GRAFANA_API_KEY || null,
    timeout: 30000
  },

  // Prometheus连接配置
  prometheus: {
    url: process.env.PROMETHEUS_URL || 'http://prometheus:9090',
    timeout: 30000
  },

  // MCP Client配置
  mcp: {
    account: 'STDIO',
    command: 'grafana-mcp-analyzer',
    environment: {
      CONFIG_PATH: '/home/node/grafana-config.js'
    }
  },

  // 数据采集配置
  dataCollection: {
    // 监控指标查询配置
    metrics: {
      // 系统指标
      system: [
        'node_cpu_seconds_total',
        'node_memory_MemAvailable_bytes',
        'node_memory_MemTotal_bytes',
        'node_filesystem_avail_bytes',
        'node_load1',
        'node_load5',
        'node_load15'
      ],
      // 应用指标
      application: [
        'demo_app_error_rate',
        'demo_app_request_total',
        'demo_app_response_time_seconds'
      ],
      // 查询时间范围
      timeRange: {
        default: '1h',
        options: ['5m', '15m', '30m', '1h', '3h', '6h', '12h', '24h']
      }
    },

    // 仪表板配置
    dashboards: {
      // 需要分析的仪表板
      targets: [
        {
          uid: 'base_system',
          name: '基础系统监控与日志演示',
          panels: ['cpu', 'memory', 'disk', 'network', 'alerts', 'logs']
        }
      ]
    }
  },

  // AI分析配置
  aiAnalysis: {
    // 分析模式
    modes: {
      realtime: {
        enabled: true,
        interval: 300, // 5分钟
        thresholds: {
          cpu: 80,
          memory: 85,
          disk: 90,
          errorRate: 0.1
        }
      },
      scheduled: {
        enabled: true,
        cron: '0 */6 * * *', // 每6小时
        deepAnalysis: true
      },
      onDemand: {
        enabled: true,
        maxConcurrent: 3
      }
    },

    // 异常检测配置
    anomalyDetection: {
      algorithms: ['statistical', 'ml_based', 'threshold'],
      sensitivity: 'medium', // low, medium, high
      historicalWindow: '7d'
    },

    // 报告生成配置
    reporting: {
      formats: ['json', 'html', 'pdf'],
      templates: {
        summary: 'summary_template.html',
        detailed: 'detailed_template.html',
        executive: 'executive_template.html'
      },
      storage: {
        path: '/app/data/reports',
        retention: '30d'
      }
    }
  },

  // 缓存配置
  cache: {
    // 会话缓存
    session: {
      enabled: true,
      ttl: 3600, // 1小时
      maxSize: 100
    },
    // 数据缓存
    data: {
      enabled: true,
      ttl: 300, // 5分钟
      maxSize: 1000
    },
    // 分析结果缓存
    analysis: {
      enabled: true,
      ttl: 1800, // 30分钟
      maxSize: 50
    }
  },

  // 工作流配置
  workflow: {
    // n8n集成
    n8n: {
      url: process.env.N8N_URL || 'http://n8n:5678',
      webhookUrl: process.env.N8N_WEBHOOK_URL || 'http://localhost:5678/webhook',
      auth: {
        user: process.env.N8N_USER || 'admin',
        password: process.env.N8N_PASSWORD || 'admin'
      }
    },

    // 自动化触发器
    triggers: {
      // 异常检测触发
      anomaly: {
        enabled: true,
        severity: ['critical', 'warning'],
        actions: ['notify', 'analyze', 'report']
      },
      // 定时触发
      scheduled: {
        enabled: true,
        schedule: '0 8,20 * * *', // 每天8点和20点
        actions: ['collect', 'analyze', 'report']
      },
      // 手动触发
      manual: {
        enabled: true,
        actions: ['collect', 'analyze', 'report', 'chat']
      }
    }
  },

  // 对话式查询配置
  chatInterface: {
    enabled: true,
    maxHistory: 20,
    contextWindow: 10,
    supportedQueries: [
      'system_status',
      'performance_analysis',
      'anomaly_detection',
      'trend_analysis',
      'capacity_planning',
      'troubleshooting'
    ]
  },

  // 日志配置
  logging: {
    level: process.env.LOG_LEVEL || 'info',
    format: 'json',
    outputs: ['console', 'file'],
    file: {
      path: '/app/data/logs/ai-analyzer.log',
      maxSize: '100MB',
      maxFiles: 5
    }
  }
};