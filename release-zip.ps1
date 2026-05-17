#!/usr/bin/env pwsh
# 打包并发布完整版本到 GitHub

$ErrorActionPreference = "Stop"
$projectDir = "c:\Users\singmj\inbox\todo\rembg"
Set-Location $projectDir

Write-Host "==============================================" -ForegroundColor Cyan
Write-Host "  打包并发布 Rembg GUI" -ForegroundColor Cyan
Write-Host "==============================================" -ForegroundColor Cyan
Write-Host ""

# 1. 检查源目录
$sourceDir = "$projectDir\dist\rembg-gui"
if (-not (Test-Path $sourceDir)) {
    Write-Host "❌ 未找到目录: $sourceDir" -ForegroundColor Red
    exit 1
}

Write-Host "✅ 找到打包目录: $sourceDir" -ForegroundColor Green

# 2. 创建 zip 文件
$version = "v1.0.0"
$zipFile = "$projectDir\dist\rembg-gui-windows-$version.zip"

Write-Host ""
Write-Host "正在创建 zip 压缩包..." -ForegroundColor Yellow

# 删除旧的 zip（如果存在）
if (Test-Path $zipFile) {
    Remove-Item $zipFile -Force
}

# 压缩目录
Compress-Archive -Path "$sourceDir\*" -DestinationPath $zipFile -CompressionLevel Optimal

$zipSize = [math]::Round((Get-Item $zipFile).Length / 1MB, 2)
Write-Host "✅ 压缩包创建完成: $zipFile (${zipSize} MB)" -ForegroundColor Green

# 3. 提交代码并推送
Write-Host ""
Write-Host "提交代码到 Git..." -ForegroundColor Yellow

git add .
git commit -m "GUI version $version" 2>$null
git push origin main 2>$null

# 4. 创建标签
git tag -a $version -m "Release $version" 2>$null
git push origin $version 2>$null

Write-Host "✅ 代码和标签已推送" -ForegroundColor Green

# 5. 创建 GitHub Release 并上传
Write-Host ""
Write-Host "创建 GitHub Release 并上传..." -ForegroundColor Yellow

$notes = @"
Rembg GUI - Windows 便携版

🔀 Forked from [danielgatis/rembg](https://github.com/danielgatis/rembg)

## 下载
- **rembg-gui-windows-$version.zip** (${zipSize} MB)

## 使用方法
1. 下载 zip 文件
2. 解压到任意目录
3. 双击运行 rembg-gui.exe

## 功能特点
- 图形界面，无需命令行
- 自动检测 GPU，支持 CUDA/ROCm 加速
- 便携版，无需安装
- 支持拖拽图片、批量处理
"@

gh release create $version `
    --title "Rembg GUI $version" `
    --notes $notes `
    "$zipFile"

if ($LASTEXITCODE -eq 0) {
    Write-Host ""
    Write-Host "🎉 发布成功！" -ForegroundColor Green
    Write-Host "🔗 https://github.com/b7ur/rembg-gui/releases/tag/$version" -ForegroundColor Cyan
    
    # 打开浏览器
    Start-Process "https://github.com/b7ur/rembg-gui/releases/tag/$version"
} else {
    Write-Host "❌ 发布失败" -ForegroundColor Red
}
