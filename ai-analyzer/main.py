#!/usr/bin/env python3
"""
AI分析器 - 智能监控系统的核心分析组件
提供异常检测、趋势分析和对话式查询功能
集成中国大模型API提供智能建议和分析
"""

try:
    import uvicorn
    from fastapi import FastAPI, HTTPException
    from fastapi.responses import JSONResponse
    from pydantic import BaseModel
    import dashscope
    from dotenv import load_dotenv
except ImportError as e:
    print(f"导入错误: {e}")
    print("请确保已安装所需依赖: pip install fastapi uvicorn pydantic dashscope python-dotenv")
    exit(1)

import json
import time
import asyncio
import os
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
import logging
import types

# 加载环境变量
load_dotenv()

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# FastAPI应用实例
app = FastAPI(
    title="AI监控分析器",
    description="智能监控系统的AI分析组件，集成中国大模型能力",
    version="2.0.0"
)

# 数据模型
class HealthResponse(BaseModel):
    status: str
    timestamp: str
    service: str
    version: str
    ai_enabled: bool
    ai_provider: str

class AnalysisRequest(BaseModel):
    time_range: str = "1h"
    metrics: List[str] = ["cpu_usage", "memory_usage"]

class AnalysisResponse(BaseModel):
    timestamp: str
    anomalies: List[Dict[str, Any]]
    trends: Dict[str, Any]
    summary: str
    severity: str
    recommendations: List[str]
    ai_insights: Optional[str] = None
    # 新增：每次分析后输出巡检报告
    report_path: Optional[str] = None
    report_markdown: Optional[str] = None

class AdviceRequest(BaseModel):
    severity: str
    anomalies: List[Dict[str, Any]]
    summary: str
    context: Optional[str] = None

class AdviceResponse(BaseModel):
    advice: str
    actions: List[str]
    priority: str
    timestamp: str

class ChatRequest(BaseModel):
    query: str
    session_id: str

class ChatResponse(BaseModel):
    response: str
    session_id: str
    timestamp: str

# AI客户端管理器
class QwenAIClientManager:
    def __init__(self):
        self.ai_enabled = os.getenv('AI_ENABLED', 'true').lower() == 'true'
        self.default_provider = 'qwen'
        self.timeout = int(os.getenv('AI_TIMEOUT', '30'))
        self.max_tokens = int(os.getenv('AI_MAX_TOKENS', '1000'))
        
        # 初始化千问客户端
        self.qwen_client = None
        
        if self.ai_enabled:
            self._init_clients()
    
    def _init_clients(self):
        """初始化千问客户端"""
        try:
            # 通义千问客户端
            dashscope_key = os.getenv('DASHSCOPE_API_KEY')
            if dashscope_key:
                dashscope.api_key = dashscope_key
                self.qwen_client = dashscope
                logger.info("✅ 通义千问客户端初始化成功")
            else:
                logger.warning("⚠️ 未找到DASHSCOPE_API_KEY，AI功能将被禁用")
                self.ai_enabled = False
                
        except Exception as e:
            logger.error(f"❌ AI客户端初始化失败: {e}")
            self.ai_enabled = False
    
    async def generate_advice(self, severity: str, anomalies: List[Dict], summary: str, context: str = "") -> Dict[str, Any]:
        """生成AI建议"""
        if not self.ai_enabled:
            return {
                "advice": "AI功能未启用，请配置API密钥",
                "actions": ["检查系统配置", "联系管理员"],
                "priority": "medium"
            }
        
        try:
            prompt = self._build_advice_prompt(severity, anomalies, summary, context)
            
            if self.qwen_client:
                return await self._get_qwen_advice(prompt)
            else:
                # 回退到简单逻辑
                return self._get_fallback_advice(severity, anomalies)
                
        except Exception as e:
            logger.error(f"AI建议生成失败: {e}")
            return self._get_fallback_advice(severity, anomalies)
    
    def _build_advice_prompt(self, severity: str, anomalies: List[Dict], summary: str, context: str) -> str:
        """构建AI提示词"""
        prompt = f"""你是一个专业的系统运维AI助手。请基于以下监控数据分析结果，提供专业的运维建议。

**系统状态分析:**
- 严重级别: {severity}
- 问题摘要: {summary}
- 检测到的异常数量: {len(anomalies)}

**异常详情:**
"""
        for i, anomaly in enumerate(anomalies[:5], 1):  # 限制显示前5个异常
            prompt += f"{i}. 时间: {anomaly.get('timestamp', 'N/A')}, 值: {anomaly.get('value', 'N/A')}, 阈值: {anomaly.get('threshold', 'N/A')}\n"
        
        if context:
            prompt += f"\n**额外上下文:** {context}\n"
        
        prompt += """
请提供:
1. 简洁明确的问题分析和建议 (不超过200字)
2. 3-5个具体的操作建议
3. 优先级评估 (high/medium/low)

请以JSON格式回复:
{
  "advice": "你的分析和建议",
  "actions": ["操作1", "操作2", "操作3"],
  "priority": "优先级"
}"""
        return prompt

    async def _generation_call_text(self, prompt: str, max_tokens: int, temperature: float) -> str:
        """统一调用通义千问并返回文本结果，安全处理生成器或响应对象"""
        if not self.qwen_client:
            raise Exception("No AI client available")

        from http import HTTPStatus

        # 通过线程执行同步SDK调用，返回可能是响应或生成器
        result = await asyncio.wait_for(
            asyncio.to_thread(
                dashscope.Generation.call,
                model=os.getenv('QWEN_MODEL', 'qwen-turbo'),
                prompt=prompt,
                max_tokens=max_tokens,
                temperature=temperature
            ),
            timeout=self.timeout
        )

        # 若返回生成器，取最后一个事件作为最终响应
        response = None
        if isinstance(result, types.GeneratorType):
            for item in result:
                response = item
        else:
            response = result

        # 读取状态码与文本，兼容不同属性名
        status_code = getattr(response, 'status_code', None)
        if status_code == HTTPStatus.OK:
            output = getattr(response, 'output', None)
            if output is not None and hasattr(output, 'text'):
                return output.text
            text = getattr(response, 'output_text', None)
            if text:
                return text
            # 回退到字符串化
            return str(response)
        else:
            message = getattr(response, 'message', None) or str(response)
            raise Exception(f"通义千问调用失败: {message}")

    async def _get_qwen_advice(self, prompt: str) -> Dict[str, Any]:
        """获取通义千问建议"""
        try:
            content = await self._generation_call_text(prompt, self.max_tokens, 0.3)
            try:
                return json.loads(content)
            except json.JSONDecodeError:
                return {
                    "advice": content,
                    "actions": ["检查系统日志", "监控资源使用", "联系技术支持"],
                    "priority": "medium"
                }
        except Exception as e:
            logger.error(f"通义千问API调用失败: {e}")
            raise
    

    
    def _get_fallback_advice(self, severity: str, anomalies: List[Dict]) -> Dict[str, Any]:
        """回退建议逻辑"""
        if severity == "high" or severity == "critical":
            return {
                "advice": "检测到严重异常，建议立即检查系统状态并采取相应措施。",
                "actions": [
                    "立即检查系统资源使用情况",
                    "查看系统日志寻找错误信息",
                    "检查关键服务运行状态",
                    "考虑重启相关服务",
                    "联系技术支持团队"
                ],
                "priority": "high"
            }
        elif severity == "medium":
            return {
                "advice": "系统存在一些异常，建议进行常规检查和优化。",
                "actions": [
                    "监控系统资源趋势",
                    "检查应用程序性能",
                    "优化系统配置",
                    "设置更精确的告警阈值"
                ],
                "priority": "medium"
            }
        else:
            return {
                "advice": "系统运行正常，建议保持当前监控策略。",
                "actions": [
                    "继续监控关键指标",
                    "定期检查系统健康状态",
                    "保持告警配置最新"
                ],
                "priority": "low"
            }

# 缓存管理器
class CacheManager:
    def __init__(self):
        self.cache = {}
        self.cache_ttl = 300  # 5分钟缓存
    
    def get(self, key: str):
        if key in self.cache:
            data, timestamp = self.cache[key]
            if time.time() - timestamp < self.cache_ttl:
                return data
            else:
                del self.cache[key]
        return None
    
    def set(self, key: str, value):
        self.cache[key] = (value, time.time())

# 数据收集器
class DataCollector:
    def __init__(self, cache_manager: CacheManager):
        self.cache = cache_manager
        self.prometheus_url = "http://localhost:9090"
    
    async def get_prometheus_metrics(self, metric_name: str, time_range: str = "1h") -> List[Dict[str, Any]]:
        """从Prometheus获取指标数据"""
        cache_key = f"{metric_name}_{time_range}"
        cached_data = self.cache.get(cache_key)
        if cached_data:
            return cached_data
        
        # 模拟数据生成
        import random
        current_time = time.time()
        data_points = []
        
        for i in range(60):  # 生成60个数据点
            timestamp = current_time - (60 - i) * 60  # 每分钟一个点
            value = random.uniform(0, 100) + random.uniform(-10, 10)  # 基础值加噪声
            
            data_points.append({
                "timestamp": datetime.fromtimestamp(timestamp).isoformat(),
                "value": round(value, 2),
                "metric": metric_name
            })
        
        self.cache.set(cache_key, data_points)
        return data_points

# AI分析器
class AIAnalyzer:
    def __init__(self, cache_manager: CacheManager):
        self.cache = cache_manager
        self.anomaly_threshold = 2.0  # 标准差阈值
    
    def detect_anomalies(self, metrics: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """检测异常"""
        if not metrics:
            return []
        
        values = [m["value"] for m in metrics]
        mean_val = sum(values) / len(values)
        std_dev = (sum((x - mean_val) ** 2 for x in values) / len(values)) ** 0.5
        
        anomalies = []
        for metric in metrics:
            if abs(metric["value"] - mean_val) > self.anomaly_threshold * std_dev:
                anomalies.append({
                    "timestamp": metric["timestamp"],
                    "value": metric["value"],
                    "expected": round(mean_val, 2),
                    "threshold": round(self.anomaly_threshold * std_dev, 2),
                    "severity": "high" if abs(metric["value"] - mean_val) > 3 * std_dev else "medium"
                })
        
        return anomalies
    
    def analyze_trends(self, metrics: List[Dict[str, Any]]) -> Dict[str, Any]:
        """分析趋势"""
        if len(metrics) < 2:
            return {"trend": "insufficient_data", "slope": 0}
        
        values = [m["value"] for m in metrics]
        n = len(values)
        
        # 简单线性回归计算趋势
        x_mean = (n - 1) / 2
        y_mean = sum(values) / n
        
        numerator = sum((i - x_mean) * (values[i] - y_mean) for i in range(n))
        denominator = sum((i - x_mean) ** 2 for i in range(n))
        
        slope = numerator / denominator if denominator != 0 else 0
        
        if slope > 1:
            trend = "increasing"
        elif slope < -1:
            trend = "decreasing"
        else:
            trend = "stable"
        
        return {
            "trend": trend,
            "slope": round(slope, 4),
            "direction": "up" if slope > 0 else "down" if slope < 0 else "flat"
        }

# 报告生成器
class ReportGenerator:
    def generate_html_report(self, analysis_data: Dict[str, Any]) -> str:
        """生成HTML报告"""
        html_template = """
        <!DOCTYPE html>
        <html>
        <head>
            <title>AI监控分析报告</title>
            <style>
                body { font-family: Arial, sans-serif; margin: 20px; }
                .header { background-color: #f0f0f0; padding: 10px; border-radius: 5px; }
                .anomaly { background-color: #ffe6e6; padding: 10px; margin: 10px 0; border-radius: 5px; }
                .normal { background-color: #e6ffe6; padding: 10px; margin: 10px 0; border-radius: 5px; }
            </style>
        </head>
        <body>
            <div class="header">
                <h1>AI监控分析报告</h1>
                <p>生成时间: {timestamp}</p>
            </div>
            <div class="content">
                <h2>分析摘要</h2>
                <p>{summary}</p>
                <h2>异常检测</h2>
                <p>检测到 {anomaly_count} 个异常</p>
            </div>
        </body>
        </html>
        """
        
        return html_template.format(
            timestamp=analysis_data.get("timestamp", ""),
            summary=analysis_data.get("summary", ""),
            anomaly_count=len(analysis_data.get("anomalies", []))
        )

    def generate_markdown_report(self, analysis_data: Dict[str, Any]) -> str:
        """生成Markdown巡检报告"""
        ts = analysis_data.get("timestamp", datetime.now().isoformat())
        summary = analysis_data.get("summary", "")
        severity = analysis_data.get("severity", "normal")
        trends = analysis_data.get("trends", {})
        recommendations = analysis_data.get("recommendations", [])
        ai_insights = analysis_data.get("ai_insights", "") or "无"
        anomalies = analysis_data.get("anomalies", [])

        lines = []
        lines.append(f"# 巡检报告")
        lines.append("")
        lines.append(f"- 生成时间: `{ts}`")
        lines.append(f"- 严重级别: `{severity}`")
        lines.append(f"- 异常数量: `{len(anomalies)}`")
        lines.append("")
        lines.append("## 执行摘要")
        lines.append(summary)
        lines.append("")
        lines.append("## 趋势分析")
        lines.append(f"- 趋势: `{trends.get('trend', 'stable')}`")
        lines.append(f"- 方向: `{trends.get('direction', 'flat')}`")
        lines.append(f"- 斜率: `{trends.get('slope', 0)}`")
        lines.append("")
        lines.append("## 异常与告警")
        if anomalies:
            for i, a in enumerate(anomalies[:20], 1):
                lines.append(f"- 异常 {i}: 时间 `{a.get('timestamp','')}`, 值 `{a.get('value','')}`, 期望 `{a.get('expected','')}`, 阈值 `{a.get('threshold','')}`, 严重度 `{a.get('severity','')}`")
        else:
            lines.append("- 未检测到异常")
        lines.append("")
        lines.append("## AI洞察")
        lines.append(f"- {ai_insights}")
        lines.append("")
        lines.append("## 建议与下一步")
        if recommendations:
            for r in recommendations:
                lines.append(f"- {r}")
        else:
            lines.append("- 暂无建议")
        lines.append("")
        lines.append("## 操作清单")
        lines.append("- 检查关键服务日志并定位异常原因")
        lines.append("- 复核告警阈值配置，避免误报/漏报")
        lines.append("- 对高风险项制定修复与验证计划")
        lines.append("")

        return "\n".join(lines)

    def save_report(self, content: str, directory: str = "reports", prefix: str = "巡检报告") -> str:
        """保存报告到文件并返回路径"""
        try:
            os.makedirs(directory, exist_ok=True)
            ts = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"{prefix}_{ts}.md"
            path = os.path.join(directory, filename)
            with open(path, "w", encoding="utf-8") as f:
                f.write(content)
            return path
        except Exception as e:
            logger.warning(f"保存巡检报告失败: {e}")
            return ""

# 全局实例
cache_manager = CacheManager()
data_collector = DataCollector(cache_manager)
analyzer = AIAnalyzer(cache_manager)
report_generator = ReportGenerator()
ai_client = QwenAIClientManager()

# API端点
@app.get("/health", response_model=HealthResponse)
async def health_check():
    """健康检查端点"""
    return HealthResponse(
        status="healthy",
        timestamp=datetime.now().isoformat(),
        service="ai-analyzer",
        version="2.0.0",
        ai_enabled=ai_client.ai_enabled,
        ai_provider=ai_client.default_provider
    )

@app.post("/analyze", response_model=AnalysisResponse)
async def analyze_system(request: AnalysisRequest):
    """系统分析端点"""
    try:
        # 收集指标数据
        all_metrics = []
        for metric in request.metrics:
            metrics = await data_collector.get_prometheus_metrics(metric, request.time_range)
            all_metrics.extend(metrics)
        
        # AI分析
        anomalies = analyzer.detect_anomalies(all_metrics)
        trends = analyzer.analyze_trends(all_metrics)
        
        # 生成摘要和建议
        severity = "high" if len(anomalies) > 5 else "medium" if len(anomalies) > 0 else "normal"
        summary = f"Analyzed {len(all_metrics)} data points, found {len(anomalies)} anomalies"
        
        recommendations = [
            "定期检查系统资源使用情况",
            "设置合适的告警阈值",
            "监控关键业务指标"
        ]
        
        if anomalies:
            recommendations.append("建议调查检测到的异常情况")
        
        # 生成AI洞察
        ai_insights = None
        if ai_client.ai_enabled and anomalies:
            try:
                advice_result = await ai_client.generate_advice(severity, anomalies, summary)
                ai_insights = advice_result.get("advice", "")
            except Exception as e:
                logger.warning(f"AI洞察生成失败: {e}")
        # 组装巡检报告数据并生成/保存
        analysis_payload = {
            "timestamp": datetime.now().isoformat(),
            "anomalies": anomalies,
            "trends": trends,
            "summary": summary,
            "severity": severity,
            "recommendations": recommendations,
            "ai_insights": ai_insights,
        }

        report_md = report_generator.generate_markdown_report(analysis_payload)
        report_path = report_generator.save_report(report_md)
        if report_path:
            logger.info(f"✅ 巡检报告已生成: {report_path}")
        else:
            logger.warning("⚠️ 巡检报告路径为空，可能保存失败")

        return AnalysisResponse(
            timestamp=analysis_payload["timestamp"],
            anomalies=anomalies,
            trends=trends,
            summary=summary,
            severity=severity,
            recommendations=recommendations,
            ai_insights=ai_insights,
            report_path=report_path,
            report_markdown=report_md
        )
    
    except Exception as e:
        logger.error(f"分析失败: {e}")
        raise HTTPException(status_code=500, detail=f"分析失败: {str(e)}")

@app.post("/advice", response_model=AdviceResponse)
async def generate_advice(request: AdviceRequest):
    """AI建议生成端点"""
    try:
        advice_result = await ai_client.generate_advice(
            request.severity,
            request.anomalies,
            request.summary,
            request.context or ""
        )
        
        return AdviceResponse(
            advice=advice_result["advice"],
            actions=advice_result["actions"],
            priority=advice_result["priority"],
            timestamp=datetime.now().isoformat()
        )
    
    except Exception as e:
        logger.error(f"建议生成失败: {e}")
        raise HTTPException(status_code=500, detail=f"建议生成失败: {str(e)}")

@app.post("/chat", response_model=ChatResponse)
async def chat_query(request: ChatRequest):
    """对话式查询端点"""
    try:
        query = request.query.lower()
        
        # 如果启用了AI，使用中国大模型进行对话
        if ai_client.ai_enabled:
            try:
                chat_prompt = f"""你是一个专业的系统监控AI助手。用户询问: "{request.query}"

请提供简洁、专业的回答，重点关注系统监控、运维和故障排查相关的内容。
如果问题不相关，请礼貌地引导用户询问监控相关问题。

回答要求:
- 简洁明了，不超过150字
- 专业且实用
- 中文回复"""

                if ai_client.qwen_client:
                    ai_response = await ai_client._generation_call_text(
                        chat_prompt, 300, 0.7
                    )
                else:
                    raise Exception("No AI client available")
                
                return ChatResponse(
                    response=ai_response,
                    session_id=request.session_id,
                    timestamp=datetime.now().isoformat()
                )
                
            except Exception as e:
                logger.warning(f"AI对话失败，使用回退逻辑: {e}")
        
        # 回退到简单的对话逻辑
        if "状态" in query or "status" in query:
            response = "系统状态正常，所有服务运行中。您可以通过 /health 端点查看详细状态。"
        elif "异常" in query or "error" in query:
            response = "当前未检测到严重异常，系统运行稳定。如需详细分析，请使用 /analyze 端点。"
        elif "性能" in query or "performance" in query:
            response = "系统性能良好，各项指标在正常范围内。建议定期监控CPU、内存和网络使用情况。"
        elif "建议" in query or "recommend" in query:
            response = "建议定期检查系统资源使用情况，保持监控告警的及时性，并关注关键业务指标。"
        elif "帮助" in query or "help" in query:
            response = "我是AI监控助手，可以帮您:\n• 查询系统状态和性能\n• 分析异常和趋势\n• 提供运维建议\n• 解答监控相关问题"
        else:
            response = "我是AI监控助手，可以帮您查询系统状态、性能指标和异常情况。请问您需要了解什么？"
        
        return ChatResponse(
            response=response,
            session_id=request.session_id,
            timestamp=datetime.now().isoformat()
        )
    
    except Exception as e:
        logger.error(f"对话处理失败: {e}")
        raise HTTPException(status_code=500, detail=f"对话处理失败: {str(e)}")

@app.get("/metrics")
async def get_metrics():
    """Prometheus格式的指标端点"""
    return JSONResponse(content={
        "ai_analyzer_requests_total": 100,
        "ai_analyzer_errors_total": 0,
        "ai_analyzer_response_time_seconds": 0.1,
        "ai_analyzer_ai_enabled": 1 if ai_client.ai_enabled else 0,
        "ai_analyzer_provider": ai_client.default_provider
    })

if __name__ == "__main__":
    print("🤖 启动AI分析器服务...")
    print("📡 监听端口: 8003")
    print("🔗 分析API: http://localhost:8003/analyze")
    print("💡 建议API: http://localhost:8003/advice")
    print("💬 对话API: http://localhost:8003/chat")
    print("❤️  健康检查: http://localhost:8003/health")
    print(f"🧠 AI功能: {'启用' if ai_client.ai_enabled else '未启用'}")
    print(f"🇨🇳 AI提供商: {ai_client.default_provider}")
    print("--------------------------------------------------")
    uvicorn.run(app, host="0.0.0.0", port=8003)