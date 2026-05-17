<p align="center">
  <img src="logo.png" alt="Rembg Logo" width="600" />
</p>

<div align="center">
  <p align="center">Rembg 是一款图片背景去除工具，支持图形界面（GUI）、命令行（CLI）、Python 库、HTTP 服务器和 Docker 容器等多种使用方式。</p>
  <p align="center">本项目 GUI 版本 fork 自 <a href="https://github.com/danielgatis/rembg"><b>danielgatis/rembg</b></a>，在原版基础上新增了图形界面及 Windows 安装包。</p>
  <div style="display: flex; flex-direction: row; justify-content: center; gap: 8px; flex-wrap: wrap; margin-top: 8px;">
    <a href="https://img.shields.io/badge/License-MIT-blue.svg"><img src="https://img.shields.io/badge/License-MIT-blue.svg" alt="License" /></a>
    <a href="https://huggingface.co/spaces/KenjieDec/RemBG"><img src="https://img.shields.io/badge/🤗%20Hugging%20Face-Spaces-blue" alt="Hugging Face Spaces" /></a>
    <a href="https://bgremoval.streamlit.app/"><img src="https://img.shields.io/badge/🎈%20Streamlit%20Community-Cloud-blue" alt="Streamlit App" /></a>
    <a href="https://colab.research.google.com/github/danielgatis/rembg/blob/main/rembg.ipynb"><img src="https://colab.research.google.com/assets/colab-badge.svg" alt="Open in Colab" /></a>
  </div>
</div>

<br/>

## 图形界面（GUI）— 推荐小白用户使用

无需命令行，双击即用。

### 下载安装包

| 版本 | 适用人群 | 下载 |
|---|---|---|
| **CPU 版** | 所有电脑 | `dist/rembg-gui-cpu-installer.exe` |
| **GPU 版** | 有 NVIDIA/AMD 独立显卡，速度更快 | `dist/rembg-gui-gpu-installer.exe` |

> 不确定用哪个？先下载 **CPU 版**，任何电脑都能运行。

### GPU 版说明

启动时自动检测显卡：
- 检测到 NVIDIA CUDA → 右上角显示绿色 `GPU: CUDA`，自动加速
- 检测到 AMD ROCm → 显示 `GPU: ROCM`
- 未检测到显卡 → 显示红色 `GPU: not detected`，自动切换为 CPU 运行，**不会报错**

### GUI 使用步骤

1. 安装后双击桌面快捷方式 **Rembg GUI**
2. 从下拉列表选择模型（默认 `u2net` 适合大多数场景）
3. 点击 **Open Image…** 选择图片（或直接拖入）
4. 点击 **Remove BG**，等待处理完成
5. 点击 **Save Output…** 保存透明背景 PNG

---

## 环境要求（开发者）

```text
python: >=3.11, <3.14
```

## 安装（Python 库 / 命令行）

根据硬件选择其中**一种**后端：

### CPU 版

```bash
pip install "rembg[cpu]"        # 仅库
pip install "rembg[cpu,cli]"    # 库 + 命令行工具
```

### GPU 版（NVIDIA/CUDA）

安装前请先访问 [onnxruntime.ai](https://onnxruntime.ai/getting-started) 确认你的系统兼容。

<p style="display: flex;align-items: center;justify-content: center;">
  <img alt="onnxruntime-installation-matrix" src="./onnxruntime-installation-matrix.png" width="400" />
</p>

```bash
pip install "rembg[gpu]"        # 仅库
pip install "rembg[gpu,cli]"    # 库 + 命令行工具
```

> **注意：** NVIDIA GPU 可能需要额外安装 `onnxruntime-gpu`、CUDA 和 `cudnn-devel`。详见 [#668](https://github.com/danielgatis/rembg/issues/668#issuecomment-2689830314)。如果 GPU 版无法运行，改用 CPU 版即可。

### GPU 版（AMD/ROCm）

按照 [AMD 官方文档](https://rocm.docs.amd.com/projects/radeon/en/latest/docs/install/native_linux/install-onnx.html) 安装 `onnxruntime-rocm` 后：

```bash
pip install "rembg[rocm]"
pip install "rembg[rocm,cli]"
```

---

## 命令行使用

安装后在终端输入 `rembg` 使用，共 4 个子命令：

- `i` — 处理单张图片
- `p` — 批量处理文件夹
- `s` — 启动 HTTP 服务器
- `b` — 处理 RGB24 二进制流（配合 FFmpeg）

```shell
rembg --help         # 查看帮助
rembg <命令> --help  # 查看子命令帮助
```

### `rembg i` — 单张图片

```shell
# 本地文件
rembg i path/to/input.png path/to/output.png

# 指定模型
rembg i -m u2netp path/to/input.png path/to/output.png

# 只输出遮罩
rembg i -om path/to/input.png path/to/output.png

# 使用 alpha matting（边缘更精细）
rembg i -a path/to/input.png path/to/output.png
```

### `rembg p` — 批量处理文件夹

```shell
rembg p path/to/input path/to/output

# 监视模式（自动处理新增/修改的文件）
rembg p -w path/to/input path/to/output
```

### `rembg s` — HTTP 服务器

```shell
rembg s --host 0.0.0.0 --port 7000 --log_level info
```

完整 API 文档访问：`http://localhost:7000/api`

```shell
# 通过 URL 去除背景
curl -s "http://localhost:7000/api/remove?url=http://input.png" -o output.png

# 上传本地图片
curl -s -F file=@/path/to/input.jpg "http://localhost:7000/api/remove" -o output.png
```

### `rembg b` — FFmpeg 视频流

```shell
ffmpeg -i input.mp4 -ss 10 -an -f rawvideo -pix_fmt rgb24 pipe:1 | rembg b 1280 720 -o folder/output-%03u.png
```

---

## Python 库使用

```python
# 字节流
from rembg import remove
with open('input.png', 'rb') as i, open('output.png', 'wb') as o:
    o.write(remove(i.read()))

# PIL Image
from rembg import remove
from PIL import Image
output = remove(Image.open('input.png'))
output.save('output.png')

# 批量处理（复用 session，性能更好）
from pathlib import Path
from rembg import remove, new_session
session = new_session()
for file in Path('path/to/folder').glob('*.png'):
    with open(file, 'rb') as i, open(file.stem + '.out.png', 'wb') as o:
        o.write(remove(i.read(), session=session))
```

更多示例见 [USAGE.md](USAGE.md)。

---

## Docker 使用

### CPU 版

```shell
docker run -v .:/data danielgatis/rembg i /data/input.png /data/output.png
```

### GPU 版（NVIDIA CUDA）

需要主机安装 [NVIDIA Container Toolkit](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/latest/install-guide.html)，并自行构建镜像：

```shell
docker build -t rembg-nvidia-cuda-cudnn-gpu -f Dockerfile_nvidia_cuda_cudnn_gpu .
sudo docker run --rm -it --gpus all -v /dev/dri:/dev/dri -v $PWD:/data rembg-nvidia-cuda-cudnn-gpu i -m birefnet-general /data/input.png /data/output.png
```

> 提示：使用 `-v /path/to/models/:/root/.u2net` 将模型文件挂载到容器外，避免重复下载。

---

## 可用模型

首次使用时自动下载，保存到 `~/.u2net/`。

| 模型 | 适用场景 |
|---|---|
| `u2net` | 通用（默认推荐） |
| `u2netp` | 轻量版 u2net，速度更快 |
| `u2net_human_seg` | 人像分割 |
| `u2net_cloth_seg` | 服装分割（上身/下身/全身） |
| `silueta` | 通用，模型仅 43MB |
| `isnet-general-use` | 通用，新一代模型 |
| `isnet-anime` | 动漫角色（高精度） |
| `sam` | 通用，支持点击提示 |
| `birefnet-general` | 通用，高精度 |
| `birefnet-general-lite` | 通用，轻量高精度 |
| `birefnet-portrait` | 人像 |
| `birefnet-dis` | 二分图像分割（DIS） |
| `birefnet-hrsod` | 高分辨率显著目标检测 |
| `birefnet-cod` | 伪装目标检测 |
| `birefnet-massive` | 大数据集训练，通用 |
| `bria-rmbg` | BRIA AI 最新模型 |

---

## 环境变量

| 变量 | 说明 |
|---|---|
| `U2NET_HOME` | 模型存储目录，默认 `~/.u2net` |
| `XDG_DATA_HOME` | `U2NET_HOME` 未设置时的基础目录 |
| `MODEL_CHECKSUM_DISABLED` | 设为 `1` 时禁用模型哈希验证（使用自定义模型时有用） |
| `OMP_NUM_THREADS` | ONNX Runtime 推理线程数 |

### 使用自定义模型文件

1. 设置 `MODEL_CHECKSUM_DISABLED=1`
2. 将自定义 `.onnx` 文件放到模型目录（默认 `~/.u2net/`），文件名与官方一致
3. Rembg 检测到文件已存在，直接使用，不重新下载

---

## 构建 EXE 安装包（开发者）

需要安装 [Poetry](https://python-poetry.org/) 和 [Inno Setup](https://jrsoftware.org/isinfo.php)。

```powershell
cd C:\path\to\rembg

# 仅构建 GUI CPU 版
poetry install --extras "cpu"
poetry run pip install pyinstaller
poetry run pyinstaller gui.spec --noconfirm
Rename-Item -Path "dist/rembg-gui" -NewName "rembg-gui-cpu"
# → dist/rembg-gui-cpu/rembg-gui.exe 可直接运行

# 用 Inno Setup 打包成安装程序
iscc _setup-gui-cpu.iss
# → dist/rembg-gui-cpu-installer.exe

# 一键构建全部版本（CLI CPU/GPU + GUI CPU/GPU + 安装包）
.\_build-exe.ps1
```

---

## FAQ

**Q：支持哪些 Python 版本？**  
取决于 [onnxruntime](https://pypi.org/project/onnxruntime) 的兼容性，目前支持 3.11 ~ 3.13。

**Q：GPU 版装了但没加速？**  
需要额外安装 CUDA Toolkit 和 cuDNN。详见 [#668](https://github.com/danielgatis/rembg/issues/668#issuecomment-2689830314)，或直接改用 CPU 版。

**Q：模型在哪里下载的？**  
首次运行自动下载到 `~/.u2net/`，之后复用缓存，无需重复下载。

---

## 支持项目

如果本项目对你有帮助，欢迎支持一下 ❤️

**支持 GUI 维护者（爱发电）：**

<a href="https://afdian.com/a/singmj" target="_blank"><img src="https://pic1.afdiancdn.com/static/img/welcome/button-sponsorme.png" alt="在爱发电支持我" height="40" /></a>

**支持原作者 danielgatis（Buy Me a Coffee）：**

<a href="https://www.buymeacoffee.com/danielgatis" target="_blank"><img src="https://bmc-cdn.nyc3.digitaloceanspaces.com/BMC-button-images/custom_images/orange_img.png" alt="Buy Me A Coffee" style="height: auto !important;width: auto !important;"></a>

## 技术支持

使用问题、Bug 反馈请发邮件至：**singmj@163.com**

原项目 Issue 页面：[github.com/danielgatis/rembg/issues](https://github.com/danielgatis/rembg/issues)

## License

Copyright (c) 2020-present [Daniel Gatis](https://github.com/danielgatis)

基于 [MIT License](./LICENSE.txt) 开源。
