#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试连接计数准确性
"""

import requests
import time
import threading
import socket

def test_connection_count():
    """测试连接计数准确性"""
    print("=" * 50)
    print("测试连接计数准确性")
    print("=" * 50)
    
    proxy_url = 'http://127.0.0.1:8888'
    proxies = {
        'http': proxy_url,
        'https': proxy_url
    }
    
    def make_request():
        """发送HTTP请求"""
        try:
            response = requests.get('http://httpbin.org/ip', proxies=proxies, timeout=5)
            return response.status_code
        except Exception as e:
            return f"Error: {e}"
    
    def get_stats():
        """获取统计信息"""
        try:
            response = requests.get('http://127.0.0.1:8889/api/stats', timeout=5)
            return response.json()
        except Exception as e:
            return None
    
    def get_connections():
        """获取连接列表"""
        try:
            response = requests.get('http://127.0.0.1:8889/api/connections', timeout=5)
            return response.json()
        except Exception as e:
            return None
    
    # 测试1: 单个连接
    print("1. 测试单个连接...")
    stats_before = get_stats()
    print(f"连接前统计: {stats_before}")
    
    result = make_request()
    print(f"请求结果: {result}")
    
    time.sleep(1)
    stats_after = get_stats()
    print(f"连接后统计: {stats_after}")
    
    connections = get_connections()
    print(f"活跃连接数: {len(connections) if connections else 0}")
    
    # 测试2: 多个并发连接
    print("\n2. 测试多个并发连接...")
    threads = []
    results = []
    
    def worker():
        result = make_request()
        results.append(result)
    
    # 创建5个并发请求
    for i in range(5):
        thread = threading.Thread(target=worker)
        threads.append(thread)
        thread.start()
    
    # 等待所有线程完成
    for thread in threads:
        thread.join()
    
    time.sleep(2)
    stats_concurrent = get_stats()
    print(f"并发连接后统计: {stats_concurrent}")
    
    connections = get_connections()
    print(f"活跃连接数: {len(connections) if connections else 0}")
    
    # 测试3: 连接计数同步
    print("\n3. 测试连接计数同步...")
    for i in range(3):
        stats = get_stats()
        connections = get_connections()
        actual_count = len(connections) if connections else 0
        reported_count = stats['active_connections'] if stats else 0
        
        print(f"第{i+1}次检查:")
        print(f"  报告连接数: {reported_count}")
        print(f"  实际连接数: {actual_count}")
        print(f"  计数同步: {'✓' if reported_count == actual_count else '✗'}")
        
        time.sleep(2)
    
    # 测试4: 网络禁用后的计数
    print("\n4. 测试网络禁用后的计数...")
    try:
        disable_response = requests.post('http://127.0.0.1:8889/api/disable-network', 
                                       json={'duration': 5}, timeout=5)
        print(f"网络禁用: {disable_response.json()}")
    except Exception as e:
        print(f"网络禁用失败: {e}")
    
    time.sleep(1)
    stats_disabled = get_stats()
    print(f"网络禁用后统计: {stats_disabled}")
    
    # 等待网络恢复
    time.sleep(6)
    stats_recovered = get_stats()
    print(f"网络恢复后统计: {stats_recovered}")
    
    print("\n" + "=" * 50)
    print("测试完成")
    print("=" * 50)

def test_socket_connections():
    """测试Socket连接计数"""
    print("\n测试Socket连接计数...")
    
    def create_socket_connection():
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(5)
            sock.connect(('127.0.0.1', 8888))
            
            # 发送HTTP请求
            request = b"GET http://httpbin.org/ip HTTP/1.1\r\nHost: httpbin.org\r\n\r\n"
            sock.send(request)
            
            # 接收响应
            response = sock.recv(4096)
            sock.close()
            
            return len(response) > 0
        except Exception as e:
            return False
    
    # 创建多个Socket连接
    for i in range(3):
        result = create_socket_connection()
        print(f"Socket连接 {i+1}: {'成功' if result else '失败'}")
        time.sleep(0.5)
    
    # 检查统计
    try:
        response = requests.get('http://127.0.0.1:8889/api/stats', timeout=5)
        stats = response.json()
        print(f"Socket测试后统计: {stats}")
    except Exception as e:
        print(f"获取统计失败: {e}")

if __name__ == '__main__':
    test_connection_count()
    test_socket_connections()
