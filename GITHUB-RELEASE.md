# Rembg GUI - GitHub 发布指南

> 本指南帮助你把 fork 的 rembg GUI 版本上传到 GitHub 并发布 Windows 安装包

---

## 📋 前置准备

### 1. 检查打包文件
确保以下文件已生成在 `dist/` 目录：

```
dist/
├── rembg-gui-cpu-installer.exe     (CPU 版本安装包)
├── rembg-gui-gpu-installer.exe     (GPU 版本安装包)
└── ...
```

如果没有，先运行打包脚本：
```powershell
cd c:\Users\singmj\inbox\todo\rembg
.\build-exe.ps1
```

### 2. 确认 Git 仓库状态
```bash
# 检查是否已有 git 仓库
cd c:\Users\singmj\inbox\todo\rembg
git status

# 如果没有 origin，需要添加
# git remote add origin https://github.com/YOUR_USERNAME/rembg-gui.git
```

---

## 🚀 发布流程

### 方式一：使用 GitHub CLI (推荐)

#### 步骤 1: 安装 GitHub CLI
```powershell
# Windows 使用 winget
winget install --id GitHub.cli

# 或使用 scoop
scoop install gh

# 验证安装
gh --version
```

#### 步骤 2: 登录 GitHub
```powershell
# 在 PowerShell 中执行
gh auth login

# ⚠️ 此时需要登录！会提示：
# ? What account do you want to log into?  [Use arrows to move, type to filter]
# > GitHub.com
#   GitHub Enterprise Server
#
# ? What is your preferred protocol for Git operations?  [Use arrows to move, type to filter]
# > HTTPS
#   SSH
#
# ? Authenticate Git with your GitHub credentials? (Y/n)
# ? How would you like to authenticate GitHub CLI?  [Use arrows to move, type to filter]
# > Login with a web browser
#   Paste an authentication token
```

**⚠️ 如果你看到登录提示，告诉我，我需要暂停并等你登录完成！**

#### 步骤 3: 创建 GitHub 仓库
```powershell
# 在 rembg 目录下执行
cd c:\Users\singmj\inbox\todo\rembg

# 创建仓库（如果不存在）
gh repo create rembg-gui --public --description "GUI version of rembg with Windows installers" --source=. --remote=origin --push

# 如果仓库已存在，直接推送
git push -u origin main
```

#### 步骤 4: 创建 Release 并上传安装包
```powershell
# 创建 tag
git tag -a v1.0.0 -m "First GUI release with Windows installers"
git push origin v1.0.0

# 创建 release 并上传文件
gh release create v1.0.0 \
  --title "Rembg GUI v1.0.0" \
  --notes "GUI version with Windows installers. Forked from danielgatis/rembg" \
  dist/rembg-gui-cpu-installer.exe \
  dist/rembg-gui-gpu-installer.exe
```

---

### 方式二：手动网页操作

如果你不想用命令行，可以直接在 GitHub 网页操作：

#### 步骤 1: 创建仓库
1. 打开 https://github.com/new
2. 仓库名: `rembg-gui`
3. 描述: `GUI version of rembg with Windows installers - Forked from danielgatis/rembg`
4. 选择 **Public**
5. 点击 **Create repository**

#### 步骤 2: 推送代码
```bash
cd c:\Users\singmj\inbox\todo\rembg

# 初始化（如果还没有）
git init
git add .
git commit -m "Initial GUI version with Windows installers"

# 添加远程仓库（替换 YOUR_USERNAME 为你的 GitHub 用户名）
git remote add origin https://github.com/YOUR_USERNAME/rembg-gui.git

# 推送
git push -u origin main
```

#### 步骤 3: 创建 Release
1. 打开仓库页面: `https://github.com/YOUR_USERNAME/rembg-gui`
2. 点击右侧 **Releases** → **Create a new release**
3. 点击 **Choose a tag** → 输入 `v1.0.0` → **Create new tag**
4. Release title: `Rembg GUI v1.0.0`
5. 描述中注明: 
   ```
   GUI version with Windows installers.
   
   🔀 Forked from [danielgatis/rembg](https://github.com/danielgatis/rembg)
   
   ## Downloads
   - CPU 版: 适合所有电脑
   - GPU 版: 有 NVIDIA/AMD 显卡，速度更快
   ```
6. 点击 **Attach binaries** 上传:
   - `dist/rembg-gui-cpu-installer.exe`
   - `dist/rembg-gui-gpu-installer.exe`
7. 勾选 **This is a pre-release** (如果是测试版)
8. 点击 **Publish release**

---

## 📁 需要上传的文件清单

### 必需文件 (代码)
- ✅ `README.md` - 英文说明
- ✅ `README-zh.md` - 中文说明
- ✅ `gui.py` - GUI 主程序
- ✅ `gui_main.py` - 入口文件
- ✅ `build-exe.ps1` - 打包脚本
- ✅ `pyproject.toml` - 项目配置
- ✅ `rembg/` - 核心库目录
- ✅ `logo.png` - 项目 Logo

### 可选文件
- 📝 `_setup-*.iss` - Inno Setup 安装脚本
- 📝 `USAGE.md` - 使用说明
- 📝 `LICENSE.txt` - 许可证

### 发布文件 (Release)
- 📦 `dist/rembg-gui-cpu-installer.exe`
- 📦 `dist/rembg-gui-gpu-installer.exe`

---

## 🔍 发布前检查清单

- [ ] `README.md` 已添加 fork 声明
- [ ] `README-zh.md` 已添加 fork 声明
- [ ] 代码已提交到本地 git
- [ ] 打包文件已生成
- [ ] 已登录 GitHub
- [ ] 仓库已创建
- [ ] 代码已推送到 GitHub
- [ ] Release 已创建
- [ ] 安装包已上传到 Release

---

## 🛠️ 故障排查

### 问题: `gh` 命令不存在
```powershell
# 重新安装
winget install GitHub.cli
# 或
choco install gh
```

### 问题: 登录失败
```powershell
# 重置登录
ghe auth logout
ghe auth login
```

### 问题: 推送被拒绝
```bash
# 先拉取再推送
git pull origin main --rebase
git push origin main
```

### 问题: 文件太大上传失败
GitHub Release 限制单个文件 2GB。如果安装包太大:
1. 使用 7-zip 分卷压缩
2. 或者只上传 CPU 版本

---

## ✅ 完成标志

发布成功后，你可以访问:
- **仓库**: `https://github.com/YOUR_USERNAME/rembg-gui`
- **Release**: `https://github.com/YOUR_USERNAME/rembg-gui/releases/tag/v1.0.0`

示例:
```
https://github.com/singmj/rembg-gui
```

---

## 📞 需要帮助？

如果在任何步骤遇到问题，告诉我具体的错误信息，我会帮你解决！
