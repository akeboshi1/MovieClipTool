#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试网络禁用功能
"""

import requests
import time
import threading

def test_network_disable():
    """测试网络禁用功能"""
    print("=" * 50)
    print("测试网络禁用功能")
    print("=" * 50)
    
    proxy_url = 'http://127.0.0.1:8888'
    proxies = {
        'http': proxy_url,
        'https': proxy_url
    }
    
    # 测试正常连接
    print("1. 测试正常连接...")
    try:
        response = requests.get('http://httpbin.org/ip', proxies=proxies, timeout=5)
        print(f"✓ 正常连接成功: {response.status_code}")
    except Exception as e:
        print(f"✗ 正常连接失败: {e}")
    
    # 禁用网络
    print("\n2. 禁用网络 10 秒...")
    try:
        disable_response = requests.post('http://127.0.0.1:8889/api/disable-network', 
                                       json={'duration': 10}, timeout=5)
        print(f"✓ 网络禁用请求: {disable_response.json()}")
    except Exception as e:
        print(f"✗ 网络禁用失败: {e}")
    
    # 测试连接被拒绝
    print("\n3. 测试连接被拒绝...")
    for i in range(3):
        try:
            response = requests.get('http://httpbin.org/ip', proxies=proxies, timeout=2)
            print(f"✗ 连接应该被拒绝，但成功了: {response.status_code}")
        except requests.exceptions.ProxyError as e:
            print(f"✓ 连接被正确拒绝: {e}")
        except requests.exceptions.Timeout as e:
            print(f"✓ 连接超时 (预期): {e}")
        except Exception as e:
            print(f"✓ 连接失败 (预期): {e}")
        
        time.sleep(1)
    
    # 等待网络恢复
    print("\n4. 等待网络恢复...")
    time.sleep(12)
    
    # 测试网络恢复
    print("\n5. 测试网络恢复...")
    try:
        response = requests.get('http://httpbin.org/ip', proxies=proxies, timeout=5)
        print(f"✓ 网络恢复成功: {response.status_code}")
    except Exception as e:
        print(f"✗ 网络恢复失败: {e}")
    
    # 手动恢复网络
    print("\n6. 手动恢复网络...")
    try:
        enable_response = requests.post('http://127.0.0.1:8889/api/enable-network', timeout=5)
        print(f"✓ 手动恢复请求: {enable_response.json()}")
    except Exception as e:
        print(f"✗ 手动恢复失败: {e}")
    
    print("\n" + "=" * 50)
    print("测试完成")
    print("=" * 50)

def test_web_interface():
    """测试Web界面统计"""
    print("\n检查Web界面统计...")
    try:
        response = requests.get('http://127.0.0.1:8889/api/stats', timeout=5)
        stats = response.json()
        print(f"网络禁用次数: {stats.get('network_disabled_count', 0)}")
        print(f"总连接数: {stats.get('total_connections', 0)}")
        print(f"活跃连接数: {stats.get('active_connections', 0)}")
    except Exception as e:
        print(f"获取统计信息失败: {e}")

if __name__ == '__main__':
    test_network_disable()
    test_web_interface()
