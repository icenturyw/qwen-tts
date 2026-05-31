# PyTorch CUDA 问题解决方案

## 问题分析

**错误**: `AssertionError: Torch not compiled with CUDA enabled`

**原因**: 当前安装的 PyTorch 是 CPU 版本，或者 CUDA 版本不匹配

**你的 CUDA 版本**: 13.1

---

## 🎯 解决方案（两个选择）

### 方案 1: 重新安装 PyTorch (推荐，支持 GPU)

**优点**:
- ✅ 可以使用 GPU 加速
- ✅ 速度快 (1-2 秒生成)
- ✅ 显存占用合理

**操作步骤**:

#### 步骤 1: 运行重装脚本
```
双击运行: reinstall_pytorch.bat
```

或手动执行:
```powershell
conda activate qwen3-tts
pip uninstall torch torchvision torchaudio -y
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu121
```

#### 步骤 2: 验证安装
```powershell
conda activate qwen3-tts
python -c "import torch; print('CUDA available:', torch.cuda.is_available())"
```

应该显示: `CUDA available: True`

#### 步骤 3: 启动 Web UI
```
运行: start_webui.bat
选择模型: 1 (CustomVoice 1.7B)
选择设备: 1 (GPU)
```

---

### 方案 2: 使用 CPU 模式 (最简单，立即可用)

**优点**:
- ✅ 不需要重装
- ✅ 100% 稳定
- ✅ 立即可用

**缺点**:
- ⚠️ 速度较慢 (5-15 秒生成)

**操作**:
```
运行: start_webui.bat
选择模型: 2 (CustomVoice 0.6B - 小模型更快)
选择设备: 2 (CPU)
```

---

## 📊 方案对比

| 特性 | 方案 1 (GPU) | 方案 2 (CPU) |
|------|-------------|-------------|
| **安装时间** | 5-10 分钟 | 0 分钟 |
| **生成速度** | 1-2 秒 | 5-15 秒 |
| **稳定性** | 高 | 非常高 |
| **推荐度** | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐ |

---

## 💡 我的建议

### 如果你想要最佳性能
→ **方案 1**: 重新安装 PyTorch，使用 GPU

### 如果你想立即开始使用
→ **方案 2**: 使用 CPU 模式

---

## 🔧 方案 1 详细步骤

### 1. 重新安装 PyTorch

**自动安装** (推荐):
```
双击运行: reinstall_pytorch.bat
等待 5-10 分钟
```

**手动安装**:
```powershell
# 1. 激活环境
conda activate qwen3-tts

# 2. 卸载旧版本
pip uninstall torch torchvision torchaudio -y

# 3. 安装 CUDA 12.1 版本 (兼容 CUDA 13.1)
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu121

# 4. 验证
python -c "import torch; print('CUDA:', torch.cuda.is_available())"
```

### 2. 验证 CUDA

运行检查脚本:
```powershell
conda activate qwen3-tts
python check_cuda.py
```

应该看到:
```
CUDA available: True
CUDA version: 12.1
GPU 0: [你的 GPU 名称]
```

### 3. 启动 Web UI

```
运行: start_webui.bat
选择: 1 (CustomVoice 1.7B)
选择: 1 (GPU)
```

---

## 🚀 方案 2 详细步骤

### 1. 直接启动

```
运行: start_webui.bat
选择: 2 (CustomVoice 0.6B)
选择: 2 (CPU)
```

### 2. 等待下载

首次启动会下载约 1.2 GB 模型

### 3. 访问 Web UI

浏览器打开: http://localhost:8000

---

## ❓ 常见问题

### Q1: 重装 PyTorch 后仍然报错？
**A**: 
1. 确认 CUDA 版本: `nvidia-smi`
2. 尝试其他 CUDA 版本:
   - CUDA 11.8: `--index-url https://download.pytorch.org/whl/cu118`
   - CUDA 12.4: `--index-url https://download.pytorch.org/whl/cu124`

### Q2: 下载 PyTorch 很慢？
**A**: 
1. 使用国内镜像 (如果有)
2. 或耐心等待
3. 或使用 CPU 模式

### Q3: CPU 模式太慢？
**A**: 
1. 使用 0.6B 小模型
2. 生成较短的文本
3. 或重装 PyTorch 使用 GPU

### Q4: 显存不足？
**A**: 
1. 使用 0.6B 模型
2. 关闭其他占用显存的程序
3. 或使用 CPU 模式

---

## 📝 推荐流程

### 对于大多数用户

1. **先尝试重装 PyTorch** (方案 1)
   ```
   运行: reinstall_pytorch.bat
   ```

2. **如果重装成功**
   ```
   使用 GPU 模式，享受快速生成
   ```

3. **如果重装失败或太慢**
   ```
   使用 CPU 模式，虽慢但稳定
   ```

---

## 🎯 现在开始

### 选择 A: 重装 PyTorch (推荐)
```
1. 运行: reinstall_pytorch.bat
2. 等待 5-10 分钟
3. 运行: start_webui.bat
4. 选择 GPU 模式
```

### 选择 B: 直接使用 CPU
```
1. 运行: start_webui.bat
2. 选择 CPU 模式
3. 立即开始使用
```

---

**建议**: 先尝试**选择 A**，如果遇到问题再用**选择 B**！
