# SoX 和 FlashAttention 2 安装指南

## 1. 安装 SoX (简单)

### 方式 A: 使用 Chocolatey (推荐)

1. **安装 Chocolatey** (如果还没有):
   
   以**管理员身份**打开 PowerShell，运行:
   ```powershell
   Set-ExecutionPolicy Bypass -Scope Process -Force
   [System.Net.ServicePointManager]::SecurityProtocol = [System.Net.ServicePointManager]::SecurityProtocol -bor 3072
   iex ((New-Object System.Net.WebClient).DownloadString('https://community.chocolatey.org/install.ps1'))
   ```

2. **安装 SoX**:
   ```powershell
   choco install sox -y
   ```

3. **验证安装**:
   ```powershell
   sox --version
   ```

### 方式 B: 手动下载安装

1. **下载 SoX**:
   - 访问: https://sourceforge.net/projects/sox/files/sox/
   - 下载最新的 Windows 版本 (例如: sox-14.4.2-win32.zip)

2. **解压并配置**:
   ```
   解压到: C:\Program Files\sox
   ```

3. **添加到 PATH**:
   - 右键"此电脑" → "属性" → "高级系统设置"
   - "环境变量" → "系统变量" → "Path" → "编辑"
   - 添加: `C:\Program Files\sox`
   - 点击"确定"

4. **重启命令行**并验证:
   ```powershell
   sox --version
   ```

---

## 2. 安装 FlashAttention 2 (复杂)

### ⚠️ 前置要求

FlashAttention 2 需要从源码编译，要求：

1. **Visual Studio 2019 或 2022** (包含 C++ 工具)
2. **CUDA Toolkit** (11.8 或 12.x)
3. **足够的内存** (建议 16GB+)
4. **耐心** (编译需要 30-60 分钟)

### 步骤 1: 安装 Visual Studio

1. **下载 Visual Studio Community** (免费):
   - https://visualstudio.microsoft.com/downloads/

2. **安装时选择**:
   - ✅ "使用 C++ 的桌面开发"
   - ✅ "Windows 10 SDK"
   - ✅ "MSVC v142 或 v143"

3. **安装大小**: 约 7-10 GB

### 步骤 2: 安装 CUDA Toolkit

1. **检查 CUDA 版本**:
   ```powershell
   nvidia-smi
   ```
   查看 "CUDA Version"

2. **下载对应版本的 CUDA Toolkit**:
   - CUDA 11.8: https://developer.nvidia.com/cuda-11-8-0-download-archive
   - CUDA 12.x: https://developer.nvidia.com/cuda-downloads

3. **安装 CUDA Toolkit**
   - 选择"自定义安装"
   - 确保勾选 "CUDA" 和 "Visual Studio Integration"

### 步骤 3: 安装 FlashAttention 2

1. **打开 Anaconda Prompt** (以管理员身份)

2. **激活环境**:
   ```powershell
   conda activate qwen3-tts
   ```

3. **设置编译环境变量**:
   ```powershell
   set MAX_JOBS=4
   set TORCH_CUDA_ARCH_LIST="7.5;8.0;8.6;8.9;9.0"
   ```

4. **开始安装** (需要 30-60 分钟):
   ```powershell
   pip install flash-attn --no-build-isolation
   ```

5. **验证安装**:
   ```powershell
   python -c "import flash_attn; print('FlashAttention 2 installed successfully!')"
   ```

---

## 3. 快速安装脚本

我已经为你创建了自动化脚本:

### 安装 SoX (使用 Chocolatey)
```
以管理员身份运行: install_sox.bat
```

### 安装 FlashAttention 2
```
以管理员身份运行: install_flashattn.bat
```

---

## 4. 我的建议

### 关于 SoX
✅ **建议安装** - 简单快速，可以消除警告

### 关于 FlashAttention 2
⚠️ **不建议安装** - 原因:

1. **安装复杂**: 需要 Visual Studio + CUDA Toolkit (10+ GB)
2. **耗时长**: 编译需要 30-60 分钟
3. **可能失败**: 编译环境配置复杂，容易出错
4. **收益有限**: 
   - 仅减少 30-40% 显存占用
   - 速度提升 10-20%
   - 如果你的 GPU 显存足够 (12GB+)，完全不需要

### 推荐方案

1. **只安装 SoX** - 消除警告，简单快速
2. **不安装 FlashAttention 2** - 使用默认模式完全够用
3. **如果显存不足** - 使用 0.6B 小模型，而不是安装 FlashAttention 2

---

## 5. 验证安装

安装完成后，运行:
```
双击: diagnose.bat
```

会显示:
- ✅ SoX 是否安装
- ✅ CUDA 版本
- ✅ GPU 信息
- ✅ FlashAttention 2 状态

---

**你想怎么做？**

1. **只安装 SoX** (推荐) - 5 分钟
2. **安装 SoX + FlashAttention 2** - 1-2 小时
3. **都不安装** - 直接使用，忽略警告

请告诉我你的选择！
