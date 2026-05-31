"""
检查 CUDA 和 PyTorch 配置
"""

import sys
print("=" * 60)
print("  CUDA and PyTorch Configuration Check")
print("=" * 60)
print()

# 1. Python 信息
print("[1] Python Information")
print(f"    Python version: {sys.version}")
print(f"    Python executable: {sys.executable}")
print()

# 2. PyTorch 信息
try:
    import torch
    print("[2] PyTorch Information")
    print(f"    PyTorch version: {torch.__version__}")
    print(f"    PyTorch path: {torch.__file__}")
    print()
    
    # 3. CUDA 信息
    print("[3] CUDA Information")
    print(f"    CUDA available: {torch.cuda.is_available()}")
    
    if torch.cuda.is_available():
        print(f"    CUDA version: {torch.version.cuda}")
        print(f"    cuDNN version: {torch.backends.cudnn.version()}")
        print(f"    GPU count: {torch.cuda.device_count()}")
        for i in range(torch.cuda.device_count()):
            print(f"    GPU {i}: {torch.cuda.get_device_name(i)}")
            props = torch.cuda.get_device_properties(i)
            print(f"           Memory: {props.total_memory / 1024**3:.2f} GB")
    else:
        print("    CUDA is NOT available")
        print("    Reason: Torch not compiled with CUDA or no GPU detected")
    print()
    
    # 4. 测试 CUDA 操作
    print("[4] Testing CUDA Operations")
    try:
        if torch.cuda.is_available():
            # 尝试创建 CUDA tensor
            x = torch.randn(3, 3).cuda()
            print(f"    OK: Created CUDA tensor on device: {x.device}")
            
            # 尝试简单运算
            y = x + x
            print(f"    OK: CUDA operations working")
        else:
            print("    SKIP: CUDA not available")
    except Exception as e:
        print(f"    ERROR: {e}")
    print()
    
except ImportError as e:
    print(f"ERROR: Failed to import torch: {e}")
    print()

# 5. 检查环境
print("[5] Environment Check")
import os
cuda_path = os.environ.get('CUDA_PATH', 'Not set')
cuda_home = os.environ.get('CUDA_HOME', 'Not set')
print(f"    CUDA_PATH: {cuda_path}")
print(f"    CUDA_HOME: {cuda_home}")
print()

# 6. 建议
print("=" * 60)
print("  Recommendations")
print("=" * 60)

try:
    import torch
    if not torch.cuda.is_available():
        print()
        print("CUDA is not available. Possible solutions:")
        print()
        print("1. Reinstall PyTorch with CUDA support:")
        print("   conda activate qwen3-tts")
        print("   pip uninstall torch torchvision torchaudio -y")
        print("   pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu121")
        print()
        print("2. Or use CPU mode (slower but works):")
        print("   Edit start_webui.bat and add: --device cpu")
        print()
    else:
        print()
        print("CUDA is available and working!")
        print("You can use GPU acceleration.")
        print()
except:
    pass

print("=" * 60)
input("\nPress Enter to exit...")
