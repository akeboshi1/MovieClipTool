#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
获取本机IP地址，用于移动设备代理设置
"""

import socket
import subprocess
import platform
import re

def get_local_ip():
    """获取本机局域网IP地址"""
    try:
        # 创建一个UDP socket连接到外部地址
        # 这不会实际发送数据，只是获取本地IP
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80))
            local_ip = s.getsockname()[0]
        return local_ip
    except Exception as e:
        print(f"获取IP地址失败: {e}")
        return None

def get_all_network_interfaces():
    """获取所有网络接口信息"""
    system = platform.system()
    interfaces = []
    
    try:
        if system == "Windows":
            # Windows系统
            result = subprocess.run(['ipconfig'], capture_output=True, text=True, encoding='gbk')
            lines = result.stdout.split('\n')
            
            current_interface = None
            for line in lines:
                line = line.strip()
                if '适配器' in line or 'adapter' in line.lower():
                    current_interface = line.replace('适配器 ', '').replace(':', '')
                elif 'IPv4' in line and '地址' in line:
                    ip_match = re.search(r'(\d+\.\d+\.\d+\.\d+)', line)
                    if ip_match and current_interface:
                        interfaces.append({
                            'name': current_interface,
                            'ip': ip_match.group(1),
                            'type': 'WiFi' if '无线' in current_interface or 'wireless' in current_interface.lower() else 'Ethernet'
                        })
        
        elif system == "Darwin":  # macOS
            result = subprocess.run(['ifconfig'], capture_output=True, text=True)
            lines = result.stdout.split('\n')
            
            current_interface = None
            for line in lines:
                if line and not line.startswith(' ') and not line.startswith('\t'):
                    current_interface = line.split(':')[0]
                elif 'inet ' in line and '127.0.0.1' not in line:
                    ip_match = re.search(r'inet (\d+\.\d+\.\d+\.\d+)', line)
                    if ip_match and current_interface:
                        interfaces.append({
                            'name': current_interface,
                            'ip': ip_match.group(1),
                            'type': 'WiFi' if 'en0' in current_interface or 'en1' in current_interface else 'Ethernet'
                        })
        
        else:  # Linux
            result = subprocess.run(['ip', 'addr', 'show'], capture_output=True, text=True)
            lines = result.stdout.split('\n')
            
            current_interface = None
            for line in lines:
                if line and not line.startswith(' '):
                    if ':' in line:
                        current_interface = line.split(':')[1].strip()
                elif 'inet ' in line and '127.0.0.1' not in line:
                    ip_match = re.search(r'inet (\d+\.\d+\.\d+\.\d+)', line)
                    if ip_match and current_interface:
                        interfaces.append({
                            'name': current_interface,
                            'ip': ip_match.group(1),
                            'type': 'WiFi' if 'wlan' in current_interface or 'wifi' in current_interface else 'Ethernet'
                        })
    
    except Exception as e:
        print(f"获取网络接口信息失败: {e}")
    
    return interfaces

def main():
    print("=" * 60)
    print("🌐 网络代理设置助手")
    print("=" * 60)
    
    # 获取主要IP地址
    main_ip = get_local_ip()
    if main_ip:
        print(f"📍 主要IP地址: {main_ip}")
        print(f"🔧 代理设置: {main_ip}:8888")
        print()
    
    # 获取所有网络接口
    interfaces = get_all_network_interfaces()
    if interfaces:
        print("📋 所有网络接口:")
        print("-" * 40)
        for i, interface in enumerate(interfaces, 1):
            print(f"{i}. {interface['name']}")
            print(f"   IP地址: {interface['ip']}")
            print(f"   类型: {interface['type']}")
            print(f"   代理设置: {interface['ip']}:8888")
            print()
    
    print("📱 移动设备代理设置步骤:")
    print("-" * 40)
    print("1. 确保手机和电脑连接在同一个WiFi网络")
    print("2. 在手机WiFi设置中配置代理:")
    print("   - 代理类型: 手动")
    print("   - 代理主机: 上面显示的IP地址")
    print("   - 代理端口: 8888")
    print("3. 启动弱网代理服务器")
    print("4. 访问Web管理界面: http://127.0.0.1:8889")
    print()
    
    print("🔍 验证代理是否生效:")
    print("-" * 40)
    print("1. 在手机浏览器访问任意网站")
    print("2. 查看Web管理界面的连接统计")
    print("3. 如果看到新的连接，说明代理设置成功")
    print()
    
    print("⚠️  注意事项:")
    print("-" * 40)
    print("• 确保防火墙允许8888端口")
    print("• 某些应用可能不支持HTTP代理")
    print("• 代理设置后，所有网络流量都会经过代理")
    print("• 测试完成后记得关闭代理设置")

if __name__ == '__main__':
    main()
