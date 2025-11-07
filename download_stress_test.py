#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
资源下载压力测试脚本
支持并发下载，用于测试服务器下载性能

使用方法:
python download_stress_test.py <下载地址> <并发数量>

示例:
python download_stress_test.py https://example.com/file.zip 10
"""

import threading
import urllib.request
import urllib.error
import argparse
import time
import os
import sys
from pathlib import Path
from urllib.parse import urlparse
import statistics


class DownloadStressTest:
    def __init__(self, url, concurrent_downloads, output_dir="downloads"):
        self.url = url
        self.concurrent_downloads = concurrent_downloads
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
        
        # 统计信息
        self.download_stats = {
            'total_downloads': 0,
            'successful_downloads': 0,
            'failed_downloads': 0,
            'total_bytes': 0,
            'download_times': [],
            'start_time': None,
            'end_time': None
        }
        
        # 线程锁
        self.stats_lock = threading.Lock()
        
        # 从URL获取文件名
        parsed_url = urlparse(url)
        self.filename = os.path.basename(parsed_url.path) or "downloaded_file"
        
    def download_file(self, download_id):
        """下载单个文件"""
        start_time = time.time()
        file_path = self.output_dir / f"{download_id}_{self.filename}"
        
        try:
            # 创建请求
            req = urllib.request.Request(self.url)
            req.add_header('User-Agent', 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36')
            
            with urllib.request.urlopen(req, timeout=300) as response:
                if response.status == 200:
                    downloaded_bytes = 0
                    with open(file_path, 'wb') as f:
                        while True:
                            chunk = response.read(8192)
                            if not chunk:
                                break
                            f.write(chunk)
                            downloaded_bytes += len(chunk)
                    
                    download_time = time.time() - start_time
                    
                    # 线程安全地更新统计信息
                    with self.stats_lock:
                        self.download_stats['download_times'].append(download_time)
                        self.download_stats['total_bytes'] += downloaded_bytes
                        self.download_stats['successful_downloads'] += 1
                    
                    print(f"✓ 下载 {download_id} 完成: {downloaded_bytes} 字节, 耗时: {download_time:.2f}秒")
                    return True
                else:
                    print(f"✗ 下载 {download_id} 失败: HTTP {response.status}")
                    with self.stats_lock:
                        self.download_stats['failed_downloads'] += 1
                    return False
                    
        except Exception as e:
            print(f"✗ 下载 {download_id} 异常: {str(e)}")
            with self.stats_lock:
                self.download_stats['failed_downloads'] += 1
            return False
    
    def run_stress_test(self):
        """运行压力测试"""
        print(f"开始压力测试...")
        print(f"下载地址: {self.url}")
        print(f"并发数量: {self.concurrent_downloads}")
        print(f"输出目录: {self.output_dir}")
        print("-" * 50)
        
        self.download_stats['start_time'] = time.time()
        
        # 创建线程池
        threads = []
        for i in range(self.concurrent_downloads):
            thread = threading.Thread(target=self.download_file, args=(i + 1,))
            threads.append(thread)
            self.download_stats['total_downloads'] += 1
        
        # 启动所有线程
        for thread in threads:
            thread.start()
        
        # 等待所有线程完成
        for thread in threads:
            thread.join()
        
        self.download_stats['end_time'] = time.time()
        
        # 打印统计结果
        self.print_statistics()
    
    def print_statistics(self):
        """打印统计信息"""
        total_time = self.download_stats['end_time'] - self.download_stats['start_time']
        
        print("\n" + "=" * 60)
        print("压力测试结果统计")
        print("=" * 60)
        print(f"总下载数量: {self.download_stats['total_downloads']}")
        print(f"成功下载: {self.download_stats['successful_downloads']}")
        print(f"失败下载: {self.download_stats['failed_downloads']}")
        print(f"成功率: {(self.download_stats['successful_downloads'] / self.download_stats['total_downloads'] * 100):.1f}%")
        print(f"总下载字节数: {self.download_stats['total_bytes']:,} 字节")
        print(f"总测试时间: {total_time:.2f} 秒")
        
        if self.download_stats['download_times']:
            avg_time = statistics.mean(self.download_stats['download_times'])
            min_time = min(self.download_stats['download_times'])
            max_time = max(self.download_stats['download_times'])
            median_time = statistics.median(self.download_stats['download_times'])
            
            print(f"平均下载时间: {avg_time:.2f} 秒")
            print(f"最快下载时间: {min_time:.2f} 秒")
            print(f"最慢下载时间: {max_time:.2f} 秒")
            print(f"中位数下载时间: {median_time:.2f} 秒")
            
            # 计算吞吐量
            total_mb = self.download_stats['total_bytes'] / (1024 * 1024)
            throughput = total_mb / total_time if total_time > 0 else 0
            print(f"平均吞吐量: {throughput:.2f} MB/s")
        
        print("=" * 60)


def main():
    parser = argparse.ArgumentParser(
        description="资源下载压力测试工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例:
  python download_stress_test.py https://example.com/file.zip 5
  python download_stress_test.py https://example.com/largefile.iso 20
        """
    )
    
    parser.add_argument('url', help='要下载的资源URL地址')
    parser.add_argument('concurrent', type=int, help='并发下载数量')
    parser.add_argument('--output', '-o', default='downloads', 
                       help='下载文件保存目录 (默认: downloads)')
    
    args = parser.parse_args()
    
    # 验证参数
    if args.concurrent <= 0:
        print("错误: 并发数量必须大于0")
        sys.exit(1)
    
    if args.concurrent > 100:
        print("警告: 并发数量过大可能导致服务器压力过大，建议不超过100")
        response = input("是否继续? (y/N): ")
        if response.lower() != 'y':
            sys.exit(0)
    
    # 运行压力测试
    try:
        test = DownloadStressTest(args.url, args.concurrent, args.output)
        test.run_stress_test()
    except KeyboardInterrupt:
        print("\n用户中断测试")
    except Exception as e:
        print(f"测试过程中发生错误: {str(e)}")
        sys.exit(1)


if __name__ == "__main__":
    main()
