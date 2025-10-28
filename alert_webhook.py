#!/usr/bin/env python3
"""
告警Webhook服务
接收来自n8n的告警通知并进行处理
"""

from flask import Flask, request, jsonify
import json
import logging
from datetime import datetime
import os

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('alerts.log'),
        logging.StreamHandler()
    ]
)

app = Flask(__name__)

# 存储告警历史
alerts_history = []

@app.route('/webhook/alert', methods=['POST'])
def receive_alert():
    """接收告警通知"""
    try:
        # 获取告警数据
        alert_data = request.get_json()
        
        if not alert_data:
            return jsonify({'error': '无效的告警数据'}), 400
        
        # 添加接收时间戳
        alert_data['received_at'] = datetime.now().isoformat()
        
        # 存储到历史记录
        alerts_history.append(alert_data)
        
        # 记录日志
        logging.info(f"🚨 收到告警: {alert_data.get('title', '未知告警')}")
        logging.info(f"   严重级别: {alert_data.get('severity', 'unknown')}")
        logging.info(f"   摘要: {alert_data.get('summary', '无摘要')}")
        
        # 打印详细告警信息
        print("\n" + "="*60)
        print("🚨 新告警通知")
        print("="*60)
        print(f"告警ID: {alert_data.get('alert_id', 'N/A')}")
        print(f"时间: {alert_data.get('timestamp', 'N/A')}")
        print(f"严重级别: {alert_data.get('severity', 'unknown').upper()}")
        print(f"标题: {alert_data.get('title', '未知告警')}")
        print(f"摘要: {alert_data.get('summary', '无摘要')}")
        
        # 显示异常信息
        anomalies = alert_data.get('anomalies', [])
        if anomalies:
            print(f"\n检测到的异常 ({alert_data.get('anomaly_count', len(anomalies))}个):")
            for i, anomaly in enumerate(anomalies, 1):
                if isinstance(anomaly, dict):
                    print(f"  {i}. {anomaly.get('description', anomaly)}")
                else:
                    print(f"  {i}. {anomaly}")
        
        # 显示AI建议
        advice = alert_data.get('advice')
        if advice:
            print(f"\nAI建议: {advice}")
        
        # 显示推荐操作
        actions = alert_data.get('actions', [])
        if actions:
            print("\n推荐操作:")
            for i, action in enumerate(actions, 1):
                print(f"  {i}. {action}")
        
        print(f"\n来源: {alert_data.get('source', 'Unknown')}")
        print("="*60)
        
        # 如果是高严重级别，发送额外通知
        severity = alert_data.get('severity', '').lower()
        if severity in ['critical', 'high', 'error']:
            send_high_priority_notification(alert_data)
        
        return jsonify({
            'status': 'success',
            'message': '告警已接收并处理',
            'alert_id': alert_data.get('alert_id'),
            'received_at': alert_data['received_at']
        })
        
    except Exception as e:
        logging.error(f"处理告警时发生错误: {e}")
        return jsonify({'error': f'处理告警失败: {str(e)}'}), 500

@app.route('/alerts', methods=['GET'])
def get_alerts():
    """获取告警历史"""
    try:
        # 获取查询参数
        limit = request.args.get('limit', 50, type=int)
        severity = request.args.get('severity')
        
        # 过滤告警
        filtered_alerts = alerts_history
        if severity:
            filtered_alerts = [
                alert for alert in alerts_history 
                if alert.get('severity', '').lower() == severity.lower()
            ]
        
        # 限制数量（最新的在前）
        recent_alerts = filtered_alerts[-limit:] if limit > 0 else filtered_alerts
        recent_alerts.reverse()  # 最新的在前
        
        return jsonify({
            'total': len(alerts_history),
            'filtered': len(filtered_alerts),
            'returned': len(recent_alerts),
            'alerts': recent_alerts
        })
        
    except Exception as e:
        logging.error(f"获取告警历史时发生错误: {e}")
        return jsonify({'error': f'获取告警历史失败: {str(e)}'}), 500

@app.route('/alerts/stats', methods=['GET'])
def get_alert_stats():
    """获取告警统计信息"""
    try:
        if not alerts_history:
            return jsonify({
                'total_alerts': 0,
                'by_severity': {},
                'recent_24h': 0,
                'message': '暂无告警数据'
            })
        
        # 按严重级别统计
        severity_stats = {}
        recent_24h = 0
        now = datetime.now()
        
        for alert in alerts_history:
            # 统计严重级别
            severity = alert.get('severity', 'unknown').lower()
            severity_stats[severity] = severity_stats.get(severity, 0) + 1
            
            # 统计最近24小时
            try:
                alert_time = datetime.fromisoformat(alert.get('timestamp', '').replace('Z', '+00:00'))
                if (now - alert_time).total_seconds() < 86400:  # 24小时
                    recent_24h += 1
            except:
                pass
        
        return jsonify({
            'total_alerts': len(alerts_history),
            'by_severity': severity_stats,
            'recent_24h': recent_24h,
            'latest_alert': alerts_history[-1] if alerts_history else None
        })
        
    except Exception as e:
        logging.error(f"获取告警统计时发生错误: {e}")
        return jsonify({'error': f'获取告警统计失败: {str(e)}'}), 500

@app.route('/health', methods=['GET'])
def health_check():
    """健康检查"""
    return jsonify({
        'status': 'healthy',
        'service': 'Alert Webhook Service',
        'timestamp': datetime.now().isoformat(),
        'alerts_received': len(alerts_history)
    })

def send_high_priority_notification(alert_data):
    """发送高优先级告警的额外通知"""
    try:
        # 这里可以集成其他通知渠道
        # 例如：邮件、Slack、微信等
        
        logging.warning(f"🔥 高优先级告警: {alert_data.get('title')}")
        
        # 可以在这里添加更多通知逻辑
        # send_email_notification(alert_data)
        # send_slack_notification(alert_data)
        # send_wechat_notification(alert_data)
        
    except Exception as e:
        logging.error(f"发送高优先级通知时发生错误: {e}")

@app.route('/', methods=['GET'])
def index():
    """首页"""
    return jsonify({
        'service': 'Grafana智能监控告警Webhook服务',
        'version': '1.0.0',
        'endpoints': {
            'POST /webhook/alert': '接收告警通知',
            'GET /alerts': '获取告警历史',
            'GET /alerts/stats': '获取告警统计',
            'GET /health': '健康检查'
        },
        'status': 'running',
        'alerts_received': len(alerts_history)
    })

if __name__ == '__main__':
    print("🚀 启动告警Webhook服务...")
    print("📡 监听端口: 8002")
    print("🔗 Webhook URL: http://localhost:8002/webhook/alert")
    print("📊 告警历史: http://localhost:8002/alerts")
    print("📈 告警统计: http://localhost:8002/alerts/stats")
    print("❤️  健康检查: http://localhost:8002/health")
    print("-" * 50)
    
    app.run(host='0.0.0.0', port=8002, debug=True)