"""
Rembg GUI - lightweight tkinter front-end for rembg background removal.

Usage:
    python gui.py          # auto-detect GPU
    python gui.py --cpu    # force CPU mode
    python gui.py --gpu    # force GPU mode (errors if unavailable)
"""

import argparse
import io
import os
import sys
import threading
import time
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from PIL import Image, ImageTk


# ---------------------------------------------------------------------------
# GPU detection
# ---------------------------------------------------------------------------

def detect_gpu() -> tuple[bool, str]:
    """Returns (has_gpu, provider_name)."""
    try:
        import onnxruntime as ort
        providers = ort.get_available_providers()
        gpu_providers = [
            p for p in providers
            if p in ("CUDAExecutionProvider", "ROCMExecutionProvider", "DmlExecutionProvider")
        ]
        if gpu_providers:
            return True, gpu_providers[0]
        return False, "CPUExecutionProvider"
    except Exception:
        return False, "CPUExecutionProvider"


# ---------------------------------------------------------------------------
# Model list (mirrors README)
# ---------------------------------------------------------------------------

MODELS = [
    "u2net",
    "u2netp",
    "u2net_human_seg",
    "u2net_cloth_seg",
    "silueta",
    "isnet-general-use",
    "isnet-anime",
    "birefnet-general",
    "birefnet-general-lite",
    "birefnet-portrait",
    "birefnet-dis",
    "birefnet-hrsod",
    "birefnet-cod",
    "birefnet-massive",
    "bria-rmbg",
]

THUMB_SIZE = (420, 420)


# ---------------------------------------------------------------------------
# Main GUI
# ---------------------------------------------------------------------------

class RembgGUI(tk.Tk):
    def __init__(self, force_cpu: bool = False, force_gpu: bool = False):
        super().__init__()
        self.title("Rembg - Background Remover")
        self.resizable(True, True)
        self.configure(bg="#1e1e2e")

        # --- determine backend ---
        has_gpu, gpu_provider = detect_gpu()
        if force_cpu:
            self.use_gpu = False
            self.provider = "CPUExecutionProvider"
        elif force_gpu:
            if not has_gpu:
                messagebox.showerror(
                    "GPU not available",
                    f"No GPU execution provider found.\n"
                    f"Available providers: {self._providers_str()}\n\n"
                    "Please install onnxruntime-gpu and the appropriate CUDA/ROCm drivers.",
                )
                self.destroy()
                return
            self.use_gpu = True
            self.provider = gpu_provider
        else:
            self.use_gpu = has_gpu
            self.provider = gpu_provider if has_gpu else "CPUExecutionProvider"

        self._input_path: Path | None = None
        self._output_image: Image.Image | None = None
        self._session = None
        self._cached_model: str | None = None

        self._build_ui(has_gpu, gpu_provider)

        # startup log (visible after user opens the log panel)
        backend = "GPU" if self.use_gpu else "CPU"
        self._append_log(f"Rembg GUI started  [backend={backend}]\n")
        self._append_log(f"GPU provider: {gpu_provider}\n")
        self._append_log("Ready. Open an image to begin.\n")

    # ------------------------------------------------------------------

    def _providers_str(self) -> str:
        try:
            import onnxruntime as ort
            return ", ".join(ort.get_available_providers())
        except Exception:
            return "unknown"

    def _build_ui(self, has_gpu: bool, gpu_provider: str):
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("TFrame", background="#1e1e2e")
        style.configure("TLabel", background="#1e1e2e", foreground="#cdd6f4", font=("Segoe UI", 10))
        style.configure("TButton", font=("Segoe UI", 10), padding=6)
        style.configure("TCombobox", font=("Segoe UI", 10))
        style.configure("TCheckbutton", background="#1e1e2e", foreground="#cdd6f4", font=("Segoe UI", 10))

        # ---- top bar ----
        top = ttk.Frame(self, padding=10)
        top.pack(fill="x")

        # GPU status badge
        if has_gpu:
            gpu_text = f"GPU: {gpu_provider.replace('ExecutionProvider','')}"
            gpu_color = "#a6e3a1"
        else:
            gpu_text = "GPU: not detected"
            gpu_color = "#f38ba8"

        gpu_lbl = tk.Label(
            top, text=gpu_text, bg="#313244", fg=gpu_color,
            font=("Segoe UI", 9, "bold"), padx=8, pady=3, relief="flat"
        )
        gpu_lbl.pack(side="right")

        # GPU toggle (only if GPU actually available)
        self._gpu_var = tk.BooleanVar(value=self.use_gpu)
        if has_gpu:
            gpu_chk = ttk.Checkbutton(
                top, text="Use GPU", variable=self._gpu_var,
                command=self._on_gpu_toggle
            )
            gpu_chk.pack(side="right", padx=(0, 8))

        # Mode label
        self._mode_lbl = tk.Label(
            top, text=self._mode_text(),
            bg="#1e1e2e", fg="#89b4fa", font=("Segoe UI", 10, "bold")
        )
        self._mode_lbl.pack(side="left")

        # ---- controls row ----
        ctrl = ttk.Frame(self, padding=(10, 0, 10, 10))
        ctrl.pack(fill="x")

        ttk.Label(ctrl, text="Model:").pack(side="left")
        self._model_var = tk.StringVar(value="u2net")
        model_cb = ttk.Combobox(ctrl, textvariable=self._model_var, values=MODELS, width=26, state="readonly")
        model_cb.pack(side="left", padx=(4, 16))
        model_cb.bind("<<ComboboxSelected>>", lambda _: self._invalidate_session())

        self._browse_btn = ttk.Button(ctrl, text="Open Image…", command=self._browse_input)
        self._browse_btn.pack(side="left", padx=(0, 8))

        self._run_btn = ttk.Button(ctrl, text="Remove BG", command=self._run, state="disabled")
        self._run_btn.pack(side="left", padx=(0, 8))

        self._save_btn = ttk.Button(ctrl, text="Save Output…", command=self._save_output, state="disabled")
        self._save_btn.pack(side="left")

        ttk.Button(ctrl, text=" ? 使用说明", command=self._show_help).pack(side="right")
        ttk.Button(ctrl, text="📁 批处理目录", command=self._batch_dir).pack(side="right", padx=(0, 4))
        ttk.Button(ctrl, text="🔬 参数网格搜索", command=self._param_search).pack(side="right", padx=(0, 4))

        # ---- advanced options row ----
        adv = ttk.Frame(self, padding=(10, 0, 10, 6))
        adv.pack(fill="x")

        # Only mask
        self._mask_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(adv, text="Only Mask", variable=self._mask_var).pack(side="left", padx=(0, 16))

        # Alpha matting toggle
        self._alpha_var = tk.BooleanVar(value=False)
        alpha_chk = ttk.Checkbutton(
            adv, text="Alpha Matting", variable=self._alpha_var,
            command=self._on_alpha_toggle
        )
        alpha_chk.pack(side="left", padx=(0, 12))

        # Erode size
        ttk.Label(adv, text="Erode:").pack(side="left")
        self._erode_var = tk.IntVar(value=10)
        self._erode_spin = ttk.Spinbox(adv, from_=0, to=40, width=4, textvariable=self._erode_var, state="disabled")
        self._erode_spin.pack(side="left", padx=(2, 10))

        # Foreground threshold
        ttk.Label(adv, text="FG:").pack(side="left")
        self._fg_var = tk.IntVar(value=240)
        self._fg_spin = ttk.Spinbox(adv, from_=0, to=255, width=4, textvariable=self._fg_var, state="disabled")
        self._fg_spin.pack(side="left", padx=(2, 10))

        # Background threshold
        ttk.Label(adv, text="BG:").pack(side="left")
        self._bg_var = tk.IntVar(value=10)
        self._bg_spin = ttk.Spinbox(adv, from_=0, to=255, width=4, textvariable=self._bg_var, state="disabled")
        self._bg_spin.pack(side="left", padx=(2, 0))

        # hint label
        self._adv_hint = tk.Label(
            adv, text="  ← Alpha Matting 对毛发/半透明边缘效果更好，但速度较慢",
            bg="#1e1e2e", fg="#6c7086", font=("Segoe UI", 8)
        )
        self._adv_hint.pack(side="left", padx=(8, 0))

        # ---- preview area ----
        preview = ttk.Frame(self, padding=(10, 0, 10, 10))
        preview.pack(fill="both", expand=True)

        # input panel
        in_frame = ttk.Frame(preview)
        in_frame.pack(side="left", fill="both", expand=True)
        ttk.Label(in_frame, text="Input", font=("Segoe UI", 9, "italic")).pack()
        self._in_canvas = self._make_canvas(in_frame)
        self._in_canvas.pack(fill="both", expand=True)

        # separator
        ttk.Separator(preview, orient="vertical").pack(side="left", fill="y", padx=6)

        # output panel
        out_frame = ttk.Frame(preview)
        out_frame.pack(side="left", fill="both", expand=True)
        ttk.Label(out_frame, text="Output", font=("Segoe UI", 9, "italic")).pack()
        self._out_canvas = self._make_canvas(out_frame)
        self._out_canvas.pack(fill="both", expand=True)

        # ---- log panel (collapsible, packed bottom-up before status bar) ----
        self._log_visible = tk.BooleanVar(value=False)
        self._log_frame = tk.Frame(self, bg="#181825")
        # log text + scrollbar
        log_inner = tk.Frame(self._log_frame, bg="#181825")
        log_inner.pack(fill="both", expand=True, padx=4, pady=(0, 4))
        self._log_text = tk.Text(
            log_inner, height=8, bg="#181825", fg="#a6e3a1",
            font=("Consolas", 8), state="disabled", wrap="none",
            insertbackground="#cdd6f4", relief="flat",
        )
        log_sb_v = ttk.Scrollbar(log_inner, orient="vertical", command=self._log_text.yview)
        log_sb_h = ttk.Scrollbar(log_inner, orient="horizontal", command=self._log_text.xview)
        self._log_text.configure(yscrollcommand=log_sb_v.set, xscrollcommand=log_sb_h.set)
        log_sb_v.pack(side="right", fill="y")
        log_sb_h.pack(side="bottom", fill="x")
        self._log_text.pack(side="left", fill="both", expand=True)

        # ---- status bar ----
        self._status_var = tk.StringVar(value="Ready. Open an image to begin.")
        status_frame = tk.Frame(self, bg="#313244")
        status_frame.pack(fill="x", side="bottom")

        # toggle log button inside status bar
        self._log_toggle_btn = tk.Button(
            status_frame, text="▲ Log", bg="#45475a", fg="#cdd6f4",
            font=("Segoe UI", 8), relief="flat", bd=0, padx=6, pady=2,
            cursor="hand2", command=self._toggle_log
        )
        self._log_toggle_btn.pack(side="right", padx=(0, 4))

        # clear log button
        tk.Button(
            status_frame, text="✕", bg="#45475a", fg="#f38ba8",
            font=("Segoe UI", 8), relief="flat", bd=0, padx=4, pady=2,
            cursor="hand2", command=self._clear_log
        ).pack(side="right")

        status_bar = tk.Label(
            status_frame, textvariable=self._status_var,
            bg="#313244", fg="#bac2de", anchor="w",
            font=("Segoe UI", 9), padx=8, pady=4
        )
        status_bar.pack(side="left", fill="x", expand=True)

        # ---- progress bar ----
        self._progress = ttk.Progressbar(self, mode="indeterminate")
        self._progress.pack(fill="x", side="bottom")

        # redirect stdout/stderr → log box
        self._setup_log_redirect()

        # drag-and-drop (Windows)
        self._setup_dnd()

        self.minsize(900, 540)

    # ------------------------------------------------------------------

    def _make_canvas(self, parent) -> tk.Canvas:
        c = tk.Canvas(parent, bg="#181825", highlightthickness=0, width=THUMB_SIZE[0], height=THUMB_SIZE[1])
        return c

    def _mode_text(self) -> str:
        mode = "GPU" if self._gpu_var.get() else "CPU"
        return f"Mode: {mode}"

    # ------------------------------------------------------------------
    # Log panel

    def _setup_log_redirect(self):
        """Redirect stdout/stderr to the log text box (works in windowed exe too)."""
        class _Redirector:
            def __init__(self_, widget: tk.Text):
                self_.widget = widget
            def write(self_, msg: str):
                if msg:
                    self.after(0, lambda m=msg: self._append_log(m))
            def flush(self_):
                pass

        redir = _Redirector(self._log_text)
        sys.stdout = redir
        sys.stderr = redir

    def _append_log(self, msg: str):
        self._log_text.config(state="normal")
        self._log_text.insert("end", msg)
        self._log_text.see("end")
        self._log_text.config(state="disabled")

    def _toggle_log(self):
        if self._log_visible.get():
            self._log_frame.pack_forget()
            self._log_visible.set(False)
            self._log_toggle_btn.config(text="▲ Log")
        else:
            self._log_frame.pack(fill="x", side="bottom", before=self._progress)
            self._log_visible.set(True)
            self._log_toggle_btn.config(text="▼ Log")

    def _clear_log(self):
        self._log_text.config(state="normal")
        self._log_text.delete("1.0", "end")
        self._log_text.config(state="disabled")

    def _show_help(self):
        win = tk.Toplevel(self)
        win.title("使用说明 — Rembg GUI")
        win.configure(bg="#1e1e2e")
        win.resizable(False, False)
        win.transient(self)
        win.withdraw()

        BG   = "#1e1e2e"
        BG2  = "#181825"
        BG3  = "#313244"
        FG   = "#cdd6f4"
        ACC  = "#89b4fa"
        GRN  = "#a6e3a1"
        YEL  = "#f9e2af"
        SUB  = "#6c7086"

        def section(parent, text):
            tk.Label(parent, text=text, bg=BG, fg=ACC,
                     font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=16, pady=(12, 2))

        def row(parent, label, default, desc, label_color=FG):
            f = tk.Frame(parent, bg=BG2)
            f.pack(fill="x", padx=16, pady=1)
            tk.Label(f, text=label, bg=BG2, fg=label_color,
                     font=("Consolas", 9, "bold"), width=18, anchor="w").pack(side="left", padx=(8,4), pady=3)
            tk.Label(f, text=default, bg=BG2, fg=YEL,
                     font=("Consolas", 9), width=8, anchor="w").pack(side="left", padx=(0,8))
            tk.Label(f, text=desc, bg=BG2, fg=FG,
                     font=("Segoe UI", 9), anchor="w", wraplength=360, justify="left").pack(side="left", fill="x", expand=True, padx=(0,8))

        def para(parent, text, color=FG):
            tk.Label(parent, text=text, bg=BG, fg=color,
                     font=("Segoe UI", 9), anchor="w", justify="left",
                     wraplength=520).pack(anchor="w", padx=16, pady=2)

        # ── 标题 ──
        tk.Label(win, text="Rembg GUI  使用说明",
                 bg=BG, fg=ACC, font=("Segoe UI", 13, "bold")).pack(pady=(16, 0))
        tk.Label(win, text="基于 danielgatis/rembg · GUI 版本由 singmj 维护",
                 bg=BG, fg=SUB, font=("Segoe UI", 8)).pack()

        ttk.Separator(win, orient="horizontal").pack(fill="x", padx=16, pady=8)

        # ── 基本操作 ──
        section(win, "▶  基本操作")
        para(win, "1. 点击 [Open Image…] 选择图片（或直接拖入左侧预览区）")
        para(win, "2. 从下拉列表选择模型（默认 u2net 适合大多数场景）")
        para(win, "3. 点击 [Remove BG] 开始处理，状态栏显示实时进度")
        para(win, "4. 处理完成后点击 [Save Output…] 保存透明背景 PNG")

        ttk.Separator(win, orient="horizontal").pack(fill="x", padx=16, pady=8)

        # ── 参数说明 ──
        section(win, "⚙  参数说明")
        header = tk.Frame(win, bg=BG3)
        header.pack(fill="x", padx=16, pady=(0,2))
        for t, w in [("参数", 18), ("默认值", 8), ("说明", 40)]:
            tk.Label(header, text=t, bg=BG3, fg=SUB,
                     font=("Segoe UI", 8, "bold"), width=w, anchor="w").pack(side="left", padx=(8,0), pady=2)

        row(win, "Only Mask",     "关",  "勾选后输出纯黑白遮罩图，而非透明 PNG。适合需要进一步合成处理的场景。保存文件自动命名为 _mask.png")
        row(win, "Alpha Matting", "关",  "开启精细边缘处理算法，对毛发、头发、半透明物体边缘效果更好，但速度明显变慢。", GRN)
        row(win, "  Erode",       "10",  "前景侵蚀大小（0–40）。值越大，前景边缘向内缩进越多，可去除残留背景色边。仅 Alpha Matting 开启时生效。")
        row(win, "  FG（前景阈值）", "240", "取值 0–255。值越高，判定为前景的像素越严格（保留区域更少但更精准）。")
        row(win, "  BG（背景阈值）", "10",  "取值 0–255。值越低，判定为背景的像素越严格（去除区域更彻底）。")

        ttk.Separator(win, orient="horizontal").pack(fill="x", padx=16, pady=8)

        # ── 模型选择建议 ──
        section(win, "🧠  模型选择建议")
        for label, desc in [
            ("u2net（默认）",         "通用场景，平衡速度与精度"),
            ("u2netp / silueta",      "轻量快速，适合批量处理"),
            ("u2net_human_seg",       "人像抠图专用"),
            ("isnet-anime",           "动漫角色，高精度"),
            ("birefnet-portrait",     "人像，边缘最精细"),
            ("birefnet-general",      "通用高精度，速度较慢"),
        ]:
            f = tk.Frame(win, bg=BG)
            f.pack(anchor="w", padx=24)
            tk.Label(f, text=f"• {label}", bg=BG, fg=YEL,
                     font=("Consolas", 9), width=26, anchor="w").pack(side="left")
            tk.Label(f, text=desc, bg=BG, fg=FG,
                     font=("Segoe UI", 9)).pack(side="left")

        ttk.Separator(win, orient="horizontal").pack(fill="x", padx=16, pady=8)

        # ── 关于 / 捐助 ──
        section(win, "❤  关于 & 支持")
        para(win, "本程序 GUI 版本 fork 自 danielgatis/rembg（MIT License），由 singmj 添加图形界面及 Windows 安装包。")
        para(win, "技术支持邮件：singmj@163.com", SUB)

        btn_frame = tk.Frame(win, bg=BG)
        btn_frame.pack(pady=(6, 4))

        def open_url(url):
            import webbrowser
            webbrowser.open(url)

        # tk.Button(
        #     btn_frame, text="☕  Buy Me a Coffee（原作者）",
        #     bg="#f9e2af", fg="#1e1e2e", font=("Segoe UI", 9, "bold"),
        #     relief="flat", padx=10, pady=4, cursor="hand2",
        #     command=lambda: open_url("https://www.buymeacoffee.com/danielgatis")
        # ).pack(side="left", padx=(0, 10))

        # tk.Button(
        #     btn_frame, text="⚡  爱发电支持 GUI 维护",
        #     bg="#a6e3a1", fg="#1e1e2e", font=("Segoe UI", 9, "bold"),
        #     relief="flat", padx=10, pady=4, cursor="hand2",
        #     command=lambda: open_url("https://afdian.com/a/singmj")
        # ).pack(side="left")

        ttk.Separator(win, orient="horizontal").pack(fill="x", padx=16, pady=8)

        ttk.Button(win, text="关闭", command=win.destroy).pack(pady=(0, 14))

        win.update_idletasks()
        w, h = win.winfo_reqwidth(), win.winfo_reqheight()
        x = self.winfo_x() + (self.winfo_width() - w) // 2
        y = self.winfo_y() + (self.winfo_height() - h) // 2
        win.geometry(f"{w}x{h}+{x}+{y}")
        win.deiconify()
        win.lift()
        win.focus_set()

    def _on_alpha_toggle(self):
        state = "normal" if self._alpha_var.get() else "disabled"
        self._erode_spin.config(state=state)
        self._fg_spin.config(state=state)
        self._bg_spin.config(state=state)

    def _on_gpu_toggle(self):
        self.use_gpu = self._gpu_var.get()
        self.provider = "CUDAExecutionProvider" if self.use_gpu else "CPUExecutionProvider"
        self._mode_lbl.config(text=self._mode_text())
        self._invalidate_session()
        self._status_var.set(f"Switched to {'GPU' if self.use_gpu else 'CPU'} mode.")

    def _invalidate_session(self):
        self._session = None
        self._cached_model = None

    # ------------------------------------------------------------------
    # Drag and drop (Windows TkinterDnD not always available; graceful fallback)

    def _setup_dnd(self):
        try:
            self._in_canvas.drop_target_register("DND_Files")  # type: ignore
            self._in_canvas.dnd_bind("<<Drop>>", self._on_drop)  # type: ignore
        except (AttributeError, tk.TclError):
            pass

    def _on_drop(self, event):
        path = event.data.strip("{}")
        self._load_input(Path(path))

    # ------------------------------------------------------------------
    # Batch processing

    def _batch_dir(self):
        """Batch process all images in a selected directory."""
        src = filedialog.askdirectory(title="选择输入目录")
        if not src:
            return
        src_path = Path(src)
        exts = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tiff"}
        files = [f for f in src_path.iterdir() if f.suffix.lower() in exts]
        if not files:
            messagebox.showinfo("批处理", "目录中没有找到图片文件。")
            return

        out_dir = src_path / "p_out"
        out_dir.mkdir(exist_ok=True)

        self._run_btn.config(state="disabled")
        self._save_btn.config(state="disabled")
        self._status_var.set(f"批处理中… 共 {len(files)} 张图片，输出到 p_out/")
        self._progress.config(mode="determinate", maximum=len(files), value=0)
        self._progress.start(0)
        threading.Thread(
            target=self._batch_worker,
            args=(files, out_dir),
            daemon=True
        ).start()

    def _batch_worker(self, files: list, out_dir: Path):
        try:
            from rembg import new_session, remove

            model_name = self._model_var.get()
            use_alpha  = self._alpha_var.get()
            only_mask  = self._mask_var.get()
            erode = self._erode_var.get()
            fg    = self._fg_var.get()
            bg_th = self._bg_var.get()
            providers = (
                ["CUDAExecutionProvider", "CPUExecutionProvider"]
                if self.use_gpu else ["CPUExecutionProvider"]
            )

            if self._session is None or self._cached_model != model_name:
                print(f"[batch] loading model '{model_name}'...")
                self._session = new_session(model_name, providers=providers)
                self._cached_model = model_name

            suffix = "_mask.png" if only_mask else "_nobg.png"
            t_start = time.perf_counter()

            for i, fpath in enumerate(files, 1):
                self.after(0, lambda i=i, n=len(files), f=fpath.name:
                    self._status_var.set(f"[{i}/{n}] {f}"))
                with open(fpath, "rb") as fp:
                    data = fp.read()
                result = remove(
                    data,
                    session=self._session,
                    only_mask=only_mask,
                    alpha_matting=use_alpha,
                    alpha_matting_foreground_threshold=fg if use_alpha else 240,
                    alpha_matting_background_threshold=bg_th if use_alpha else 10,
                    alpha_matting_erode_size=erode if use_alpha else 10,
                )
                out_path = out_dir / (fpath.stem + suffix)
                out_path.write_bytes(result)
                print(f"[batch] {i}/{len(files)}  {fpath.name} -> {out_path.name}")
                self.after(0, lambda v=i: self._progress.config(value=v))

            dt = time.perf_counter() - t_start
            msg = f"批处理完成 ✓  {len(files)} 张  {dt:.1f}s  输出: {out_dir}"
            self.after(0, lambda m=msg: self._batch_done(m))
        except Exception as e:
            msg = str(e)
            self.after(0, lambda m=msg: self._on_error(m))

    def _batch_done(self, msg: str):
        self._progress.stop()
        self._progress.config(mode="indeterminate", value=0)
        self._run_btn.config(state="normal" if self._input_path else "disabled")
        self._status_var.set(msg)
        print(msg)

    # ------------------------------------------------------------------
    # Parameter grid search

    def _param_search(self):
        """Popup to configure and launch a parameter grid search on the current image."""
        if not self._input_path:
            messagebox.showinfo("参数网格搜索", "请先打开一张图片。")
            return

        win = tk.Toplevel(self)
        win.title("参数网格搜索")
        win.configure(bg="#1e1e2e")
        win.resizable(False, False)
        win.transient(self)
        win.withdraw()

        BG, FG, ACC = "#1e1e2e", "#cdd6f4", "#89b4fa"
        BG2 = "#181825"

        def lbl(parent, text, **kw):
            return tk.Label(parent, text=text, bg=BG, fg=FG,
                            font=("Segoe UI", 9), **kw)

        tk.Label(win, text="参数网格搜索", bg=BG, fg=ACC,
                 font=("Segoe UI", 12, "bold")).pack(pady=(14, 4))
        tk.Label(win, text=f"图片: {self._input_path.name}", bg=BG, fg="#6c7086",
                 font=("Segoe UI", 9)).pack()

        grid_f = tk.Frame(win, bg=BG)
        grid_f.pack(padx=20, pady=10)

        def range_row(parent, row_idx, label, lo_def, hi_def, step_def):
            tk.Label(parent, text=label, bg=BG, fg=FG,
                     font=("Segoe UI", 9), width=12, anchor="w").grid(
                row=row_idx, column=0, padx=(0,8), pady=3, sticky="w")
            lo_v, hi_v, st_v = tk.IntVar(value=lo_def), tk.IntVar(value=hi_def), tk.IntVar(value=step_def)
            for col, (v, ltext) in enumerate([(lo_v,"从"),(hi_v,"到"),(st_v,"步长")], start=1):
                tk.Label(parent, text=ltext, bg=BG, fg="#6c7086",
                         font=("Segoe UI", 8)).grid(row=row_idx, column=col*2-1, sticky="e")
                ttk.Spinbox(parent, from_=0, to=255, width=5,
                            textvariable=v).grid(row=row_idx, column=col*2, padx=(2,8))
            return lo_v, hi_v, st_v

        hdr = tk.Frame(win, bg=BG)
        hdr.pack()
        for col, t in enumerate(["参数","从","","到","","步长",""]):
            tk.Label(hdr, text=t, bg=BG, fg="#6c7086",
                     font=("Segoe UI", 8, "bold")).grid(row=0, column=col, padx=4)

        erode_lo, erode_hi, erode_st = range_row(grid_f, 0, "Erode (0-40)",  0, 20, 5)
        fg_lo,    fg_hi,    fg_st    = range_row(grid_f, 1, "FG (0-255)",  200, 255, 20)
        bg_lo,    bg_hi,    bg_st    = range_row(grid_f, 2, "BG (0-255)",    0,  30, 10)

        out_f = tk.Frame(win, bg=BG)
        out_f.pack(padx=20, pady=(0,8))
        tk.Label(out_f, text="输出目录:", bg=BG, fg=FG,
                 font=("Segoe UI", 9)).pack(side="left")
        out_var = tk.StringVar(value=str(self._input_path.parent / "p_out"))
        tk.Entry(out_f, textvariable=out_var, width=36,
                 bg=BG2, fg=FG, insertbackground=FG,
                 relief="flat").pack(side="left", padx=(4,4))
        ttk.Button(out_f, text="浏览",
                   command=lambda: out_var.set(
                       filedialog.askdirectory() or out_var.get())
                   ).pack(side="left")

        self._search_status = tk.StringVar(value="就绪")
        tk.Label(win, textvariable=self._search_status, bg=BG, fg="#a6e3a1",
                 font=("Consolas", 8)).pack(pady=(0, 4))

        btn_f = tk.Frame(win, bg=BG)
        btn_f.pack(pady=(0, 14))

        start_btn = ttk.Button(btn_f, text="▶ 开始搜索", command=lambda: _start())
        start_btn.pack(side="left", padx=(0, 8))
        ttk.Button(btn_f, text="关闭", command=win.destroy).pack(side="left")

        win.update_idletasks()
        w, h = win.winfo_reqwidth(), win.winfo_reqheight()
        x = self.winfo_x() + (self.winfo_width() - w) // 2
        y = self.winfo_y() + (self.winfo_height() - h) // 2
        win.geometry(f"{w}x{h}+{x}+{y}")
        win.deiconify()
        win.lift()
        win.focus_set()

        def _start():
            import itertools

            def _range(lo, hi, st):
                lo, hi, st = lo.get(), hi.get(), max(1, st.get())
                vals = list(range(lo, hi + 1, st))
                if hi not in vals:
                    vals.append(hi)
                return vals

            erodes = _range(erode_lo, erode_hi, erode_st)
            fgs    = _range(fg_lo,    fg_hi,    fg_st)
            bgs    = _range(bg_lo,    bg_hi,    bg_st)
            combos = list(itertools.product(erodes, fgs, bgs))
            total  = len(combos)
            if total > 200:
                if not messagebox.askyesno("确认",
                    f"共 {total} 种组合，可能需要较长时间。继续？"):
                    return

            out_dir = Path(out_var.get())
            out_dir.mkdir(parents=True, exist_ok=True)
            start_btn.config(state="disabled")
            self._search_status.set(f"运行中… 0/{total}")

            threading.Thread(
                target=self._param_search_worker,
                args=(combos, out_dir, self._search_status, start_btn, win),
                daemon=True
            ).start()

    def _param_search_worker(
        self, combos: list, out_dir: Path,
        status_var: tk.StringVar, start_btn, win
    ):
        try:
            from rembg import new_session, remove

            model_name = self._model_var.get()
            providers  = (
                ["CUDAExecutionProvider", "CPUExecutionProvider"]
                if self.use_gpu else ["CPUExecutionProvider"]
            )
            if self._session is None or self._cached_model != model_name:
                self._session = new_session(model_name, providers=providers)
                self._cached_model = model_name

            with open(self._input_path, "rb") as fp:
                data = fp.read()

            total = len(combos)
            t0 = time.perf_counter()
            for i, (erode, fg, bg_th) in enumerate(combos, 1):
                msg = f"[{i}/{total}] erode={erode} fg={fg} bg={bg_th}"
                self.after(0, lambda m=msg: status_var.set(m))
                print(msg)

                result = remove(
                    data,
                    session=self._session,
                    alpha_matting=True,
                    alpha_matting_foreground_threshold=fg,
                    alpha_matting_background_threshold=bg_th,
                    alpha_matting_erode_size=erode,
                )
                fname = f"e{erode:02d}_fg{fg:03d}_bg{bg_th:03d}.png"
                (out_dir / fname).write_bytes(result)

            dt = time.perf_counter() - t0
            done_msg = f"完成 ✓  {total} 张  {dt:.1f}s  → {out_dir}"
            print(done_msg)
            self.after(0, lambda m=done_msg: status_var.set(m))
            self.after(0, lambda: start_btn.config(state="normal"))
        except Exception as e:
            msg = str(e)
            self.after(0, lambda m=msg: status_var.set(f"错误: {m}"))
            self.after(0, lambda: start_btn.config(state="normal"))

    # ------------------------------------------------------------------

    def _browse_input(self):
        path = filedialog.askopenfilename(
            title="Select image",
            filetypes=[("Image files", "*.png *.jpg *.jpeg *.webp *.bmp *.tiff"), ("All files", "*.*")]
        )
        if path:
            self._load_input(Path(path))

    def _load_input(self, path: Path):
        try:
            img = Image.open(path)
            self._input_path = path
            self._output_image = None
            self._show_image(self._in_canvas, img)
            self._clear_canvas(self._out_canvas)
            self._run_btn.config(state="normal")
            self._save_btn.config(state="disabled")
            self._status_var.set(f"Loaded: {path.name}  ({img.width}×{img.height})")
        except Exception as e:
            messagebox.showerror("Error", f"Cannot open image:\n{e}")

    # ------------------------------------------------------------------

    def _run(self):
        if not self._input_path:
            return
        self._run_btn.config(state="disabled")
        self._save_btn.config(state="disabled")
        self._status_var.set("Processing… please wait.")
        self._progress.start(10)
        threading.Thread(target=self._worker, daemon=True).start()

    def _log(self, msg: str):
        """Print to stdout and update status bar (thread-safe via after)."""
        print(msg)
        self.after(0, lambda m=msg: self._status_var.set(m))

    def _worker(self):
        try:
            from rembg import new_session, remove

            t_total = time.perf_counter()
            model_name = self._model_var.get()
            use_alpha = self._alpha_var.get()
            only_mask = self._mask_var.get()
            backend = "GPU" if self.use_gpu else "CPU"

            print(f"\n{'='*50}")
            print(f"[rembg] model={model_name}  backend={backend}")
            print(f"[rembg] alpha_matting={use_alpha}  only_mask={only_mask}")
            if use_alpha:
                print(f"[rembg] erode={self._erode_var.get()}  fg={self._fg_var.get()}  bg={self._bg_var.get()}")

            # ---- 1. load model ----
            if self._session is None or self._cached_model != model_name:
                self._log(f"[1/3] Loading model '{model_name}'...")
                t0 = time.perf_counter()
                import onnxruntime as ort
                providers = (
                    ["CUDAExecutionProvider", "CPUExecutionProvider"]
                    if self.use_gpu
                    else ["CPUExecutionProvider"]
                )
                self._session = new_session(model_name, providers=providers)
                self._cached_model = model_name
                dt = time.perf_counter() - t0
                print(f"[rembg] model loaded in {dt:.2f}s")
            else:
                print(f"[rembg] reusing cached session for '{model_name}'")

            # ---- 2. read file ----
            with open(self._input_path, "rb") as f:
                data = f.read()
            img_size = Image.open(io.BytesIO(data)).size
            print(f"[rembg] input size: {img_size[0]}x{img_size[1]}  file: {len(data)//1024}KB")

            # ---- 3. inference ----
            self._log(f"[2/3] Running inference ({backend})...")
            t0 = time.perf_counter()
            result_bytes = remove(
                data,
                session=self._session,
                only_mask=only_mask,
                alpha_matting=use_alpha,
                alpha_matting_foreground_threshold=self._fg_var.get() if use_alpha else 240,
                alpha_matting_background_threshold=self._bg_var.get() if use_alpha else 10,
                alpha_matting_erode_size=self._erode_var.get() if use_alpha else 10,
            )
            dt_infer = time.perf_counter() - t0
            print(f"[rembg] inference done in {dt_infer:.2f}s")

            # ---- 4. decode output ----
            self._log("[3/3] Decoding output...")
            t0 = time.perf_counter()
            mode = "L" if only_mask else "RGBA"
            self._output_image = Image.open(io.BytesIO(result_bytes)).convert(mode)
            dt_decode = time.perf_counter() - t0

            dt_total = time.perf_counter() - t_total
            print(f"[rembg] decode: {dt_decode:.2f}s")
            print(f"[rembg] TOTAL:  {dt_total:.2f}s")
            print(f"{'='*50}")

            self.after(0, lambda a=dt_infer, b=dt_total: self._on_done(a, b))
        except Exception as e:
            msg = str(e)
            self.after(0, lambda m=msg: self._on_error(m))

    def _on_done(self, dt_infer: float = 0.0, dt_total: float = 0.0):
        self._progress.stop()
        self._show_image(self._out_canvas, self._output_image)
        self._run_btn.config(state="normal")
        self._save_btn.config(state="normal")
        backend = "GPU" if self.use_gpu else "CPU"
        self._status_var.set(
            f"Done ✓  inference {dt_infer:.1f}s  total {dt_total:.1f}s  [{backend}]  —  Click 'Save Output…' to export."
        )

    def _on_error(self, msg: str):
        self._progress.stop()
        self._run_btn.config(state="normal")
        self._status_var.set(f"Error: {msg}")
        messagebox.showerror("Processing error", msg)

    # ------------------------------------------------------------------

    def _save_output(self):
        if not self._output_image:
            return
        suffix = "_mask.png" if self._mask_var.get() else "_nobg.png"
        default_name = (self._input_path.stem + suffix) if self._input_path else "output.png"
        path = filedialog.asksaveasfilename(
            title="Save output image",
            defaultextension=".png",
            initialfile=default_name,
            filetypes=[("PNG", "*.png"), ("All files", "*.*")]
        )
        if path:
            self._output_image.save(path)
            self._status_var.set(f"Saved: {path}")

    # ------------------------------------------------------------------

    def _show_image(self, canvas: tk.Canvas, img: Image.Image):
        thumb = img.copy()
        thumb.thumbnail(THUMB_SIZE, Image.LANCZOS)

        # Checkerboard background for transparency
        bg = self._checker(thumb.width, thumb.height)
        if thumb.mode == "RGBA":
            bg.paste(thumb, mask=thumb.split()[3])
        else:
            bg.paste(thumb)

        photo = ImageTk.PhotoImage(bg)
        canvas._photo = photo  # keep reference
        w, h = canvas.winfo_width() or THUMB_SIZE[0], canvas.winfo_height() or THUMB_SIZE[1]
        canvas.delete("all")
        canvas.create_image(w // 2, h // 2, anchor="center", image=photo)

    def _clear_canvas(self, canvas: tk.Canvas):
        canvas.delete("all")
        canvas._photo = None  # type: ignore

    def _checker(self, w: int, h: int, size: int = 12) -> Image.Image:
        bg = Image.new("RGB", (w, h), (200, 200, 200))
        for y in range(0, h, size):
            for x in range(0, w, size):
                if (x // size + y // size) % 2 == 0:
                    for py in range(y, min(y + size, h)):
                        for px in range(x, min(x + size, w)):
                            bg.putpixel((px, py), (240, 240, 240))
        return bg


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Rembg GUI")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--cpu", action="store_true", help="Force CPU mode")
    group.add_argument("--gpu", action="store_true", help="Force GPU mode (errors if unavailable)")
    args = parser.parse_args()

    app = RembgGUI(force_cpu=args.cpu, force_gpu=args.gpu)
    app.mainloop()


if __name__ == "__main__":
    main()
