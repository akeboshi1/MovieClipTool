# Stable Diffusion 本地部署方案

## 环境要求
- Python 3.10+
- CUDA 11.8+ (NVIDIA GPU)
- 至少8GB显存
- 至少16GB系统内存
- 至少50GB硬盘空间

## 部署步骤

### 1. 安装Python环境
```bash
# 安装Python 3.10
conda create -n sd python=3.10
conda activate sd
```

### 2. 安装CUDA和cuDNN
1. 下载并安装NVIDIA驱动
2. 安装CUDA 11.8
3. 安装对应版本的cuDNN

### 3. 克隆Stable Diffusion WebUI
```bash
git clone https://github.com/AUTOMATIC1111/stable-diffusion-webui.git
cd stable-diffusion-webui
```

### 4. 下载模型
1. 基础模型：
   - Stable Diffusion 1.5
   - Stable Diffusion 2.1
   - SDXL 1.0

2. 模型存放位置：
```
stable-diffusion-webui/
└── models/
    ├── Stable-diffusion/    # 基础模型
    ├── Lora/                # Lora模型
    ├── VAE/                 # VAE模型
    └── ControlNet/          # ControlNet模型
```

### 5. 安装依赖
```bash
# 安装PyTorch
pip3 install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118

# 安装其他依赖
pip install -r requirements.txt
```

### 6. 启动配置
创建`webui-user.bat`（Windows）或`webui-user.sh`（Linux/Mac）：

Windows配置：
```batch
@echo off
set PYTHON=
set GIT=
set VENV_DIR=
set COMMANDLINE_ARGS=--xformers --medvram --opt-split-attention
call webui.bat
```

Linux/Mac配置：
```bash
#!/bin/bash
export PYTHON=
export GIT=
export VENV_DIR=
export COMMANDLINE_ARGS="--xformers --medvram --opt-split-attention"
./webui.sh
```

### 7. 启动服务
```bash
# Windows
webui-user.bat

# Linux/Mac
./webui-user.sh
```

## 优化配置

### 1. 显存优化
- 使用`--medvram`参数
- 使用`--lowvram`参数（4GB显存）
- 使用`--opt-split-attention`参数
- 使用xformers优化

### 2. 性能优化
- 启用半精度计算
- 使用VAE缓存
- 优化批处理大小

### 3. 常用参数说明
```
--xformers                # 启用xformers优化
--medvram                 # 中等显存优化
--lowvram                 # 低显存优化
--opt-split-attention     # 优化注意力机制
--no-half                 # 禁用半精度
--precision full          # 使用全精度
--no-half-vae            # VAE使用全精度
```

## 模型管理

### 1. 基础模型
- Stable Diffusion 1.5
- Stable Diffusion 2.1
- SDXL 1.0

### 2. 常用插件
- ControlNet
- Lora
- VAE
- Textual Inversion

### 3. 模型下载地址
- Hugging Face
- Civitai
- 官方GitHub

## 使用技巧

### 1. 提示词编写
- 使用英文提示词
- 使用权重调整
- 使用负面提示词

### 2. 参数调整
- 采样步数：20-50
- 采样方法：Euler a, DPM++ 2M
- CFG Scale：7-11
- 图片尺寸：512x512, 768x768

### 3. 常见问题解决
- 显存不足
- 生成速度慢
- 图片质量差
- 模型加载失败

## 安全注意事项
1. 定期备份模型
2. 注意显存使用
3. 避免过度使用
4. 遵守使用协议

## 更新维护
1. 定期更新WebUI
2. 更新模型版本
3. 清理缓存文件
4. 检查依赖更新

## 推荐配置
- CPU: Intel i7/i9 或 AMD Ryzen 7/9
- GPU: NVIDIA RTX 3060 12GB+
- RAM: 32GB+
- 存储: NVMe SSD 1TB+

## 故障排除
1. 检查CUDA版本
2. 验证Python环境
3. 检查模型完整性
4. 查看错误日志

## 资源链接
- [官方文档](https://github.com/AUTOMATIC1111/stable-diffusion-webui)
- [模型下载](https://huggingface.co/models)
- [社区论坛](https://github.com/AUTOMATIC1111/stable-diffusion-webui/discussions)
- [教程资源](https://github.com/AUTOMATIC1111/stable-diffusion-webui/wiki) 