#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
扫描指定目录，生成文件目录列表文件
输出格式包含：相对路径、文件大小、最后修改时间（ISO8601）

用法：
  python scan_dir_list.py <目录路径> [--output 输出文件]

示例：
  python scan_dir_list.py guseeingGame_0013 --output dir_list.txt
"""

import os
import sys
import argparse
from pathlib import Path
from datetime import datetime


def format_iso8601(ts: float) -> str:
    return datetime.fromtimestamp(ts).isoformat(timespec='seconds')


def scan_directory(root_dir: Path) -> list:
    """递归扫描目录，返回文件信息列表。

    每项是 (relative_path, size_bytes, mtime_iso8601)
    """
    entries = []
    for dirpath, dirnames, filenames in os.walk(root_dir):
        dirpath_path = Path(dirpath)
        for name in filenames:
            file_path = dirpath_path / name
            try:
                stat = file_path.stat()
                rel_path = file_path.relative_to(root_dir).as_posix()
                entries.append((rel_path, stat.st_size, format_iso8601(stat.st_mtime)))
            except FileNotFoundError:
                # 文件可能在扫描过程中被移动/删除，忽略
                continue
    # 按相对路径排序，保证稳定输出
    entries.sort(key=lambda x: x[0])
    return entries


def write_list_file(entries: list, output_file: Path, root_dir: Path) -> None:
    """写出目录列表文件。

    文件头包含根路径与总数；每行格式：<相对路径>\t<size_bytes>\t<mtime_iso8601>
    """
    output_file.parent.mkdir(parents=True, exist_ok=True)
    with output_file.open('w', encoding='utf-8') as f:
        f.write(f"# root={root_dir.as_posix()}\n")
        f.write(f"# count={len(entries)}\n")
        for rel_path, size_bytes, mtime_iso in entries:
            f.write(f"{rel_path}\t{size_bytes}\t{mtime_iso}\n")


def main() -> None:
    parser = argparse.ArgumentParser(description='扫描目录并生成文件目录列表文件')
    parser.add_argument('directory', help='要扫描的根目录路径')
    parser.add_argument('--output', '-o', default='dir_list.txt', help='输出文件路径，默认 dir_list.txt')
    args = parser.parse_args()

    root_dir = Path(args.directory).resolve()
    if not root_dir.exists() or not root_dir.is_dir():
        print(f"错误：目录不存在或不是目录：{root_dir}")
        sys.exit(1)

    entries = scan_directory(root_dir)
    output_path = Path(args.output).resolve()
    write_list_file(entries, output_path, root_dir)

    print(f"已生成：{output_path}")
    print(f"根目录：{root_dir}")
    print(f"文件数：{len(entries)}")


if __name__ == '__main__':
    main()
