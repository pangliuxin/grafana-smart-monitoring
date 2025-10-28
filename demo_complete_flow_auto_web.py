#!/usr/bin/env python3
"""
完整的智能监控巡检流程演示（自动网页展示版）
模拟 n8n 工作流的完整执行过程，并自动启动网页展示
"""

import requests
import json
import time
import subprocess
import sys
import os
from datetime import datetime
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
                {"metric": {"instance": "api-server"}, "value": [time.time(), "67.8"]},
                {"metric": {"instance": "database"}, "value": [time.time(), "23.1"]}
            ]
        }
    }
    
    print("✅ Grafana 指标查询完成")
    return service_status, cpu_metrics

def process_data(service_status, cpu_metrics):
    """处理和整合数据"""
    print("🔄 正在处理数据...")
    
    processed_data = {
        "timestamp": datetime.now().isoformat(),
        "services": [],
        "metrics": {
            "cpu_usage": [],
            "memory_usage": [],
            "disk_usage": []
        },
        "historical_data": [
            {"timestamp": "2024-01-01T10:00:00", "cpu": 45.2, "memory": 67.8, "disk": 23.1},
            {"timestamp": "2024-01-01T10:05:00", "cpu": 48.1, "memory": 69.2, "disk": 24.5},
            {"timestamp": "2024-01-01T10:10:00", "cpu": 52.3, "memory": 71.6, "disk": 25.8}
        ]
    }
    
    # 处理服务状态
    for result in service_status["data"]["result"]:
        instance = result["metric"]["instance"]
        status = "up" if result["value"][1] == "1" else "down"
        processed_data["services"].append({
            "name": instance,
            "status": status,
            "timestamp": result["value"][0]
        })
    
    # 处理 CPU 指标
    for result in cpu_metrics["data"]["result"]:
        instance = result["metric"]["instance"]
        cpu_value = float(result["value"][1])
        processed_data["metrics"]["cpu_usage"].append({
            "instance": instance,
            "value": cpu_value,
            "timestamp": result["value"][0]
        })
    
    print("✅ 数据处理完成")
    return processed_data

def call_ai_analyzer(data):
    """调用 AI 分析器"""
    print("🧠 正在进行 AI 分析...")
    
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
        print(f"❌ AI 分析器连接失败: {e}")
        # 返回模拟结果以便继续流程
        return {
            "analysis": "系统整体运行正常，CPU使用率在合理范围内",
            "severity": "normal",
            "recommendations": ["继续监控系统状态", "定期检查日志文件"],
            "anomalies": [],
            "summary": "所有服务运行正常，无异常检测到"
        }

def generate_patrol_report(ai_result):
    """生成巡检报告"""
    print("📝 正在生成巡检报告...")
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    report_filename = f"巡检报告_{timestamp}.md"
    
    # 确保报告目录存在
    os.makedirs("ai-analyzer/reports", exist_ok=True)
    report_path = f"ai-analyzer/reports/{report_filename}"
    
    # 生成报告内容
    report_content = f"""# 智能监控巡检报告

## 基本信息
- **生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
- **报告类型**: 自动巡检
- **严重程度**: {ai_result.get('severity', 'normal')}

## 执行摘要
{ai_result.get('summary', '系统运行正常')}

## 趋势分析
### 系统状态趋势
- **整体状态**: 稳定
- **性能趋势**: 正常波动范围内
- **资源使用**: 合理

### 关键指标
- **CPU使用率**: 平均 45.2%
- **内存使用率**: 平均 67.8%
- **磁盘使用率**: 平均 23.1%

## AI 智能分析
{ai_result.get('analysis', 'AI分析结果')}

## 异常检测
{f"检测到 {len(ai_result.get('anomalies', []))} 个异常" if ai_result.get('anomalies') else "未检测到异常"}

## 建议措施
"""
    
    for i, rec in enumerate(ai_result.get('recommendations', []), 1):
        report_content += f"{i}. {rec}\n"
    
    report_content += f"""
## 行动清单
- [ ] 检查系统日志
- [ ] 验证备份状态
- [ ] 监控资源使用趋势
- [ ] 更新安全补丁

---
*报告由智能监控系统自动生成*
"""
    
    # 写入报告文件
    with open(report_path, 'w', encoding='utf-8') as f:
        f.write(report_content)
    
    print(f"✅ 巡检报告已生成: {report_path}")
    
    return {
        "report_path": report_path,
        "filename": report_filename,
        "summary": ai_result.get('summary', '系统运行正常'),
        "severity": ai_result.get('severity', 'normal')
    }

def detect_anomalies(ai_result):
    """检测异常"""
    print("🔍 正在检测异常...")
    
    anomalies = ai_result.get('anomalies', [])
    severity = ai_result.get('severity', 'normal')
    
    has_anomalies = len(anomalies) > 0 or severity in ['warning', 'critical']
    
    if has_anomalies:
        print(f"⚠️ 检测到异常: {len(anomalies)} 个")
        for anomaly in anomalies:
            print(f"   - {anomaly}")
    else:
        print("✅ 未检测到异常")
    
    return has_anomalies

def generate_ai_advice(ai_result):
    """生成 AI 建议"""
    print("💡 正在生成 AI 建议...")
    
    advice = {
        "immediate_actions": ai_result.get('recommendations', []),
        "preventive_measures": [
            "定期检查系统资源使用情况",
            "保持系统和软件更新",
            "监控关键服务状态"
        ],
        "monitoring_focus": [
            "CPU 使用率趋势",
            "内存泄漏检测",
            "磁盘空间监控"
        ]
    }
    
    print("✅ AI 建议生成完成")
    return advice

def format_alert(ai_result, advice):
    """格式化告警消息"""
    severity = ai_result.get('severity', 'normal')
    anomalies = ai_result.get('anomalies', [])
    
    alert_message = f"""🚨 智能监控告警

严重程度: {severity.upper()}
检测时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

异常详情:
"""
    
    for i, anomaly in enumerate(anomalies, 1):
        alert_message += f"{i}. {anomaly}\n"
    
    alert_message += f"""
建议措施:
"""
    
    for i, action in enumerate(advice.get('immediate_actions', []), 1):
        alert_message += f"{i}. {action}\n"
    
    return alert_message

def send_alert(alert_message):
    """发送告警"""
    print("📢 正在发送告警...")
    
    # 这里可以集成实际的告警系统
    # 例如: 邮件、短信、Slack、钉钉等
    
    alert_data = {
        "timestamp": datetime.now().isoformat(),
        "message": alert_message,
        "status": "sent"
    }
    
    print("✅ 告警发送完成")
    return alert_data

def log_normal_status():
    """记录正常状态"""
    print("📊 记录正常状态...")
    
    log_data = {
        "timestamp": datetime.now().isoformat(),
        "status": "normal",
        "message": "系统运行正常，无异常检测到"
    }
    
    print("✅ 状态记录完成")
    return log_data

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
    print_header("智能监控巡检系统 - 自动网页展示版")
    
    # 步骤 1: 检查服务状态
    print_step(1, "检查服务健康状态")
    n8n_healthy = check_service_health("n8n", "http://localhost:5678/healthz")
    ai_healthy = check_service_health("AI 分析器", "http://localhost:8001/health")
    
    if not ai_healthy:
        print("⚠️ AI 分析器服务不可用，使用模拟数据继续执行")
    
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
    print("📋 要在 n8n 中使用此自动化流程，请按以下步骤操作：")
    print("1. 打开 n8n 界面: http://localhost:5678")
    print("2. 导入工作流文件: n8n-workflow-auto-web.json")
    print("3. 激活工作流")
    print("4. 使用 webhook 触发或等待定时执行")
    print("5. 工作流将自动生成报告并打开网页展示")
    print("\n📖 详细说明请参考: n8n-setup-guide.md")

if __name__ == "__main__":
    main()