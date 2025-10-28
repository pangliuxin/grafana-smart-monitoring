#!/usr/bin/env python3
"""
巡检报告网页展示服务
提供美观的Web界面来查看和管理巡检报告
"""

from flask import Flask, render_template, jsonify, send_from_directory, request
import os
import re
from datetime import datetime, timedelta
from pathlib import Path

app = Flask(__name__, template_folder='web_templates')

# 报告目录
REPORTS_DIR = Path(__file__).parent

def parse_report_metadata(filename):
    """解析报告文件名和内容，提取元数据"""
    try:
        # 从文件名提取时间戳
        timestamp_match = re.search(r'(\d{8}_\d{6})', filename)
        if timestamp_match:
            timestamp_str = timestamp_match.group(1)
            timestamp = datetime.strptime(timestamp_str, '%Y%m%d_%H%M%S')
        else:
            # 如果文件名没有时间戳，使用文件修改时间
            file_path = REPORTS_DIR / filename
            timestamp = datetime.fromtimestamp(file_path.stat().st_mtime)
        
        # 读取文件内容
        file_path = REPORTS_DIR / filename
        if file_path.exists():
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # 提取严重程度
            severity_match = re.search(r'严重程度[：:]\s*(\w+)', content)
            severity = severity_match.group(1).lower() if severity_match else 'normal'
            
            # 提取异常数量
            anomaly_match = re.search(r'异常数量[：:]\s*(\d+)', content)
            anomaly_count = int(anomaly_match.group(1)) if anomaly_match else 0
            
            # 提取摘要
            summary_match = re.search(r'## 执行摘要\n\n(.+?)(?=\n##|\n\n##|$)', content, re.DOTALL)
            summary = summary_match.group(1).strip() if summary_match else "系统巡检报告"
            
            return {
                'filename': filename,
                'timestamp': timestamp,
                'severity': severity,
                'anomaly_count': anomaly_count,
                'summary': summary
            }
    except Exception as e:
        print(f"解析报告 {filename} 时出错: {e}")
        return None

def get_severity_color(severity):
    """获取严重程度对应的颜色"""
    colors = {
        'normal': 'success',
        'low': 'info', 
        'medium': 'warning',
        'high': 'danger',
        'critical': 'danger'
    }
    return colors.get(severity, 'secondary')

def get_severity_icon(severity):
    """获取严重程度对应的图标"""
    icons = {
        'normal': 'check-circle',
        'low': 'info-circle',
        'medium': 'exclamation-triangle', 
        'high': 'exclamation-circle',
        'critical': 'times-circle'
    }
    return icons.get(severity, 'question-circle')

@app.route('/')
def index():
    """首页 - 显示报告列表"""
    try:
        # 获取所有报告文件
        report_files = list(REPORTS_DIR.glob("*.md"))
        reports = []
        
        for file_path in sorted(report_files, reverse=True):
            filename = file_path.name
            metadata = parse_report_metadata(filename)
            if metadata:
                reports.append(metadata)
        
        # 统计数据
        total_reports = len(reports)
        normal_reports = len([r for r in reports if r['severity'] == 'normal'])
        warning_reports = len([r for r in reports if r['severity'] in ['medium', 'high']])
        critical_reports = len([r for r in reports if r['severity'] == 'critical'])
        
        return render_template('index.html', 
                             reports=reports,
                             total_reports=total_reports,
                             normal_reports=normal_reports,
                             warning_reports=warning_reports,
                             critical_reports=critical_reports)
    except Exception as e:
        return f"加载报告列表时出错: {str(e)}", 500

@app.route('/report/<filename>')
def view_report(filename):
    """查看具体报告"""
    try:
        file_path = REPORTS_DIR / filename
        if not file_path.exists():
            return "报告文件不存在", 404
        
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 解析报告元数据
        metadata = parse_report_metadata(filename)
        if not metadata:
            return "无法解析报告元数据", 500
        
        return render_template('report_detail.html', 
                             report=metadata,
                             report_content=content,
                             filename=filename,
                             timedelta=timedelta)
    except Exception as e:
        return f"加载报告时出错: {str(e)}", 500

@app.route('/api/reports')
def api_reports():
    """API接口 - 获取报告列表"""
    try:
        report_files = list(REPORTS_DIR.glob("*.md"))
        reports = []
        
        for file_path in sorted(report_files, reverse=True):
            filename = file_path.name
            metadata = parse_report_metadata(filename)
            if metadata:
                # 转换datetime为字符串以便JSON序列化
                metadata['timestamp'] = metadata['timestamp'].isoformat()
                reports.append(metadata)
        
        return jsonify({
            'success': True,
            'reports': reports,
            'total': len(reports)
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/report/<filename>')
def api_report_detail(filename):
    """API接口 - 获取报告详情"""
    try:
        file_path = REPORTS_DIR / filename
        if not file_path.exists():
            return jsonify({'success': False, 'error': '报告文件不存在'}), 404
        
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        metadata = parse_report_metadata(filename)
        if not metadata:
            return jsonify({'success': False, 'error': '无法解析报告元数据'}), 500
        
        # 转换datetime为字符串
        metadata['timestamp'] = metadata['timestamp'].isoformat()
        
        return jsonify({
            'success': True,
            'metadata': metadata,
            'content': content
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/static/<path:filename>')
def static_files(filename):
    """静态文件服务"""
    static_dir = REPORTS_DIR / 'web_static'
    if static_dir.exists():
        return send_from_directory(static_dir, filename)
    return "静态文件不存在", 404

@app.errorhandler(404)
def not_found(error):
    """404错误处理"""
    return render_template('base.html'), 404

@app.errorhandler(500)
def internal_error(error):
    """500错误处理"""
    return render_template('base.html'), 500

if __name__ == '__main__':
    print("🚀 启动巡检报告网页展示服务...")
    print(f"📁 报告目录: {REPORTS_DIR}")
    print(f"🌐 访问地址: http://localhost:8080")
    print("📊 功能特性:")
    print("   - 美观的报告列表展示")
    print("   - 详细的报告内容查看")
    print("   - 响应式设计支持")
    print("   - 实时数据统计")
    print("   - API接口支持")
    
    app.run(host='0.0.0.0', port=8080, debug=True)