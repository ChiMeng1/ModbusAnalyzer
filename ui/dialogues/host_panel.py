import tkinter as tk
from tkinter import ttk, messagebox
from core.host_engine import HostEngine

class HostPanel(tk.Toplevel):
    def __init__(self, parent, app):
        super().__init__(parent, bg='#0B0C10')
        self.app = app
        self.title("主机模式面板")
        self.geometry("600x400")
        self.host_engine = HostEngine(app.reader)

        # 配置列表 Treeview
        cols = ('从站地址', '功能码', '起始地址', '数量', '格式', '状态')
        self.tree = ttk.Treeview(self, columns=cols, show='headings')
        for c in cols:
            self.tree.heading(c, text=c)
            self.tree.column(c, width=80)
        self.tree.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # 控制区
        ctrl = ttk.Frame(self)
        ctrl.pack(fill=tk.X, padx=5, pady=5)
        ttk.Button(ctrl, text="添加请求", command=self._add_request_dialog).pack(side=tk.LEFT, padx=3)
        ttk.Button(ctrl, text="删除请求", command=self._delete_request).pack(side=tk.LEFT, padx=3)
        ttk.Button(ctrl, text="启动", command=self._start).pack(side=tk.LEFT, padx=3)
        ttk.Button(ctrl, text="停止", command=self._stop).pack(side=tk.LEFT, padx=3)

        # 实时数据显示区（可选）
        self.result_text = tk.Text(self, height=6, bg='#1F2833', fg='#C5C6C7', state='disabled')
        self.result_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        self._request_list = []  # 存储配置项与结果关联

    def _add_request_dialog(self):
        # 简单对话框，需用户输入
        dlg = tk.Toplevel(self, bg='#0B0C10')
        dlg.title("添加 Modbus 请求")
        dlg.geometry("300x250")

        ttk.Label(dlg, text="从站地址 (1-247):").pack(pady=5)
        addr_entry = ttk.Entry(dlg, width=10)
        addr_entry.pack()

        ttk.Label(dlg, text="功能码 (03/04/06):").pack(pady=5)
        func_entry = ttk.Entry(dlg, width=10)
        func_entry.insert(0, "03")
        func_entry.pack()

        ttk.Label(dlg, text="起始地址 (0x??):").pack(pady=5)
        start_entry = ttk.Entry(dlg, width=10)
        start_entry.pack()

        ttk.Label(dlg, text="寄存器数量:").pack(pady=5)
        count_entry = ttk.Entry(dlg, width=10)
        count_entry.pack()

        ttk.Label(dlg, text="显示格式:").pack(pady=5)
        fmt_combo = ttk.Combobox(dlg, values=['UINT16','INT16','HEX','FLOAT32_ABCD','ASCII'], state='readonly', width=15)
        fmt_combo.current(0)
        fmt_combo.pack()

        def save():
            try:
                addr = int(addr_entry.get())
                func = int(func_entry.get())
                start = int(start_entry.get(), 16) if start_entry.get().startswith('0x') else int(start_entry.get())
                count = int(count_entry.get())
                fmt = fmt_combo.get()
            except ValueError:
                messagebox.showerror("错误", "格式有误")
                return

            item_id = self.tree.insert('', tk.END, values=(addr, f"0x{func:02X}", f"0x{start:04X}", count, fmt, "停止"))
            self._request_list.append({
                'id': item_id,
                'addr': addr, 'func': func, 'start': start, 'count': count,
                'fmt': fmt, 'callback': None
            })
            dlg.destroy()

        ttk.Button(dlg, text="添加", command=save).pack(pady=15)

    def _delete_request(self):
        sel = self.tree.selection()
        if sel:
            for s in sel:
                self.tree.delete(s)
            # 同时从 _request_list 中移除对应项
            self._request_list = [r for r in self._request_list if r['id'] not in sel]

    def _start(self):
        self.host_engine.start()
        # 为每个请求项注册主机请求和回调
        for req in self._request_list:
            def make_callback(item_id):
                def cb(result):
                    # 将结果显示在右侧或下方
                    self.app.root.after(0, self._update_result, item_id, result)
                return cb
            req_id = self.host_engine.add_request(
                req['addr'], req['func'], req['start'], req['count'],
                callback=make_callback(req['id'])
            )
            self.tree.item(req['id'], values=(req['addr'], f"0x{req['func']:02X}",
                                             f"0x{req['start']:04X}", req['count'],
                                             req['fmt'], "运行中"))
        messagebox.showinfo("提示", "主机模式已启动")

    def _stop(self):
        self.host_engine.stop()
        for req in self._request_list:
            self.tree.item(req['id'], values=(... , "停止"))
        messagebox.showinfo("提示", "主机模式已停止")

    def _update_result(self, item_id, result):
        vals = result['values']
        # 查找对应的 fmt
        for r in self._request_list:
            if r['id'] == item_id:
                fmt = r['fmt']
                break
        else:
            fmt = 'UINT16'
        from core.data_converter import convert_values
        conv = convert_values(vals, fmt)
        self.result_text.configure(state='normal')
        self.result_text.insert(tk.END, f"[{result['timestamp']}] {conv}\n")
        self.result_text.see(tk.END)
        self.result_text.configure(state='disabled')