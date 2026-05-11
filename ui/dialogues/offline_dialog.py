import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from core.offline_analyzer import OfflineAnalyzer

class OfflineDialog(tk.Toplevel):
    def __init__(self, parent, app):
        super().__init__(parent, bg='#0B0C10')
        self.title("离线数据分析")
        self.geometry("450x200")
        self.app = app
        self.analyzer = OfflineAnalyzer(app.reader)

        ttk.Label(self, text="选择原始数据文件 (.txt/.csv):").pack(pady=5)
        self.file_path = tk.StringVar()
        ttk.Entry(self, textvariable=self.file_path, width=50).pack(padx=10, pady=5)
        ttk.Button(self, text="浏览...", command=self._browse).pack(pady=2)

        frame = ttk.Frame(self)
        frame.pack(pady=5)
        ttk.Label(frame, text="回放速度:").pack(side=tk.LEFT)
        self.speed_var = tk.StringVar(value="1.0")
        speeds = ['1.0 (实时)', '2.0 (2x)', '5.0 (5x)', '0 (最快)']
        ttk.Combobox(frame, textvariable=self.speed_var, values=speeds, width=12, state='readonly').pack(side=tk.LEFT, padx=5)

        self.start_btn = ttk.Button(self, text="开始回放", command=self._start)
        self.start_btn.pack(pady=5)
        self.stop_btn = ttk.Button(self, text="停止", command=self._stop, state='disabled')
        self.stop_btn.pack(pady=5)

    def _browse(self):
        file = filedialog.askopenfilename(filetypes=[("文本文件", "*.txt"), ("CSV files", "*.csv")])
        if file:
            self.file_path.set(file)

    def _start(self):
        path = self.file_path.get()
        if not path:
            messagebox.showerror("错误", "请先选择文件")
            return
        speed_str = self.speed_var.get()
        speed = 0.0
        if speed_str == '0 (最快)':
            speed = 0.0
        else:
            try:
                speed = float(speed_str.split()[0])
            except:
                messagebox.showerror("错误", "速度格式错误")
                return
        self.analyzer.load_and_play(path, speed=speed, interval=0.01)
        self.start_btn.config(state='disabled')
        self.stop_btn.config(state='normal')
        messagebox.showinfo("提示", "回放已开始，数据将注入到分析窗口。")

    def _stop(self):
        self.analyzer.stop()
        self.start_btn.config(state='normal')
        self.stop_btn.config(state='disabled')