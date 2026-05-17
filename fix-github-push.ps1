#!/usr/bin/env pwsh
# 修复 GitHub 推送问题

$projectDir = "c:\Users\singmj\inbox\todo\rembg"
Set-Location $projectDir

Write-Host "检查 Git 状态..." -ForegroundColor Yellow

# 1. 检查当前状态
git status

Write-Host ""
Write-Host "检查远程仓库配置..." -ForegroundColor Yellow
git remote -v

Write-Host ""
Write-Host "尝试使用 HTTPS 重新配置远程仓库..." -ForegroundColor Yellow

# 2. 移除现有的 origin（如果存在）
git remote remove origin 2>$null

# 3. 使用 HTTPS 重新添加（避免 SSH 问题）
git remote add origin https://github.com/b7ur/rembg-gui.git

Write-Host "✅ 远程仓库已改为 HTTPS" -ForegroundColor Green

# 4. 检查是否有未提交的更改
$status = git status --porcelain
if ($status) {
    Write-Host "发现未提交的更改，正在提交..." -ForegroundColor Yellow
    git add .
    git commit -m "GUI version with Windows installers"
}

# 5. 推送代码
Write-Host ""
Write-Host "推送代码到 GitHub..." -ForegroundColor Yellow
git push -u origin main

if ($LASTEXITCODE -eq 0) {
    Write-Host "✅ 代码推送成功！" -ForegroundColor Green
    
    # 6. 创建 tag
    Write-Host ""
    Write-Host "创建版本标签 v1.0.0..." -ForegroundColor Yellow
    
    # 检查 tag 是否存在
    $tagExists = git tag -l "v1.0.0"
    if (-not $tagExists) {
        git tag -a v1.0.0 -m "Release v1.0.0 - GUI version with Windows installers"
    }
    
    # 推送 tag
    git push origin v1.0.0
    
    if ($LASTEXITCODE -eq 0) {
        Write-Host "✅ 标签推送成功！" -ForegroundColor Green
        
        # 7. 直接创建 release
        Write-Host ""
        Write-Host "创建 GitHub Release..." -ForegroundColor Yellow
        
        gh release create v1.0.0 `
            --title "Rembg GUI v1.0.0" `
            --notes "GUI version forked from danielgatis/rembg with Windows portable executable." `
            "dist\rembg-gui\rembg-gui.exe"
        
        Write-Host ""
        Write-Host "🎉 发布完成！" -ForegroundColor Green
        Write-Host "🔗 https://github.com/b7ur/rembg-gui/releases/tag/v1.0.0" -ForegroundColor Cyan
    }
} else {
    Write-Host "❌ 推送失败，请检查错误信息" -ForegroundColor Red
}
