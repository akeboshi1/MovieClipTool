#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
UI素材生成器
生成8x8像素的PNG图片，边缘2像素白边，中间透明
"""

from PIL import Image, ImageDraw
import os

def create_8x8_white_border():
    """创建8x8像素的白色边框素材"""
    
    # 创建8x8的透明画布
    img = Image.new('RGBA', (8, 8), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    
    # 绘制2像素的白色边框
    # 上边框
    draw.rectangle([0, 0, 7, 1], fill=(255, 255, 255, 255))
    # 下边框
    draw.rectangle([0, 6, 7, 7], fill=(255, 255, 255, 255))
    # 左边框
    draw.rectangle([0, 0, 1, 7], fill=(255, 255, 255, 255))
    # 右边框
    draw.rectangle([6, 0, 7, 7], fill=(255, 255, 255, 255))
    
    return img

def create_8x8_corner_white():
    """创建8x8像素的白色四角素材"""
    
    img = Image.new('RGBA', (8, 8), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    
    # 四个角的2x2白色方块
    # 左上角
    draw.rectangle([0, 0, 1, 1], fill=(255, 255, 255, 255))
    # 右上角
    draw.rectangle([6, 0, 7, 1], fill=(255, 255, 255, 255))
    # 左下角
    draw.rectangle([0, 6, 1, 7], fill=(255, 255, 255, 255))
    # 右下角
    draw.rectangle([6, 6, 7, 7], fill=(255, 255, 255, 255))
    
    return img

def create_8x8_white_dot():
    """创建8x8像素的白色圆点素材"""
    
    img = Image.new('RGBA', (8, 8), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    
    # 中心绘制2x2的白色圆点
    draw.ellipse([3, 3, 4, 4], fill=(255, 255, 255, 255))
    
    return img

def create_8x8_white_cross():
    """创建8x8像素的白色十字素材"""
    
    img = Image.new('RGBA', (8, 8), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    
    # 垂直十字
    draw.rectangle([3, 0, 4, 7], fill=(255, 255, 255, 255))
    # 水平十字
    draw.rectangle([0, 3, 7, 4], fill=(255, 255, 255, 255))
    
    return img

def create_8x8_white_frame():
    """创建8x8像素的白色框架素材（1像素边框）"""
    
    img = Image.new('RGBA', (8, 8), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    
    # 1像素边框
    # 上边框
    draw.rectangle([0, 0, 7, 0], fill=(255, 255, 255, 255))
    # 下边框
    draw.rectangle([0, 7, 7, 7], fill=(255, 255, 255, 255))
    # 左边框
    draw.rectangle([0, 0, 0, 7], fill=(255, 255, 255, 255))
    # 右边框
    draw.rectangle([7, 0, 7, 7], fill=(255, 255, 255, 255))
    
    return img

def create_8x8_white_diagonal():
    """创建8x8像素的白色对角线素材"""
    
    img = Image.new('RGBA', (8, 8), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    
    # 对角线
    for i in range(8):
        draw.point([i, i], fill=(255, 255, 255, 255))
    
    return img

def create_8x8_white_grid():
    """创建8x8像素的白色网格素材"""
    
    img = Image.new('RGBA', (8, 8), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    
    # 网格线
    for i in range(0, 8, 2):
        # 垂直线
        draw.rectangle([i, 0, i, 7], fill=(255, 255, 255, 255))
        # 水平线
        draw.rectangle([0, i, 7, i], fill=(255, 255, 255, 255))
    
    return img

def main():
    """生成各种8x8像素UI素材"""
    
    print("🎨 开始生成8x8像素UI素材...")
    
    # 创建输出目录
    output_dir = "ui_assets_8x8"
    os.makedirs(output_dir, exist_ok=True)
    
    # 定义素材类型和对应的生成函数
    assets = [
        ("white_border", create_8x8_white_border, "白色边框（2像素）"),
        ("white_corners", create_8x8_corner_white, "白色四角"),
        ("white_dot", create_8x8_white_dot, "白色圆点"),
        ("white_cross", create_8x8_white_cross, "白色十字"),
        ("white_frame", create_8x8_white_frame, "白色框架（1像素）"),
        ("white_diagonal", create_8x8_white_diagonal, "白色对角线"),
        ("white_grid", create_8x8_white_grid, "白色网格")
    ]
    
    # 生成各种素材
    for name, func, description in assets:
        print(f"📱 生成 {description}...")
        img = func()
        
        # 保存文件
        filename = f"{name}_8x8.png"
        filepath = os.path.join(output_dir, filename)
        img.save(filepath, "PNG")
        
        print(f"✅ 已保存: {filepath}")
    
    print(f"\n🎉 所有8x8像素UI素材已生成完成！")
    print(f"📁 输出目录: {output_dir}")
    print(f"📊 共生成 {len(assets)} 个文件")
    print(f"📏 尺寸: 8x8 像素")
    print(f"🎨 特点: 白色元素 + 透明背景")
    print(f"💾 格式: PNG")

if __name__ == "__main__":
    main()
