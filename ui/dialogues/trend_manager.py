import tkinter as tk
from tkinter import ttk, messagebox, colorchooser

class TrendManagerDialog(tk.Toplevel):
    def __init__(self, parent, app):
        super().__init__(parent, bg='#0B0C10')
        self.title("趋势图管理")
        self.geometry("500x400")
        self.app = app
        self.trend_config = self.app.trend_curves  # 主窗口中的配置列表，每个元素: (addr, func, name, color)

        # 显示列表
        cols = ('名称', '寄存器地址', '功能码', '颜色')
        self.tree = ttk.Treeview(self, columns=cols, show='headings')
        for c in cols:
            self.tree.heading(c, text=c)
            self.tree.column(c, width=100)
        self.tree.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        btn_frame = ttk.Frame(self)
        btn_frame.pack(pady=5)
        ttk.Button(btn_frame, text="添加曲线", command=self._add_curve).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="修改颜色", command=self._edit_color).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="删除曲线", command=self._delete_curve).pack(side=tk.LEFT, padx=5)

        self._refresh_list()

    def _refresh_list(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        for addr, func, name, color in self.trend_config:
            self.tree.insert('', tk.END, values=(name, f"0x{addr:04X}", f"0x{func:02X}", color))

    def _add_curve(self):
        dlg = tk.Toplevel(self, bg='#0B0C10')
        dlg.title("添加趋势曲线")
        dlg.geometry("300x250")

        ttk.Label(dlg, text="寄存器地址 (0x??):").pack(pady=5)
        addr_entry = ttk.Entry(dlg, width=15)
        addr_entry.pack()

        ttk.Label(dlg, text="功能码 (0x??):").pack(pady=5)
        func_entry = ttk.Entry(dlg, width=15)
        func_entry.insert(0, "03")
        func_entry.pack()

        ttk.Label(dlg, text="曲线名称:").pack(pady=5)
        name_entry = ttk.Entry(dlg, width=15)
        name_entry.pack()

        ttk.Label(dlg, text="颜色 (可选):").pack(pady=5)
        color_var = tk.StringVar(value="#66BB6A")
        ttk.Entry(dlg, textvariable=color_var, width=15).pack()
        ttk.Button(dlg, text="选择颜色", command=lambda: self._choose_color(color_var)).pack(pady=3)

        def save():
            try:
                addr = int(addr_entry.get(), 16) if addr_entry.get().startswith('0x') else int(addr_entry.get())
                func = int(func_entry.get(), 16) if func_entry.get().startswith('0x') else int(func_entry.get())
            except ValueError:
                messagebox.showerror("错误", "地址/功能码格式错误")
                return
            name = name_entry.get().strip()
            if not name:
                name = f"0x{addr:04X}:0x{func:02X}"
            color = color_var.get()
            # 检查是否已存在相同组合
            for a, f, n, c in self.trend_config:
                if a == addr and f == func:
                    messagebox.showerror("错误", "该寄存器组合已存在")
                    return
            self.trend_config.append((addr, func, name, color))
            # 同步到趋势图控件
            self.app.trend_canvas.add_curve(name, color)
            self._refresh_list()
            dlg.destroy()

        ttk.Button(dlg, text="添加", command=save).pack(pady=15)

    def _choose_color(self, var):
        color = colorchooser.askcolor(color=var.get(), title="选择曲线颜色")
        if color and color[1]:
            var.set(color[1])

    def _edit_color(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("提示", "请先选中一条曲线")
            return
        idx = self.tree.index(sel[0])
        current_color = self.trend_config[idx][3]
        new_color = colorchooser.askcolor(color=current_color, title="选择新颜色")
        if new_color and new_color[1]:
            addr, func, name, _ = self.trend_config[idx]
            self.trend_config[idx] = (addr, func, name, new_color[1])
            self.app.trend_canvas.curves[name]['color'] = new_color[1]
            self._refresh_list()

    def _delete_curve(self):
        sel = self.tree.selection()
        if not sel:
            return
        for item in sel:
            idx = self.tree.index(item)
            addr, func, name, color = self.trend_config[idx]
            self.app.trend_canvas.remove_curve(name)
            del self.trend_config[idx]
        self._refresh_list()