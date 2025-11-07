#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
弱网测试代理服务器
支持HTTP/HTTPS代理协议，提供完整的弱网测试功能
"""

import asyncio
import socket
import threading
import time
import random
import json
import logging
import urllib.parse
from typing import Optional, Dict, Any
from dataclasses import dataclass
from flask import Flask, render_template_string, request, jsonify
import argparse
import signal
import sys

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@dataclass
class NetworkConfig:
    """网络配置类"""
    bandwidth_limit: int = 1024 * 1024  # 带宽限制 (bytes/s)
    latency: float = 0.0  # 延迟 (ms)
    packet_loss: float = 0.0  # 丢包率 (0.0-1.0)
    jitter: float = 0.0  # 抖动 (ms)
    connection_drop_rate: float = 0.0  # 连接断开率 (0.0-1.0)
    drop_duration: float = 1.0  # 断开持续时间 (s)
    mtu: int = 1500  # MTU大小 (bytes)

class WeakNetworkProxy:
    """弱网代理服务器"""
    
    def __init__(self, listen_port: int = 8888):
        self.listen_port = listen_port
        self.config = NetworkConfig()
        self.running = False
        self.connections: Dict[int, Dict] = {}
        self.connection_id = 0
        self.network_disabled = False  # 网络是否被禁用
        self.network_disable_until = 0  # 网络禁用结束时间
        self.network_disable_delay = 0  # 延迟断网剩余时间
        self.network_disable_start_time = 0  # 延迟断网开始时间
        self.stats = {
            'total_connections': 0,
            'active_connections': 0,
            'dropped_connections': 0,
            'total_bytes_sent': 0,
            'total_bytes_received': 0,
            'packets_dropped': 0,
            'network_disabled_count': 0  # 网络禁用次数
        }
        
    def start(self):
        """启动代理服务器"""
        self.running = True
        logger.info(f"启动弱网代理服务器，监听端口: {self.listen_port}")
        
        # 启动Web管理界面
        web_thread = threading.Thread(target=self._start_web_interface, daemon=True)
        web_thread.start()
        
        # 启动代理服务器
        try:
            server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            server_socket.bind(('0.0.0.0', self.listen_port))
            server_socket.listen(100)
            
            logger.info(f"代理服务器已启动，等待连接...")
            
            while self.running:
                try:
                    client_socket, client_addr = server_socket.accept()
                    self.stats['total_connections'] += 1
                    
                    # 创建新连接处理线程
                    conn_id = self.connection_id
                    self.connection_id += 1
                    
                    conn_thread = threading.Thread(
                        target=self._handle_connection,
                        args=(client_socket, client_addr, conn_id),
                        daemon=True
                    )
                    conn_thread.start()
                    
                except Exception as e:
                    if self.running:
                        logger.error(f"接受连接时出错: {e}")
                        
        except Exception as e:
            logger.error(f"启动代理服务器失败: {e}")
        finally:
            server_socket.close()
            
    def stop(self):
        """停止代理服务器"""
        self.running = False
        logger.info("正在停止代理服务器...")
        
        # 关闭所有活跃连接
        for conn_id, conn_info in list(self.connections.items()):
            try:
                if conn_info['client_socket']:
                    conn_info['client_socket'].close()
                if conn_info.get('target_socket'):
                    conn_info['target_socket'].close()
            except:
                pass
                
        self.connections.clear()
        logger.info("代理服务器已停止")
        
    def disable_network(self, duration: float, delay: float = 0):
        """禁用网络连接指定时间，可选择延迟断网"""
        self.stats['network_disabled_count'] += 1
        
        if delay > 0:
            # 延迟断网：先设置延迟状态，不立即禁用网络
            self.network_disable_delay = delay
            self.network_disable_start_time = time.time()
            self.network_disable_until = time.time() + delay + duration
            self.network_disabled = False  # 延迟期间网络仍然可用
            logger.info(f"网络将在 {delay} 秒后禁用，持续时间: {duration}秒")
            # 启动延迟断网线程
            delay_thread = threading.Thread(
                target=self._delayed_disable_thread,
                args=(delay, duration),
                daemon=True
            )
            delay_thread.start()
        else:
            # 立即断网
            self.network_disabled = True
            self.network_disable_until = time.time() + duration
            self.network_disable_delay = 0
            self.network_disable_start_time = 0
            logger.info(f"网络已禁用，持续时间: {duration}秒")
            # 立即断开所有现有连接
            self._disconnect_all_connections()
        
        # 启动恢复线程
        recovery_thread = threading.Thread(
            target=self._network_recovery_thread,
            args=(duration,),
            daemon=True
        )
        recovery_thread.start()
    
    def _delayed_disable_thread(self, delay: float, duration: float):
        """延迟断网线程"""
        time.sleep(delay)
        logger.info(f"延迟 {delay} 秒后开始断网")
        # 现在才真正禁用网络
        self.network_disabled = True
        self.network_disable_delay = 0
        self.network_disable_start_time = 0
        self._disconnect_all_connections()
    
    def _disconnect_all_connections(self):
        """断开所有现有连接"""
        dropped_count = 0
        for conn_id, conn_info in list(self.connections.items()):
            try:
                if conn_info['client_socket']:
                    conn_info['client_socket'].close()
                if conn_info.get('target_socket'):
                    conn_info['target_socket'].close()
                dropped_count += 1
            except:
                pass
        
        # 清理连接记录
        self.connections.clear()
        self.stats['active_connections'] = 0
        self.stats['dropped_connections'] += dropped_count
        
        logger.info(f"断开了 {dropped_count} 个连接")
        
    def _network_recovery_thread(self, duration: float):
        """网络恢复线程"""
        time.sleep(duration)
        self.network_disabled = False
        self.network_disable_until = 0
        logger.info("网络已恢复")
        
    def is_network_available(self) -> bool:
        """检查网络是否可用"""
        if self.network_disabled:
            if time.time() >= self.network_disable_until:
                self.network_disabled = False
                self.network_disable_until = 0
                self.network_disable_delay = 0
                self.network_disable_start_time = 0
                logger.info("网络已自动恢复")
                return True
            return False
        return True
    
    def get_disable_countdown(self) -> float:
        """获取延迟断网倒计时（秒）"""
        if self.network_disable_delay > 0 and self.network_disable_start_time > 0:
            elapsed = time.time() - self.network_disable_start_time
            remaining = max(0, self.network_disable_delay - elapsed)
            return remaining
        return 0
        
    def sync_connection_count(self):
        """同步连接计数，确保统计数据准确"""
        actual_count = len(self.connections)
        if self.stats['active_connections'] != actual_count:
            logger.warning(f"连接计数不同步: 统计={self.stats['active_connections']}, 实际={actual_count}")
            self.stats['active_connections'] = actual_count
        
    def _handle_connection(self, client_socket: socket.socket, client_addr: tuple, conn_id: int):
        """处理客户端连接"""
        target_socket = None
        connection_added = False
        
        try:
            # 检查网络是否被禁用
            if not self.is_network_available():
                logger.info(f"网络被禁用，拒绝连接: {client_addr}")
                client_socket.close()
                return
                
            # 检查是否应该断开连接
            if random.random() < self.config.connection_drop_rate:
                logger.info(f"模拟连接断开: {client_addr}")
                self.stats['dropped_connections'] += 1
                client_socket.close()
                return
                
            # 记录连接信息
            self.connections[conn_id] = {
                'client_socket': client_socket,
                'target_socket': None,
                'client_addr': client_addr,
                'start_time': time.time(),
                'bytes_sent': 0,
                'bytes_received': 0,
                'target_host': None,
                'target_port': None
            }
            self.stats['active_connections'] += 1
            connection_added = True
            
            logger.info(f"新连接: {client_addr} (ID: {conn_id})")
            
            # 设置socket超时
            client_socket.settimeout(30.0)
            
            # 读取HTTP请求头
            request_data = b''
            while True:
                try:
                    chunk = client_socket.recv(4096)
                    if not chunk:
                        break
                    request_data += chunk
                    if b'\r\n\r\n' in request_data:
                        break
                except socket.timeout:
                    break
                except Exception as e:
                    logger.debug(f"读取请求数据错误: {e}")
                    break
            
            if not request_data:
                logger.warning(f"连接 {conn_id} 没有收到数据")
                return
                
            # 解析HTTP请求
            request_lines = request_data.decode('utf-8', errors='ignore').split('\r\n')
            if not request_lines:
                return
                
            first_line = request_lines[0]
            logger.info(f"连接 {conn_id} 请求: {first_line}")
            
            # 解析目标地址
            if first_line.startswith('CONNECT'):
                # HTTPS代理请求
                parts = first_line.split()
                if len(parts) >= 2:
                    target_host, target_port = parts[1].split(':')
                    target_port = int(target_port)
                else:
                    logger.error(f"无效的CONNECT请求: {first_line}")
                    return
            elif first_line.startswith(('GET', 'POST', 'PUT', 'DELETE', 'HEAD', 'OPTIONS')):
                # HTTP代理请求
                parts = first_line.split()
                if len(parts) >= 2:
                    url = parts[1]
                    if url.startswith('http://'):
                        parsed = urllib.parse.urlparse(url)
                        target_host = parsed.hostname
                        target_port = parsed.port or 80
                    else:
                        # 相对URL，需要从Host头获取
                        target_host = None
                        target_port = 80
                        for line in request_lines[1:]:
                            if line.lower().startswith('host:'):
                                host_value = line.split(':', 1)[1].strip()
                                if ':' in host_value:
                                    target_host, target_port = host_value.split(':')
                                    target_port = int(target_port)
                                else:
                                    target_host = host_value
                                break
                        
                        if not target_host:
                            logger.error(f"无法解析目标主机: {first_line}")
                            return
                else:
                    logger.error(f"无效的HTTP请求: {first_line}")
                    return
            else:
                logger.error(f"不支持的请求类型: {first_line}")
                return
            
            # 建立到目标服务器的连接
            try:
                target_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                target_socket.settimeout(30.0)
                target_socket.connect((target_host, target_port))
                self.connections[conn_id]['target_socket'] = target_socket
                self.connections[conn_id]['target_host'] = target_host
                self.connections[conn_id]['target_port'] = target_port
                
                logger.info(f"连接 {conn_id} 已连接到目标: {target_host}:{target_port}")
                
                # 如果是CONNECT请求，发送200响应
                if first_line.startswith('CONNECT'):
                    response = b'HTTP/1.1 200 Connection Established\r\n\r\n'
                    client_socket.send(response)
                    self.connections[conn_id]['bytes_sent'] += len(response)
                    self.stats['total_bytes_sent'] += len(response)
                else:
                    # 转发HTTP请求
                    target_socket.send(request_data)
                    self.connections[conn_id]['bytes_sent'] += len(request_data)
                    self.stats['total_bytes_sent'] += len(request_data)
                
                # 启动数据转发线程
                client_to_target = threading.Thread(
                    target=self._forward_data,
                    args=(client_socket, target_socket, conn_id, 'client_to_target'),
                    daemon=True
                )
                target_to_client = threading.Thread(
                    target=self._forward_data,
                    args=(target_socket, client_socket, conn_id, 'target_to_client'),
                    daemon=True
                )
                
                client_to_target.start()
                target_to_client.start()
                
                # 等待任一方向的数据传输结束
                client_to_target.join()
                target_to_client.join()
                
            except Exception as e:
                logger.error(f"连接目标服务器失败: {e}")
                if first_line.startswith('CONNECT'):
                    error_response = b'HTTP/1.1 502 Bad Gateway\r\n\r\n'
                    client_socket.send(error_response)
                return
                        
        except Exception as e:
            logger.error(f"处理连接 {conn_id} 时出错: {e}")
        finally:
            # 清理连接
            try:
                if client_socket:
                    client_socket.close()
                if target_socket:
                    target_socket.close()
            except:
                pass
                
            # 只有真正添加的连接才减少计数
            if connection_added and conn_id in self.connections:
                del self.connections[conn_id]
                self.stats['active_connections'] -= 1
                logger.info(f"连接 {conn_id} 已关闭")
            elif conn_id in self.connections:
                # 如果连接存在但没有被正确计数，清理它
                del self.connections[conn_id]
                logger.info(f"清理未计数的连接 {conn_id}")
            
    def _forward_data(self, source_socket: socket.socket, dest_socket: socket.socket, 
                     conn_id: int, direction: str):
        """转发数据"""
        try:
            while self.running and conn_id in self.connections:
                try:
                    # 接收数据
                    data = source_socket.recv(4096)
                    if not data:
                        break
                    
                    # MTU限制 - 将大数据包分片
                    if self.config.mtu > 0 and len(data) > self.config.mtu:
                        # 分片发送
                        offset = 0
                        while offset < len(data):
                            chunk_size = min(self.config.mtu, len(data) - offset)
                            chunk = data[offset:offset + chunk_size]
                            
                            # 模拟网络延迟
                            if self.config.latency > 0:
                                delay = self.config.latency / 1000.0
                                # 添加抖动
                                if self.config.jitter > 0:
                                    jitter = random.uniform(-self.config.jitter, self.config.jitter) / 1000.0
                                    delay += jitter
                                time.sleep(max(0, delay))
                            
                            # 模拟丢包
                            if random.random() < self.config.packet_loss:
                                self.stats['packets_dropped'] += 1
                                offset += chunk_size
                                continue
                            
                            # 带宽限制
                            if self.config.bandwidth_limit > 0:
                                data_size = len(chunk)
                                min_transfer_time = data_size / self.config.bandwidth_limit
                                time.sleep(min_transfer_time)
                            
                            # 发送数据块
                            dest_socket.send(chunk)
                            
                            # 更新统计
                            if direction == 'client_to_target':
                                self.connections[conn_id]['bytes_sent'] += len(chunk)
                                self.stats['total_bytes_sent'] += len(chunk)
                            else:
                                self.connections[conn_id]['bytes_received'] += len(chunk)
                                self.stats['total_bytes_received'] += len(chunk)
                            
                            offset += chunk_size
                    else:
                        # 数据包小于MTU，正常处理
                        # 模拟网络延迟
                        if self.config.latency > 0:
                            delay = self.config.latency / 1000.0
                            # 添加抖动
                            if self.config.jitter > 0:
                                jitter = random.uniform(-self.config.jitter, self.config.jitter) / 1000.0
                                delay += jitter
                            time.sleep(max(0, delay))
                        
                        # 模拟丢包
                        if random.random() < self.config.packet_loss:
                            self.stats['packets_dropped'] += 1
                            continue
                        
                        # 带宽限制
                        if self.config.bandwidth_limit > 0:
                            data_size = len(data)
                            min_transfer_time = data_size / self.config.bandwidth_limit
                            time.sleep(min_transfer_time)
                        
                        # 发送数据
                        dest_socket.send(data)
                        
                        # 更新统计
                        if direction == 'client_to_target':
                            self.connections[conn_id]['bytes_sent'] += len(data)
                            self.stats['total_bytes_sent'] += len(data)
                        else:
                            self.connections[conn_id]['bytes_received'] += len(data)
                            self.stats['total_bytes_received'] += len(data)
                        
                except socket.timeout:
                    continue
                except Exception as e:
                    logger.debug(f"数据转发错误: {e}")
                    break
                    
        except Exception as e:
            logger.error(f"数据转发线程错误: {e}")
            
    def _start_web_interface(self):
        """启动Web管理界面"""
        app = Flask(__name__)
        
        # HTML模板
        html_template = """
        <!DOCTYPE html>
        <html lang="zh-CN">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>弱网测试代理控制台</title>
            <style>
                body { font-family: Arial, sans-serif; margin: 20px; background: #f5f5f5; }
                .container { max-width: 1200px; margin: 0 auto; background: white; padding: 20px; border-radius: 10px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }
                .header { text-align: center; color: #333; margin-bottom: 30px; }
                .section { margin-bottom: 30px; padding: 20px; border: 1px solid #ddd; border-radius: 5px; }
                .section h3 { margin-top: 0; color: #555; }
                .form-group { margin-bottom: 15px; }
                .form-group label { display: block; margin-bottom: 5px; font-weight: bold; }
                .form-group input, .form-group select { width: 100%; padding: 8px; border: 1px solid #ddd; border-radius: 4px; }
                .btn { background: #007bff; color: white; padding: 10px 20px; border: none; border-radius: 4px; cursor: pointer; margin-right: 10px; }
                .btn:hover { background: #0056b3; }
                .btn-danger { background: #dc3545; }
                .btn-danger:hover { background: #c82333; }
                .btn-success { background: #28a745; }
                .btn-success:hover { background: #218838; }
                .stats { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 15px; }
                .stat-card { background: #f8f9fa; padding: 15px; border-radius: 5px; text-align: center; }
                .stat-value { font-size: 24px; font-weight: bold; color: #007bff; }
                .stat-label { color: #666; margin-top: 5px; }
                .connections { max-height: 300px; overflow-y: auto; }
                .connection-item { padding: 10px; border-bottom: 1px solid #eee; }
                .status-indicator { width: 10px; height: 10px; border-radius: 50%; display: inline-block; margin-right: 10px; }
                .status-active { background: #28a745; }
                .status-inactive { background: #dc3545; }
                .preset-btn { background: #6c757d; color: white; padding: 5px 10px; border: none; border-radius: 3px; cursor: pointer; margin: 2px; font-size: 12px; }
                .preset-btn:hover { background: #5a6268; }
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>🌐 弱网测试代理控制台</h1>
                    <p>支持HTTP/HTTPS代理协议，提供完整的弱网测试功能</p>
                </div>
                
                <div class="section">
                    <h3>📊 实时统计</h3>
                    <div class="stats" id="stats">
                        <div class="stat-card">
                            <div class="stat-value" id="total-connections">0</div>
                            <div class="stat-label">总连接数</div>
                        </div>
                        <div class="stat-card">
                            <div class="stat-value" id="active-connections">0</div>
                            <div class="stat-label">活跃连接</div>
                        </div>
                        <div class="stat-card">
                            <div class="stat-value" id="dropped-connections">0</div>
                            <div class="stat-label">断开连接</div>
                        </div>
                        <div class="stat-card">
                            <div class="stat-value" id="bytes-sent">0</div>
                            <div class="stat-label">发送字节</div>
                        </div>
                        <div class="stat-card">
                            <div class="stat-value" id="bytes-received">0</div>
                            <div class="stat-label">接收字节</div>
                        </div>
                        <div class="stat-card">
                            <div class="stat-value" id="packets-dropped">0</div>
                            <div class="stat-label">丢包数</div>
                        </div>
                        <div class="stat-card">
                            <div class="stat-value" id="network-disabled">0</div>
                            <div class="stat-label">网络禁用次数</div>
                        </div>
                    </div>
                </div>
                
                <div class="section">
                    <h3>⚙️ 网络配置</h3>
                    <div style="margin-bottom: 15px;">
                        <strong>快速预设:</strong>
                        <button class="preset-btn" onclick="applyPreset('excellent')">优秀网络</button>
                        <button class="preset-btn" onclick="applyPreset('good')">良好网络</button>
                        <button class="preset-btn" onclick="applyPreset('fair')">一般网络</button>
                        <button class="preset-btn" onclick="applyPreset('poor')">较差网络</button>
                        <button class="preset-btn" onclick="applyPreset('2g')">2G网络</button>
                        <button class="preset-btn" onclick="applyPreset('3g')">3G网络</button>
                        <button class="preset-btn" onclick="applyPreset('4g')">4G网络</button>
                    </div>
                    <form id="config-form">
                        <div class="form-group">
                            <label for="bandwidth">带宽限制 (KB/s):</label>
                            <input type="number" id="bandwidth" name="bandwidth" value="1024" min="1" max="102400">
                        </div>
                        <div class="form-group">
                            <label for="latency">延迟 (ms):</label>
                            <input type="number" id="latency" name="latency" value="0" min="0" max="5000" step="0.1">
                        </div>
                        <div class="form-group">
                            <label for="jitter">抖动 (ms):</label>
                            <input type="number" id="jitter" name="jitter" value="0" min="0" max="1000" step="0.1">
                        </div>
                        <div class="form-group">
                            <label for="packet-loss">丢包率 (%):</label>
                            <input type="number" id="packet-loss" name="packet_loss" value="0" min="0" max="100" step="0.1">
                        </div>
                        <div class="form-group">
                            <label for="connection-drop">连接断开率 (%):</label>
                            <input type="number" id="connection-drop" name="connection_drop_rate" value="0" min="0" max="100" step="0.1">
                        </div>
                        <div class="form-group">
                            <label for="drop-duration">断开持续时间 (s):</label>
                            <input type="number" id="drop-duration" name="drop_duration" value="1" min="0.1" max="60" step="0.1">
                        </div>
                        <div class="form-group">
                            <label for="mtu">MTU大小 (bytes):</label>
                            <input type="number" id="mtu" name="mtu" value="1500" min="576" max="1500">
                        </div>
                        <button type="submit" class="btn btn-success">应用配置</button>
                        <button type="button" class="btn" onclick="resetConfig()">重置配置</button>
                    </form>
                </div>
                
                <div class="section">
                    <h3>🔧 控制操作</h3>
                    <button class="btn btn-danger" onclick="dropAllConnections()">断开所有连接</button>
                    <button class="btn btn-danger" onclick="disableNetwork()">禁用网络</button>
                    <button class="btn btn-success" onclick="enableNetwork()">恢复网络</button>
                    <button class="btn" onclick="refreshStats()">刷新统计</button>
                    <br><br>
                    <div class="form-group">
                        <label for="disable-duration">网络禁用时长 (秒):</label>
                        <input type="number" id="disable-duration" value="10" min="1" max="3600" style="width: 200px; display: inline-block;">
                    </div>
                    <div class="form-group">
                        <label for="disable-delay">延迟断网时间 (秒):</label>
                        <input type="number" id="disable-delay" value="0" min="0" max="300" step="1" style="width: 200px; display: inline-block;">
                        <small style="display: block; color: #666; margin-top: 5px;">0表示立即断网，大于0表示延迟N秒后断网</small>
                    </div>
                    <div id="countdown-display" style="display: none; background: #fff3cd; border: 1px solid #ffeaa7; padding: 10px; border-radius: 5px; margin-top: 10px;">
                        <strong>⏰ 延迟断网倒计时:</strong> <span id="countdown-timer">0</span> 秒
                    </div>
                </div>
                
                <div class="section">
                    <h3>📋 活跃连接</h3>
                    <div class="connections" id="connections">
                        <p>暂无活跃连接</p>
                    </div>
                </div>
            </div>
            
            <script>
                const presets = {
                    'excellent': { bandwidth: 10000, latency: 10, jitter: 2, packet_loss: 0, connection_drop: 0, mtu: 1500 },
                    'good': { bandwidth: 5000, latency: 50, jitter: 10, packet_loss: 0.1, connection_drop: 0, mtu: 1500 },
                    'fair': { bandwidth: 2000, latency: 100, jitter: 20, packet_loss: 0.5, connection_drop: 0.1, mtu: 1500 },
                    'poor': { bandwidth: 500, latency: 300, jitter: 50, packet_loss: 2, connection_drop: 1, mtu: 1200 },
                    '2g': { bandwidth: 50, latency: 2000, jitter: 500, packet_loss: 3, connection_drop: 2, mtu: 576 },
                    '3g': { bandwidth: 200, latency: 500, jitter: 100, packet_loss: 1, connection_drop: 0.5, mtu: 1000 },
                    '4g': { bandwidth: 2000, latency: 100, jitter: 20, packet_loss: 0.2, connection_drop: 0.1, mtu: 1500 }
                };
                
                function applyPreset(presetName) {
                    const preset = presets[presetName];
                    if (preset) {
                        document.getElementById('bandwidth').value = preset.bandwidth;
                        document.getElementById('latency').value = preset.latency;
                        document.getElementById('jitter').value = preset.jitter;
                        document.getElementById('packet-loss').value = preset.packet_loss;
                        document.getElementById('connection-drop').value = preset.connection_drop;
                        document.getElementById('mtu').value = preset.mtu;
                        document.getElementById('drop-duration').value = 1;
                    }
                }
                
                function updateStats() {
                    fetch('/api/stats')
                        .then(response => response.json())
                        .then(data => {
                            document.getElementById('total-connections').textContent = data.total_connections;
                            document.getElementById('active-connections').textContent = data.active_connections;
                            document.getElementById('dropped-connections').textContent = data.dropped_connections;
                            document.getElementById('bytes-sent').textContent = formatBytes(data.total_bytes_sent);
                            document.getElementById('bytes-received').textContent = formatBytes(data.total_bytes_received);
                            document.getElementById('packets-dropped').textContent = data.packets_dropped;
                            document.getElementById('network-disabled').textContent = data.network_disabled_count || 0;
                        });
                }
                
                function formatBytes(bytes) {
                    if (bytes === 0) return '0 B';
                    const k = 1024;
                    const sizes = ['B', 'KB', 'MB', 'GB'];
                    const i = Math.floor(Math.log(bytes) / Math.log(k));
                    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
                }
                
                function updateConnections() {
                    fetch('/api/connections')
                        .then(response => response.json())
                        .then(data => {
                            const container = document.getElementById('connections');
                            if (data.length === 0) {
                                container.innerHTML = '<p>暂无活跃连接</p>';
                                return;
                            }
                            
                            container.innerHTML = data.map(conn => `
                                <div class="connection-item">
                                    <span class="status-indicator status-active"></span>
                                    <strong>连接 ${conn.id}</strong> - ${conn.client_addr[0]}:${conn.client_addr[1]}
                                    ${conn.target_host ? ` → ${conn.target_host}:${conn.target_port}` : ''}
                                    <br>
                                    <small>运行时间: ${Math.floor(conn.duration)}s | 发送: ${formatBytes(conn.bytes_sent)} | 接收: ${formatBytes(conn.bytes_received)}</small>
                                </div>
                            `).join('');
                        });
                }
                
                function resetConfig() {
                    document.getElementById('bandwidth').value = '1024';
                    document.getElementById('latency').value = '0';
                    document.getElementById('jitter').value = '0';
                    document.getElementById('packet-loss').value = '0';
                    document.getElementById('connection-drop').value = '0';
                    document.getElementById('mtu').value = '1500';
                    document.getElementById('drop-duration').value = '1';
                }
                
                function dropAllConnections() {
                    if (confirm('确定要断开所有连接吗？')) {
                        fetch('/api/drop-all', {method: 'POST'})
                            .then(response => response.json())
                            .then(data => {
                                alert(data.message);
                                updateStats();
                                updateConnections();
                            });
                    }
                }
                
                function disableNetwork() {
                    const duration = document.getElementById('disable-duration').value;
                    const delay = document.getElementById('disable-delay').value;
                    
                    fetch('/api/disable-network', {
                        method: 'POST',
                        headers: {'Content-Type': 'application/json'},
                        body: JSON.stringify({
                            duration: parseFloat(duration),
                            delay: parseFloat(delay)
                        })
                    })
                    .then(response => response.json())
                    .then(data => {
                        updateStats();
                        
                        // 如果有延迟，显示倒计时
                        if (data.delay > 0) {
                            showCountdown(data.delay);
                        }
                    });
                }
                
                function showCountdown(initialDelay) {
                    const countdownDisplay = document.getElementById('countdown-display');
                    const countdownTimer = document.getElementById('countdown-timer');
                    
                    countdownDisplay.style.display = 'block';
                    
                    let remaining = initialDelay;
                    countdownTimer.textContent = Math.ceil(remaining);
                    
                    const countdownInterval = setInterval(() => {
                        remaining -= 0.1;
                        countdownTimer.textContent = Math.ceil(remaining);
                        
                        if (remaining <= 0) {
                            clearInterval(countdownInterval);
                            countdownDisplay.style.display = 'none';
                        }
                    }, 100);
                }
                
                function updateCountdown() {
                    fetch('/api/disable-countdown')
                        .then(response => response.json())
                        .then(data => {
                            if (data.has_delay && data.countdown > 0) {
                                const countdownDisplay = document.getElementById('countdown-display');
                                const countdownTimer = document.getElementById('countdown-timer');
                                
                                countdownDisplay.style.display = 'block';
                                countdownTimer.textContent = Math.ceil(data.countdown);
                            } else {
                                const countdownDisplay = document.getElementById('countdown-display');
                                countdownDisplay.style.display = 'none';
                            }
                        })
                        .catch(error => {
                            console.log('获取倒计时失败:', error);
                        });
                }
                
                function enableNetwork() {
                    fetch('/api/enable-network', {method: 'POST'})
                        .then(response => response.json())
                        .then(data => {
                            alert(data.message);
                            updateStats();
                        });
                }
                
                function refreshStats() {
                    updateStats();
                    updateConnections();
                }
                
                // 表单提交
                document.getElementById('config-form').addEventListener('submit', function(e) {
                    e.preventDefault();
                    const formData = new FormData(this);
                    const config = {};
                    for (let [key, value] of formData.entries()) {
                        if (key === 'bandwidth') {
                            config[key] = parseInt(value) * 1024; // 转换为字节
                        } else if (key === 'packet_loss' || key === 'connection_drop_rate') {
                            config[key] = parseFloat(value) / 100; // 转换为小数
                        } else if (key === 'mtu') {
                            config[key] = parseInt(value); // MTU为整数
                        } else {
                            config[key] = parseFloat(value);
                        }
                    }
                    
                    fetch('/api/config', {
                        method: 'POST',
                        headers: {'Content-Type': 'application/json'},
                        body: JSON.stringify(config)
                    })
                    .then(response => response.json())
                    .then(data => {
                        alert(data.message);
                    });
                });
                
                // 定期更新
                setInterval(updateStats, 2000);
                setInterval(updateConnections, 3000);
                setInterval(updateCountdown, 1000);
                
                // 初始加载
                updateStats();
                updateConnections();
                updateCountdown();
            </script>
        </body>
        </html>
        """
        
        @app.route('/')
        def index():
            return render_template_string(html_template)
            
        @app.route('/api/stats')
        def get_stats():
            # 同步连接计数，确保数据准确
            self.sync_connection_count()
            return jsonify(self.stats)
            
        @app.route('/api/connections')
        def get_connections():
            connections = []
            for conn_id, conn_info in self.connections.items():
                connections.append({
                    'id': conn_id,
                    'client_addr': conn_info['client_addr'],
                    'target_host': conn_info.get('target_host'),
                    'target_port': conn_info.get('target_port'),
                    'duration': time.time() - conn_info['start_time'],
                    'bytes_sent': conn_info['bytes_sent'],
                    'bytes_received': conn_info['bytes_received']
                })
            return jsonify(connections)
            
        @app.route('/api/config', methods=['POST'])
        def update_config():
            try:
                config_data = request.get_json()
                for key, value in config_data.items():
                    if hasattr(self.config, key):
                        setattr(self.config, key, value)
                return jsonify({'message': '配置已更新'})
            except Exception as e:
                return jsonify({'error': str(e)}), 500
                
        @app.route('/api/drop-all', methods=['POST'])
        def drop_all_connections():
            try:
                dropped_count = 0
                for conn_id, conn_info in list(self.connections.items()):
                    try:
                        if conn_info['client_socket']:
                            conn_info['client_socket'].close()
                        if conn_info.get('target_socket'):
                            conn_info['target_socket'].close()
                        dropped_count += 1
                    except:
                        pass
                return jsonify({'message': f'已断开 {dropped_count} 个连接'})
            except Exception as e:
                return jsonify({'error': str(e)}), 500
                
        @app.route('/api/disable-network', methods=['POST'])
        def disable_network():
            try:
                data = request.get_json()
                duration = data.get('duration', 10)
                delay = data.get('delay', 0)
                
                # 记录禁用前的连接数
                connections_before = len(self.connections)
                
                self.disable_network(duration, delay)
                
                if delay > 0:
                    return jsonify({
                        'message': f'网络将在 {delay} 秒后禁用，持续时间: {duration} 秒',
                        'delay': delay,
                        'connections_before': connections_before
                    })
                else:
                    return jsonify({
                        'message': f'网络已禁用 {duration} 秒，断开了 {connections_before} 个连接',
                        'delay': 0,
                        'connections_before': connections_before
                    })
            except Exception as e:
                return jsonify({'error': str(e)}), 500
                
        @app.route('/api/enable-network', methods=['POST'])
        def enable_network():
            try:
                self.network_disabled = False
                self.network_disable_until = 0
                self.network_disable_delay = 0
                self.network_disable_start_time = 0
                return jsonify({'message': '网络已恢复'})
            except Exception as e:
                return jsonify({'error': str(e)}), 500
        
        @app.route('/api/disable-countdown')
        def get_disable_countdown():
            try:
                countdown = self.get_disable_countdown()
                return jsonify({
                    'countdown': countdown,
                    'has_delay': countdown > 0
                })
            except Exception as e:
                return jsonify({'error': str(e)}), 500
        
        try:
            app.run(host='127.0.0.1', port=8889, debug=False)
        except Exception as e:
            logger.error(f"Web界面启动失败: {e}")

def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='弱网测试代理服务器')
    parser.add_argument('--port', type=int, default=8888, help='代理服务器端口 (默认: 8888)')
    parser.add_argument('--bandwidth', type=int, default=1024, help='带宽限制 (KB/s, 默认: 1024)')
    parser.add_argument('--latency', type=float, default=0, help='延迟 (ms, 默认: 0)')
    parser.add_argument('--packet-loss', type=float, default=0, help='丢包率 (%, 默认: 0)')
    parser.add_argument('--connection-drop', type=float, default=0, help='连接断开率 (%, 默认: 0)')
    
    args = parser.parse_args()
    
    # 创建代理服务器
    proxy = WeakNetworkProxy(listen_port=args.port)
    
    # 设置初始配置
    proxy.config.bandwidth_limit = args.bandwidth * 1024
    proxy.config.latency = args.latency
    proxy.config.packet_loss = args.packet_loss / 100.0
    proxy.config.connection_drop_rate = args.connection_drop / 100.0
    
    # 设置信号处理
    def signal_handler(signum, frame):
        logger.info("收到停止信号，正在关闭服务器...")
        proxy.stop()
        sys.exit(0)
    
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    try:
        logger.info("=" * 60)
        logger.info("弱网测试代理服务器")
        logger.info("=" * 60)
        logger.info(f"代理端口: {args.port}")
        logger.info(f"Web管理界面: http://127.0.0.1:8889")
        logger.info("支持HTTP/HTTPS代理协议")
        logger.info("=" * 60)
        
        proxy.start()
    except KeyboardInterrupt:
        logger.info("用户中断，正在关闭服务器...")
        proxy.stop()
    except Exception as e:
        logger.error(f"服务器运行错误: {e}")
        proxy.stop()

if __name__ == '__main__':
    main()
