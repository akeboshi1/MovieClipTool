#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
简化版8x8像素UI素材生成器
专门生成边缘2像素白边，中间透明的PNG图片
"""

from PIL import Image, ImageDraw
import os

def create_8x8_white_border_2px():
    """创建8x8像素的2像素白边素材"""
    
    # 创建8x8的透明画布
    img = Image.new('RGBA', (8, 8), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    
    # 绘制2像素的白色边框
    # 上边框 (0,0) 到 (7,1)
    draw.rectangle([0, 0, 7, 1], fill=(255, 255, 255, 255))
    # 下边框 (0,6) 到 (7,7)
    draw.rectangle([0, 6, 7, 7], fill=(255, 255, 255, 255))
    # 左边框 (0,0) 到 (1,7)
    draw.rectangle([0, 0, 1, 7], fill=(255, 255, 255, 255))
    # 右边框 (6,0) 到 (7,7)
    draw.rectangle([6, 0, 7, 7], fill=(255, 255, 255, 255))
    
    return img

def main():
    """生成8x8像素的2像素白边素材"""
    
    print("🎨 生成8x8像素UI素材...")
    print("📏 尺寸: 8x8 像素")
    print("🎨 边缘: 2像素白色边框")
    print("🔍 中间: 透明")
    
    # 创建输出目录
    os.makedirs("ui_8x8", exist_ok=True)
    
    # 生成素材
    img = create_8x8_white_border_2px()
    
    # 保存文件
    output_path = "ui_8x8/white_border_2px_8x8.png"
    img.save(output_path, "PNG")
    
    print(f"✅ 已生成: {output_path}")
    print(f"💾 格式: PNG (支持透明背景)")
    print(f"🎯 用途: UI边框、装饰元素")

if __name__ == "__main__":
    main()
