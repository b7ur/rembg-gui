# 快速发布 - 粘贴即可运行

## 方式一：完整脚本（推荐）

复制以下命令到 PowerShell 执行：

```powershell
cd c:\Users\singmj\inbox\todo\rembg; .\release-zip.ps1
```

---

## 方式二：分步命令（手动控制）

### 第1步：打包成 zip
```powershell
Compress-Archive -Path "c:\Users\singmj\inbox\todo\rembg\dist\rembg-gui\*" -DestinationPath "c:\Users\singmj\inbox\todo\rembg\dist\rembg-gui-windows-v1.0.0.zip" -Force
```

### 第2步：提交并推送代码
```powershell
cd c:\Users\singmj\inbox\todo\rembg; git add .; git commit -m "GUI version v1.0.0" 2>$null; git push origin main 2>$null
```

### 第3步：创建标签
```powershell
cd c:\Users\singmj\inbox\todo\rembg; git tag -a v1.0.0 -m "Release v1.0.0" 2>$null; git push origin v1.0.0 2>$null
```

### 第4步：创建 Release 并上传 zip
```powershell
cd c:\Users\singmj\inbox\todo\rembg; gh release create v1.0.0 --title "Rembg GUI v1.0.0" --notes "GUI version forked from danielgatis/rembg. Windows portable version (includes all dependencies).`n`n## Download`n- rembg-gui-windows-v1.0.0.zip: Extract and run rembg-gui.exe" "dist\rembg-gui-windows-v1.0.0.zip"
```

---

## 方式三：一行命令（自动全部执行）

```powershell
cd c:\Users\singmj\inbox\todo\rembg; Compress-Archive -Path "dist\rembg-gui\*" -DestinationPath "dist\rembg-gui-windows-v1.0.0.zip" -Force; git add .; git commit -m "v1.0.0" 2>$null; git push origin main 2>$null; git tag -a v1.0.0 -m "v1.0.0" 2>$null; git push origin v1.0.0 2>$null; gh release create v1.0.0 --title "Rembg GUI v1.0.0" --notes "GUI version forked from danielgatis/rembg" "dist\rembg-gui-windows-v1.0.0.zip"
```

---

## 完成后访问

发布成功后访问：
```
https://github.com/b7ur/rembg-gui/releases/tag/v1.0.0
```
