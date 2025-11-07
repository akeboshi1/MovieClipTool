import os
import urllib.request
import time

def download_file(url, filename):
    """下载文件并显示进度"""
    print(f"开始下载 {filename}...")
    try:
        urllib.request.urlretrieve(url, filename)
        print(f"{filename} 下载完成！")
    except Exception as e:
        print(f"下载 {filename} 时出错: {str(e)}")

def main():
    # 创建lib目录
    if not os.path.exists('lib'):
        os.makedirs('lib')
    
    # 要下载的文件列表
    files = {
        'ffmpeg.min.js': 'https://cdn.jsdelivr.net/npm/@ffmpeg/ffmpeg@0.12.7/dist/ffmpeg.min.js',
        'ffmpeg-core.js': 'https://cdn.jsdelivr.net/npm/@ffmpeg/core@0.12.4/dist/ffmpeg-core.js',
        'ffmpeg-core.wasm': 'https://cdn.jsdelivr.net/npm/@ffmpeg/core@0.12.4/dist/ffmpeg-core.wasm'
    }
    
    print("开始下载 FFmpeg.wasm 文件...")
    
    # 下载每个文件
    for filename, url in files.items():
        filepath = os.path.join('lib', filename)
        download_file(url, filepath)
        # 添加短暂延迟，避免请求过快
        time.sleep(1)
    
    print("\n所有文件下载完成！")

if __name__ == '__main__':
    main() 