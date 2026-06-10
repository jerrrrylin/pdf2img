import os
import sys
import threading
import tkinter as tk
from tkinter import ttk, messagebox
from pathlib import Path

try:
    import fitz
except ImportError:
    print("正在安装 PyMuPDF...")
    os.system(f'"{sys.executable}" -m pip install PyMuPDF -q')
    import fitz

try:
    import windnd
except ImportError:
    print("正在安装 windnd...")
    os.system(f'"{sys.executable}" -m pip install windnd -q')
    import windnd


class PDF2ImgApp:
    def __init__(self, root):
        self.root = root
        self.root.title("PDF 转图片工具")
        self.root.geometry("500x400")
        self.root.resizable(True, True)
        self.root.configure(bg="#f5f5f5")

        self.is_processing = False

        # 拖放区域
        self.drop_frame = tk.Frame(
            root, bg="#e8f4fd", relief="groove", bd=2, height=120
        )
        self.drop_frame.pack(fill="x", padx=15, pady=(15, 5))
        self.drop_frame.pack_propagate(False)

        self.drop_label = tk.Label(
            self.drop_frame,
            text="将 PDF 文件拖拽到这里\n支持同时拖入多个文件",
            font=("Microsoft YaHei", 14),
            bg="#e8f4fd",
            fg="#2196F3",
        )
        self.drop_label.pack(expand=True)

        # 进度条
        self.progress = ttk.Progressbar(root, mode="determinate")
        self.progress.pack(fill="x", padx=15, pady=5)

        # 日志区域
        log_label = tk.Label(
            root, text="转换日志：", font=("Microsoft YaHei", 9), bg="#f5f5f5", anchor="w"
        )
        log_label.pack(fill="x", padx=15)

        log_frame = tk.Frame(root)
        log_frame.pack(fill="both", expand=True, padx=15, pady=(0, 15))

        self.log_text = tk.Text(
            log_frame, font=("Consolas", 9), state="disabled", wrap="word", bg="#fafafa"
        )
        scrollbar = tk.Scrollbar(log_frame, command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        self.log_text.pack(fill="both", expand=True)

        # 绑定拖放
        windnd.hook_dropfiles(root, func=self.on_drop)

        self.log("工具已就绪，请拖入 PDF 文件。")

    def log(self, msg):
        self.log_text.configure(state="normal")
        self.log_text.insert("end", msg + "\n")
        self.log_text.see("end")
        self.log_text.configure(state="disabled")

    def on_drop(self, files):
        if self.is_processing:
            return

        # windnd 传过来是 bytes 列表
        paths = []
        for f in files:
            p = f.decode("gbk") if isinstance(f, bytes) else str(f)
            if p.lower().endswith(".pdf"):
                paths.append(p)

        if not paths:
            self.log("未检测到 PDF 文件，请拖入 PDF 文件。")
            return

        threading.Thread(target=self.process_files, args=(paths,), daemon=True).start()

    def process_files(self, paths):
        self.is_processing = True
        self.drop_label.configure(text="转换中，请稍候...", fg="#FF9800")

        total = len(paths)
        self.progress["maximum"] = total
        self.progress["value"] = 0

        for idx, pdf_path in enumerate(paths):
            try:
                name = os.path.basename(pdf_path)
                self.log(f"\n正在处理 ({idx+1}/{total}): {name}")

                doc = fitz.open(pdf_path)
                page_count = len(doc)
                base_name = os.path.splitext(name)[0]
                out_dir = os.path.dirname(pdf_path)

                for i, page in enumerate(doc):
                    mat = fitz.Matrix(2, 2)
                    pix = page.get_pixmap(matrix=mat)
                    out_name = f"{base_name}_page_{i+1:02d}.png"
                    out_path = os.path.join(out_dir, out_name)
                    pix.save(out_path)
                    self.log(f"  已保存: {out_name}")

                doc.close()
                self.log(f"完成: {name}（共 {page_count} 页）")

            except Exception as e:
                self.log(f"错误: 处理 {os.path.basename(pdf_path)} 失败 - {e}")

            self.progress["value"] = idx + 1
            self.root.update_idletasks()

        self.log(f"\n全部完成！共处理 {total} 个文件。")
        self.drop_label.configure(
            text="将 PDF 文件拖拽到这里\n支持同时拖入多个文件", fg="#2196F3"
        )
        self.progress["value"] = 0
        self.is_processing = False
        messagebox.showinfo("完成", f"已转换 {total} 个 PDF 文件！")


if __name__ == "__main__":
    root = tk.Tk()
    app = PDF2ImgApp(root)
    root.mainloop()
