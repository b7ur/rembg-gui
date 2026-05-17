# Install Poetry if not already installed
if (-not (Get-Command poetry -ErrorAction SilentlyContinue)) {
    pip install poetry
}

# ── CLI builds ──────────────────────────────────────────────────────────────

# Build CLI CPU version
Write-Host "Building CLI CPU version..." -ForegroundColor Cyan
poetry install --extras "cli cpu"
poetry run pip install pyinstaller
poetry run pyinstaller rembg.spec
Rename-Item -Path "dist/rembg" -NewName "rembg-cpu"

# Build CLI GPU version
Write-Host "Building CLI GPU version..." -ForegroundColor Cyan
poetry install --extras "cli gpu"
poetry run pip install pyinstaller
poetry run pyinstaller rembg.spec --noconfirm
Rename-Item -Path "dist/rembg" -NewName "rembg-gpu"

# ── GUI builds ──────────────────────────────────────────────────────────────

# Build GUI CPU version (tkinter, no console)
Write-Host "Building GUI CPU version..." -ForegroundColor Cyan
poetry install --extras "cpu"
poetry run pip install pyinstaller
poetry run pyinstaller gui.spec --noconfirm
Rename-Item -Path "dist/rembg-gui" -NewName "rembg-gui-cpu"

# Build GUI GPU version
Write-Host "Building GUI GPU version..." -ForegroundColor Cyan
poetry install --extras "gpu"
poetry run pip install pyinstaller
poetry run pyinstaller gui.spec --noconfirm
Rename-Item -Path "dist/rembg-gui" -NewName "rembg-gui-gpu"

# ── Inno Setup installers (optional, requires iscc.exe on PATH) ─────────────
$iscc = Get-Command iscc -ErrorAction SilentlyContinue
if ($iscc) {
    Write-Host "Building GUI CPU installer (Inno Setup)..." -ForegroundColor Cyan
    iscc _setup-gui-cpu.iss

    Write-Host "Building GUI GPU installer (Inno Setup)..." -ForegroundColor Cyan
    iscc _setup-gui-gpu.iss
} else {
    Write-Host "iscc not found - skipping Inno Setup installers." -ForegroundColor Yellow
    Write-Host "Install Inno Setup from https://jrsoftware.org/isinfo.php and add to PATH to generate .exe installers."
}

# ── Summary ──────────────────────────────────────────────────────────────────
Write-Host ""
Write-Host "Build complete!" -ForegroundColor Green
Write-Host "CLI CPU:      dist/rembg-cpu"
Write-Host "CLI GPU:      dist/rembg-gpu"
Write-Host "GUI CPU dir:  dist/rembg-gui-cpu  (double-click rembg-gui.exe)"
Write-Host "GUI GPU dir:  dist/rembg-gui-gpu  (double-click rembg-gui.exe)"
if ($iscc) {
    Write-Host "GUI CPU .exe: dist/rembg-gui-cpu-installer.exe"
    Write-Host "GUI GPU .exe: dist/rembg-gui-gpu-installer.exe"
}
