#!/usr/bin/env python3
"""
自动启动网页服务器脚本
用于n8n工作流中自动启动巡检报告网页展示服务
"""

import os
import sys
import time
import signal
import subprocess
import requests
from pathlib import Path

def check_port_available(port=8080):
    """检查端口是否可用"""
    try:
        response = requests.get(f'http://localhost:{port}', timeout=2)
        return False  # 端口已被占用
    except requests.exceptions.RequestException:
        return True  # 端口可用

def kill_existing_server(port=8080):
    """杀死已存在的服务器进程"""
    try:
        # 查找占用端口的进程
        result = subprocess.run(['lsof', '-ti', f':{port}'], 
                              capture_output=True, text=True)
        if result.stdout.strip():
            pids = result.stdout.strip().split('\n')
            for pid in pids:
                try:
                    os.kill(int(pid), signal.SIGTERM)
                    print(f"🔄 已终止进程 PID: {pid}")
                    time.sleep(1)
                except ProcessLookupError:
                    pass
    except Exception as e:
        print(f"⚠️ 清理进程时出错: {e}")

def start_web_server():
    """启动网页服务器"""
    script_dir = Path(__file__).parent
    server_script = script_dir / "report_web_server.py"
    
    if not server_script.exists():
        print(f"❌ 找不到服务器脚本: {server_script}")
        return False
    
    print("🚀 启动巡检报告网页展示服务...")
    
    # 检查端口并清理
    if not check_port_available():
        print("🔄 检测到端口8080已被占用，正在清理...")
        kill_existing_server()
        time.sleep(2)
    
    try:
        # 启动服务器（后台运行）
        process = subprocess.Popen([
            sys.executable, str(server_script)
        ], cwd=str(script_dir), 
           stdout=subprocess.PIPE, 
           stderr=subprocess.PIPE)
        
        # 等待服务器启动
        print("⏳ 等待服务器启动...")
        for i in range(10):
            time.sleep(1)
            if not check_port_available():
                print("✅ 网页服务器启动成功！")
                print("🌐 访问地址: http://localhost:8080")
                return True
            print(f"   等待中... ({i+1}/10)")
        
        print("❌ 服务器启动超时")
        process.terminate()
        return False
        
    except Exception as e:
        print(f"❌ 启动服务器失败: {e}")
        return False

def open_browser():
    """打开浏览器"""
    try:
        print("🌐 正在打开浏览器...")
        subprocess.run(['open', 'http://localhost:8080'], check=True)
        print("✅ 浏览器已打开")
        return True
    except Exception as e:
        print(f"❌ 打开浏览器失败: {e}")
        return False

def main():
    """主函数"""
    print("=" * 60)
    print("🎯 自动启动巡检报告网页展示服务")
    print("=" * 60)
    
    # 启动网页服务器
    if start_web_server():
        # 等待一下确保服务完全启动
        time.sleep(2)
        
        # 打开浏览器
        open_browser()
        
        print("\n" + "=" * 60)
        print("🎉 自动化流程完成！")
        print("📊 您现在可以查看美观的巡检报告网页")
        print("🔗 访问地址: http://localhost:8080")
        print("=" * 60)
        
        return True
    else:
        print("\n" + "=" * 60)
        print("❌ 自动化流程失败")
        print("🔧 请手动运行: python report_web_server.py")
        print("=" * 60)
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)