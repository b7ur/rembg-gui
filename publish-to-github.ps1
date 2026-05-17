#!/usr/bin/env pwsh
# Rembg GUI - GitHub 发布脚本
# 自动上传代码和安装包到 GitHub

param(
    [string]$Version = "v1.0.0",
    [string]$RepoName = "rembg-gui"
)

$ErrorActionPreference = "Stop"
$projectDir = "c:\Users\singmj\inbox\todo\rembg"

Write-Host "==============================================" -ForegroundColor Cyan
Write-Host "  Rembg GUI - GitHub 发布脚本" -ForegroundColor Cyan
Write-Host "==============================================" -ForegroundColor Cyan
Write-Host ""

# 1. 检查 GitHub CLI
Write-Host "[1/8] 检查 GitHub CLI..." -ForegroundColor Yellow
if (-not (Get-Command gh -ErrorAction SilentlyContinue)) {
    Write-Host "GitHub CLI (gh) 未安装，正在安装..." -ForegroundColor Yellow
    
    try {
        winget install --id GitHub.cli --accept-source-agreements --accept-package-agreements
    } catch {
        Write-Host "❌ 安装失败，请手动安装: https://cli.github.com/" -ForegroundColor Red
        exit 1
    }
    
    # 刷新 PATH
    $env:Path = [System.Environment]::GetEnvironmentVariable("Path","Machine") + ";" + [System.Environment]::GetEnvironmentVariable("Path","User")
}

Write-Host "✅ GitHub CLI 已安装" -ForegroundColor Green

# 2. 检查登录状态
Write-Host ""
Write-Host "[2/8] 检查 GitHub 登录状态..." -ForegroundColor Yellow

$authStatus = gh auth status 2>&1
if ($LASTEXITCODE -ne 0) {
    Write-Host ""
    Write-Host "⚠️  需要登录 GitHub！" -ForegroundColor Red
    Write-Host ""
    Write-Host "请执行以下命令登录:" -ForegroundColor Yellow
    Write-Host "  gh auth login" -ForegroundColor Cyan
    Write-Host ""
    Write-Host "登录选项建议:" -ForegroundColor White
    Write-Host "  - GitHub.com" -ForegroundColor Gray
    Write-Host "  - HTTPS" -ForegroundColor Gray
    Write-Host "  - Login with a web browser" -ForegroundColor Gray
    Write-Host ""
    Write-Host "❌ 请登录后重新运行此脚本！" -ForegroundColor Red
    exit 1
}

Write-Host "✅ 已登录 GitHub" -ForegroundColor Green

# 3. 获取 GitHub 用户名
Write-Host ""
Write-Host "[3/8] 获取 GitHub 用户名..." -ForegroundColor Yellow
$username = gh api user -q '.login'
if (-not $username) {
    Write-Host "❌ 无法获取用户名" -ForegroundColor Red
    exit 1
}
Write-Host "✅ GitHub 用户名: $username" -ForegroundColor Green

# 4. 检查打包文件
Write-Host ""
Write-Host "[4/8] 检查打包文件..." -ForegroundColor Yellow

# 检查打包文件（支持多种格式）
$exeFile = Join-Path $projectDir "dist\rembg-gui\rembg-gui.exe"
$cpuInstaller = Join-Path $projectDir "dist\rembg-gui-cpu-installer.exe"
$gpuInstaller = Join-Path $projectDir "dist\rembg-gui-gpu-installer.exe"

# 查找可用的打包文件
$filesToUpload = @()

if (Test-Path $exeFile) {
    Write-Host "✅ 找到打包文件: $exeFile" -ForegroundColor Green
    $filesToUpload += $exeFile
} elseif (Test-Path $cpuInstaller) {
    Write-Host "✅ 找到 CPU 安装包: $cpuInstaller" -ForegroundColor Green
    $filesToUpload += $cpuInstaller
} else {
    Write-Host "❌ 未找到打包文件" -ForegroundColor Red
    Write-Host "请检查以下路径之一:" -ForegroundColor Yellow
    Write-Host "  - $exeFile" -ForegroundColor Gray
    Write-Host "  - $cpuInstaller" -ForegroundColor Gray
    exit 1
}

if (Test-Path $gpuInstaller) {
    Write-Host "✅ 找到 GPU 安装包: $gpuInstaller" -ForegroundColor Green
    $filesToUpload += $gpuInstaller
}

Write-Host "✅ 打包文件检查完成" -ForegroundColor Green

# 5. 检查 Git 仓库
Write-Host ""
Write-Host "[5/8] 检查 Git 仓库..." -ForegroundColor Yellow

Set-Location $projectDir

# 初始化 git（如果没有）
if (-not (Test-Path ".git")) {
    Write-Host "初始化 Git 仓库..." -ForegroundColor Yellow
    git init
    git add .
    git commit -m "Initial commit: GUI version with Windows installers"
}

# 检查 remote
$remote = git remote get-url origin 2>&1
if ($LASTEXITCODE -ne 0) {
    $repoUrl = "https://github.com/$username/$RepoName.git"
    Write-Host "添加远程仓库: $repoUrl" -ForegroundColor Yellow
    git remote add origin $repoUrl
}

Write-Host "✅ Git 仓库准备完成" -ForegroundColor Green

# 6. 创建/检查 GitHub 仓库
Write-Host ""
Write-Host "[6/8] 检查 GitHub 仓库..." -ForegroundColor Yellow

$repoExists = gh repo view "$username/$RepoName" 2>&1
if ($LASTEXITCODE -ne 0) {
    Write-Host "创建 GitHub 仓库: $RepoName..." -ForegroundColor Yellow
    gh repo create $RepoName --public --description "GUI version of rembg with Windows installers - Forked from danielgatis/rembg" --source=. --remote=origin --push
} else {
    Write-Host "仓库已存在，推送代码..." -ForegroundColor Yellow
    git push -u origin main 2>&1 | Out-Null
}

Write-Host "✅ GitHub 仓库准备完成" -ForegroundColor Green

# 7. 创建 Tag
Write-Host ""
Write-Host "[7/8] 创建版本标签 $Version..." -ForegroundColor Yellow

# 检查 tag 是否存在
$tagExists = git tag -l $Version
if (-not $tagExists) {
    git tag -a $Version -m "Release $Version - GUI version with Windows installers"
    git push origin $Version
    Write-Host "✅ 标签 $Version 已创建" -ForegroundColor Green
} else {
    Write-Host "✅ 标签 $Version 已存在" -ForegroundColor Green
}

# 8. 创建 Release 并上传安装包
Write-Host ""
Write-Host "[8/8] 创建 Release 并上传安装包..." -ForegroundColor Yellow

# 检查 release 是否存在
$releaseExists = gh release view $Version 2>&1
if ($LASTEXITCODE -eq 0) {
    Write-Host "Release $Version 已存在，上传文件..." -ForegroundColor Yellow
    gh release upload $Version $cpuInstaller --clobber
    if (Test-Path $gpuInstaller) {
        gh release upload $Version $filesToUpload --clobber
    }
} else {
    Write-Host "创建新 Release $Version..." -ForegroundColor Yellow
    
    # 构建下载说明
    $downloads = ""
    foreach ($file in $filesToUpload) {
        $fileName = Split-Path $file -Leaf
        $fileSize = [math]::Round((Get-Item $file).Length / 1MB, 2)
        if ($fileName -like "*cpu*") {
            $downloads += "- **CPU 版** (${fileSize} MB): 适合所有电脑`n"
        } elseif ($fileName -like "*gpu*") {
            $downloads += "- **GPU 版** (${fileSize} MB): 有 NVIDIA/AMD 显卡，速度更快`n"
        } else {
            $downloads += "- **$fileName** (${fileSize} MB)`n"
        }
    }
    
    $notes = @"
GUI version of rembg with Windows installers.

🔀 Forked from [danielgatis/rembg](https://github.com/danielgatis/rembg)

## Downloads
$downloads
## Features
- 图形界面，无需命令行
- 支持 CPU 和 GPU 加速
- 自动检测显卡并切换模式
- Windows 便携版，双击即用

## Installation
1. 下载对应版本（CPU 或 GPU）
2. 解压到任意目录
3. 运行 rembg-gui.exe 启动
"@
    
    gh release create $Version --title "Rembg GUI $Version" --notes $notes $filesToUpload
}

Write-Host ""
Write-Host "==============================================" -ForegroundColor Cyan
Write-Host "  发布完成！" -ForegroundColor Green
Write-Host "==============================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "🔗 仓库地址: https://github.com/$username/$RepoName" -ForegroundColor White
Write-Host "📦 Release: https://github.com/$username/$RepoName/releases/tag/$Version" -ForegroundColor White
Write-Host ""
Write-Host "请在浏览器中打开以上链接确认发布成功！" -ForegroundColor Yellow

# 询问是否打开浏览器
$response = Read-Host "是否要在浏览器中打开 Release 页面? (Y/n)"
if ($response -eq "" -or $response -eq "Y" -or $response -eq "y") {
    Start-Process "https://github.com/$username/$RepoName/releases/tag/$Version"
}
