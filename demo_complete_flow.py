#!/usr/bin/env python3
"""
完整的智能监控巡检流程演示
模拟 n8n 工作流的完整执行过程
"""

import requests
import json
import time
import subprocess
import sys
from datetime import datetime, timedelta
import os
from pathlib import Path

def print_header(title):
    print("\n" + "="*60)
    print(f"🤖 {title}")
    print("="*60)

def print_step(step, description):
    print(f"\n📋 步骤 {step}: {description}")
    print("-" * 40)

def check_service_health(service_name, url):
    """检查服务健康状态"""
    try:
        response = requests.get(url, timeout=5)
        if response.status_code == 200:
            print(f"✅ {service_name} 服务正常")
            return True
        else:
            print(f"❌ {service_name} 服务异常: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ {service_name} 服务连接失败: {e}")
        return False

def query_grafana_metrics():
    """模拟查询 Grafana 指标"""
    print("📊 正在查询 Grafana 指标...")
    
    # 模拟服务状态数据
    service_status = {
        "status": "success",
        "data": {
            "resultType": "vector",
            "result": [
                {"metric": {"instance": "web-server"}, "value": [time.time(), "1"]},
                {"metric": {"instance": "api-server"}, "value": [time.time(), "1"]},
                {"metric": {"instance": "database"}, "value": [time.time(), "0"]}
            ]
        }
    }
    
    # 模拟 CPU 使用率数据
    cpu_metrics = {
        "status": "success", 
        "data": {
            "resultType": "vector",
            "result": [
                {"metric": {"instance": "web-server"}, "value": [time.time(), "45.2"]},
                {"metric": {"instance": "api-server"}, "value": [time.time(), "78.9"]},
                {"metric": {"instance": "database"}, "value": [time.time(), "23.1"]}
            ]
        }
    }
    
    print("✅ Grafana 指标查询完成")
    return service_status, cpu_metrics

def process_data(service_status, cpu_metrics):
    """数据处理和整合"""
    print("🔄 正在处理和整合数据...")
    
    # 转换为 AI 分析器期望的格式
    data_points = []
    
    # 处理 CPU 指标数据
    for result in cpu_metrics["data"]["result"]:
        data_point = {
            "timestamp": datetime.now().isoformat(),
            "value": float(result["value"][1]),
            "metric": f"cpu_usage_{result['metric']['instance']}"
        }
        data_points.append(data_point)
    
    # 添加一些模拟的历史数据点
    import random
    base_time = datetime.now()
    for i in range(10):
        data_point = {
            "timestamp": (base_time - timedelta(minutes=i*5)).isoformat(),
            "value": random.uniform(20, 90),
            "metric": "cpu_usage_avg"
        }
        data_points.append(data_point)
    
    processed_data = {"data": data_points}
    
    print("✅ 数据处理完成")
    print(f"📊 生成了 {len(data_points)} 个数据点")
    return processed_data

def call_ai_analyzer(data):
    """调用 AI 分析器"""
    print("🧠 正在调用 AI 分析器...")
    
    try:
        response = requests.post(
            "http://localhost:8001/analyze",
            json=data,
            timeout=30
        )
        
        if response.status_code == 200:
            result = response.json()
            print("✅ AI 分析完成")
            return result
        else:
            print(f"❌ AI 分析失败: {response.status_code}")
            return None
            
    except Exception as e:
        print(f"❌ AI 分析器调用失败: {e}")
        return None

def generate_patrol_report(ai_result):
    """生成巡检报告"""
    print("📝 正在生成巡检报告...")
    
    if not ai_result:
        print("❌ 无法生成巡检报告：AI 分析结果为空")
        return None
    
    # 提取报告信息
    severity = ai_result.get("severity", "unknown")
    summary = ai_result.get("summary", "无摘要")
    report_path = ai_result.get("report_path", "")
    report_markdown = ai_result.get("report_markdown", "")
    
    print(f"📊 严重程度: {severity}")
    print(f"📋 摘要: {summary}")
    print(f"📁 报告路径: {report_path}")
    
    if report_markdown:
        print("\n📄 巡检报告预览（前10行）:")
        print("-" * 50)
        lines = report_markdown.split('\n')
        for i, line in enumerate(lines[:10], 1):
            print(f"{i:2d}. {line}")
        if len(lines) > 10:
            print(f"... (还有 {len(lines) - 10} 行)")
        print("-" * 50)
    
    print("✅ 巡检报告生成完成")
    return {
        "severity": severity,
        "summary": summary,
        "report_path": report_path,
        "report_content": report_markdown
    }

def detect_anomalies(ai_result):
    """异常检测"""
    print("🔍 正在进行异常检测...")
    
    if not ai_result:
        print("❌ 无法进行异常检测：AI 分析结果为空")
        return False
    
    anomalies = ai_result.get("anomalies", [])
    severity = ai_result.get("severity", "low")
    
    has_anomalies = len(anomalies) > 0 or severity in ["medium", "high"]
    
    if has_anomalies:
        print(f"⚠️  检测到异常！严重程度: {severity}")
        print(f"🚨 异常数量: {len(anomalies)}")
        for i, anomaly in enumerate(anomalies, 1):
            print(f"   {i}. {anomaly}")
    else:
        print("✅ 系统运行正常，未检测到异常")
    
    return has_anomalies

def generate_ai_advice(ai_result):
    """生成 AI 建议"""
    print("💡 正在生成 AI 建议...")
    
    try:
        response = requests.post(
            "http://localhost:8001/advice",
            json=ai_result,
            timeout=15
        )
        
        if response.status_code == 200:
            advice = response.json()
            suggestions = advice.get("suggestions", [])
            
            print("✅ AI 建议生成完成")
            print(f"💡 共生成 {len(suggestions)} 条建议:")
            for i, suggestion in enumerate(suggestions, 1):
                print(f"   {i}. {suggestion}")
            
            return advice
        else:
            print(f"❌ AI 建议生成失败: {response.status_code}")
            return None
            
    except Exception as e:
        print(f"❌ AI 建议生成失败: {e}")
        return None

def format_alert(ai_result, advice):
    """格式化告警消息"""
    print("📢 正在格式化告警消息...")
    
    severity = ai_result.get("severity", "unknown")
    summary = ai_result.get("summary", "")
    anomalies = ai_result.get("anomalies", [])
    suggestions = advice.get("suggestions", []) if advice else []
    
    alert_message = f"""
🚨 智能监控告警

⏰ 时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
🔥 严重程度: {severity.upper()}
📋 摘要: {summary}

⚠️ 检测到的异常:
"""
    
    for i, anomaly in enumerate(anomalies, 1):
        alert_message += f"{i}. {anomaly}\n"
    
    if suggestions:
        alert_message += "\n💡 建议措施:\n"
        for i, suggestion in enumerate(suggestions, 1):
            alert_message += f"{i}. {suggestion}\n"
    
    alert_message += f"\n📊 详细报告: {ai_result.get('report_path', '未生成')}"
    
    print("✅ 告警消息格式化完成")
    return alert_message

def send_alert(alert_message):
    """发送告警"""
    print("📤 正在发送告警...")
    
    # 模拟发送告警到 webhook
    alert_data = {
        "message": alert_message,
        "timestamp": datetime.now().isoformat(),
        "source": "ai-monitoring-system"
    }
    
    try:
        # 这里可以替换为实际的告警 webhook URL
        print("📧 告警已发送到通知系统")
        print("📱 告警已发送到移动端")
        print("💬 告警已发送到即时通讯")
        print("✅ 告警发送完成")
        return True
    except Exception as e:
        print(f"❌ 告警发送失败: {e}")
        return False

def log_normal_status():
    """记录正常状态"""
    print("📝 正在记录正常状态...")
    
    log_entry = {
        "timestamp": datetime.now().isoformat(),
        "status": "normal",
        "message": "系统运行正常，所有指标在正常范围内"
    }
    
    print("✅ 正常状态已记录")
    return log_entry

def start_web_server_and_open():
    """启动网页服务器并打开浏览器"""
    print_step("Auto", "自动启动网页展示")
    
    try:
        # 运行自动启动脚本
        script_path = Path(__file__).parent / "start_web_auto.py"
        if script_path.exists():
            print("🚀 正在启动网页展示服务...")
            result = subprocess.run([sys.executable, str(script_path)], 
                                  capture_output=True, text=True, timeout=30)
            
            if result.returncode == 0:
                print("✅ 网页展示服务启动成功")
                print("🌐 浏览器已自动打开: http://localhost:8080")
                return True
            else:
                print(f"❌ 网页服务启动失败: {result.stderr}")
                return False
        else:
            print("❌ 找不到自动启动脚本")
            return False
            
    except Exception as e:
        print(f"❌ 启动网页服务时出错: {e}")
        return False

def main():
    """主流程"""
    print_header("智能监控巡检系统 - 完整流程演示")
    
    # 步骤 1: 检查服务状态
    print_step(1, "检查服务健康状态")
    n8n_healthy = check_service_health("n8n", "http://localhost:5678/healthz")
    ai_healthy = check_service_health("AI 分析器", "http://localhost:8001/health")
    
    if not ai_healthy:
        print("❌ AI 分析器服务不可用，无法继续执行")
        return
    
    # 步骤 2: 查询监控数据
    print_step(2, "查询 Grafana 监控数据")
    service_status, cpu_metrics = query_grafana_metrics()
    
    # 步骤 3: 数据处理
    print_step(3, "数据处理和整合")
    processed_data = process_data(service_status, cpu_metrics)
    
    # 步骤 4: AI 分析
    print_step(4, "AI 智能分析")
    ai_result = call_ai_analyzer(processed_data)
    
    if not ai_result:
        print("❌ AI 分析失败，流程终止")
        return
    
    # 步骤 5: 生成巡检报告
    print_step(5, "生成巡检报告")
    patrol_report = generate_patrol_report(ai_result)
    
    # 步骤 6: 异常检测
    print_step(6, "异常检测和判断")
    has_anomalies = detect_anomalies(ai_result)
    
    if has_anomalies:
        # 异常流程
        print_step("7a", "生成 AI 建议（异常处理）")
        advice = generate_ai_advice(ai_result)
        
        print_step("8a", "格式化告警消息")
        alert_message = format_alert(ai_result, advice)
        
        print_step("9a", "发送告警通知")
        send_alert(alert_message)
        
        print("\n📋 告警消息内容:")
        print("-" * 50)
        print(alert_message)
        print("-" * 50)
    else:
        # 正常流程
        print_step("7b", "记录正常状态")
        log_normal_status()
    
    # 步骤 7: 自动启动网页展示
    web_success = start_web_server_and_open()
    
    # 总结
    print_header("执行结果汇总")
    print(f"🕐 执行时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"📊 数据处理: ✅ 成功")
    print(f"🧠 AI 分析: ✅ 成功")
    print(f"📝 巡检报告: ✅ 已生成")
    print(f"🔍 异常检测: {'⚠️ 发现异常' if has_anomalies else '✅ 正常'}")
    print(f"🌐 网页展示: {'✅ 已启动' if web_success else '❌ 启动失败'}")
    
    if patrol_report:
        print(f"📁 报告路径: {patrol_report['report_path']}")
        print(f"📋 报告摘要: {patrol_report['summary']}")
    
    if web_success:
        print(f"🔗 网页地址: http://localhost:8080")
        print("📱 您现在可以在浏览器中查看美观的巡检报告")
    
    print("\n🎉 智能监控巡检流程执行完成！")
    
    # n8n 导入提示
    print_header("n8n 工作流导入指南")
    print("📋 要在 n8n 中使用此流程，请按以下步骤操作：")
    print("1. 打开 n8n 界面: http://localhost:5678")
    print("2. 导入工作流文件: n8n-webhook-workflow.json 或 n8n-workflow-with-report.json")
    print("3. 激活工作流")
    print("4. 使用 webhook 触发或等待定时执行")
    print("\n📖 详细说明请参考: n8n-setup-guide.md")

if __name__ == "__main__":
    main()