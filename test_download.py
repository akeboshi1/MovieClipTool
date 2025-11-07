#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试下载压力测试脚本
- 从 dir_list.txt 读取文件相对路径
- 随机选取 concurrent_downloads 个文件
- 使用远程根URL拼接并发下载
- 打印随机选择列表与统计
"""

import subprocess
import sys
import time
import threading
import random
from pathlib import Path
import urllib.request
import urllib.error


def read_dir_list(list_file: Path) -> list:
    paths = []
    with list_file.open('r', encoding='utf-8') as f:
        for line in f:
            line = line.rstrip('\n')
            if not line or line.startswith('#'):
                continue
            # 形如: <rel>\t<size>\t<mtime>
            parts = line.split('\t')
            if not parts:
                continue
            rel_path = parts[0]
            # 仅保留文件路径列
            if rel_path:
                paths.append(rel_path)
    return paths


def download_one(url: str, save_dir: Path, idx: int, stats: dict, lock: threading.Lock) -> None:
    start = time.time()
    try:
        req = urllib.request.Request(url)
        req.add_header('User-Agent', 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36')
        with urllib.request.urlopen(req, timeout=300) as resp:
            if resp.status == 200:
                # 生成文件名，避免重名: idx_最后一段
                name = f"{idx}_" + Path(resp.url).name
                save_dir.mkdir(parents=True, exist_ok=True)
                out_path = save_dir / name
                total = 0
                with out_path.open('wb') as wf:
                    while True:
                        chunk = resp.read(8192)
                        if not chunk:
                            break
                        wf.write(chunk)
                        total += len(chunk)
                cost = time.time() - start
                with lock:
                    stats['ok'] += 1
                    stats['bytes'] += total
                    stats['times'].append(cost)
                print(f"OK [{idx}] {name} {total}字节 {cost:.2f}s")
            else:
                with lock:
                    stats['fail'] += 1
                print(f"FAIL [{idx}] HTTP {resp.status} -> {url}")
    except Exception as e:
        with lock:
            stats['fail'] += 1
        print(f"FAIL [{idx}] 异常: {e} -> {url}")


def test_download_stress():
    """测试下载压力测试脚本"""
    # 配置参数
    dir_list_path = Path('dir_list.txt')
    remote_root = 'https://kele.paipai.xinjiaxianglao.com/develop/guessingGame_0013/'  # 远程根URL
    concurrent_downloads = 2000  # 并发数量
    save_dir = Path('test_random_downloads')

    if not dir_list_path.exists():
        print(f"错误: 未找到 {dir_list_path}")
        sys.exit(1)

    all_paths = read_dir_list(dir_list_path)
    if not all_paths:
        print("错误: 列表为空，无法测试")
        sys.exit(1)

    # 随机选取 N 个（若不足则取全部）
    n = min(concurrent_downloads, len(all_paths))
    selected = random.sample(all_paths, n)

    # 打印随机选择结果（前后各显示若干，避免输出过长，这里全部打印按需求）
    print("=" * 60)
    print("开始下载压力测试（随机文件列表）")
    print("=" * 60)
    print(f"远程根URL: {remote_root}")
    print(f"并发数量: {n}")
    print("随机选择的文件相对路径如下：")
    for i, p in enumerate(selected, 1):
        print(f"  {i:03d}. {p}")
    print("=" * 60)

    # 并发下载
    threads = []
    stats = {'ok': 0, 'fail': 0, 'bytes': 0, 'times': []}
    lock = threading.Lock()
    start_all = time.time()

    for idx, rel in enumerate(selected, 1):
        full_url = remote_root + rel
        t = threading.Thread(target=download_one, args=(full_url, save_dir, idx, stats, lock))
        threads.append(t)

    for t in threads:
        t.start()
    for t in threads:
        t.join()

    total_time = time.time() - start_all

    # 统计输出
    print("\n" + "=" * 60)
    print("测试完成")
    print(f"成功: {stats['ok']}  失败: {stats['fail']}  总数: {n}")
    print(f"总字节数: {stats['bytes']:,}")
    print(f"总测试时间: {total_time:.2f} 秒")
    if stats['times']:
        avg_time = sum(stats['times']) / len(stats['times'])
        print(f"平均单文件耗时: {avg_time:.2f} 秒")
        mb = stats['bytes'] / (1024 * 1024)
        tput = mb / total_time if total_time > 0 else 0
        print(f"平均吞吐量: {tput:.2f} MB/s")
    print("=" * 60)


if __name__ == "__main__":
    test_download_stress()
