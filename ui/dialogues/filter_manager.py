import tkinter as tk
from tkinter import ttk, messagebox

class FilterManagerDialog(tk.Toplevel):
    def __init__(self, parent, app):
        super().__init__(parent, bg='#0B0C10')
        self.app = app
        self.title("过滤条件管理")
        self.geometry("450x400")

        tree_frame = ttk.Frame(self)
        tree_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        self.tree = ttk.Treeview(tree_frame, columns=('addr','func'), show='headings', height=10)
        self.tree.heading('addr', text='起始地址'); self.tree.heading('func', text='功能码')
        self.tree.column('addr', width=150); self.tree.column('func', width=150)
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll = ttk.Scrollbar(tree_frame, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set); scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self._refresh()

        btnf = ttk.Frame(self); btnf.pack(pady=5)
        ttk.Button(btnf, text="添加", command=self._add).pack(side=tk.LEFT, padx=5)
        ttk.Button(btnf, text="删除选中", command=self._del).pack(side=tk.LEFT, padx=5)
        ttk.Button(btnf, text="清空", command=lambda: (self.app.filter_keys.clear(), self._refresh())).pack(side=tk.LEFT, padx=5)

        mode_var = tk.StringVar(value=self.app.filter_mode)
        ttk.Radiobutton(self, text="包含", variable=mode_var, value='include').pack(pady=2)
        ttk.Radiobutton(self, text="排除", variable=mode_var, value='exclude').pack(pady=2)
        def apply_mode():
            self.app.filter_mode = mode_var.get()
            self.app._clear_tree()
        ttk.Button(self, text="应用模式", command=apply_mode).pack(pady=5)

    def _refresh(self):
        for row in self.tree.get_children(): self.tree.delete(row)
        for addr, func in sorted(self.app.filter_keys):
            self.tree.insert('', tk.END, values=(f"0x{addr:04X}", f"0x{func:02X}"))

    def _add(self):
        dlg = tk.Toplevel(self, bg='#0B0C10'); dlg.title("添加过滤"); dlg.geometry("220x150")
        ttk.Label(dlg, text="地址(0x??):").pack(pady=5); ae = ttk.Entry(dlg, width=15); ae.pack()
        ttk.Label(dlg, text="功能码(0x??):").pack(pady=5); fe = ttk.Entry(dlg, width=15); fe.pack()
        def save():
            try:
                a = int(ae.get(),16) if ae.get().startswith('0x') else int(ae.get())
                f = int(fe.get(),16) if fe.get().startswith('0x') else int(fe.get())
                self.app.filter_keys.add((a,f)); self._refresh(); dlg.destroy()
            except: messagebox.showerror("错误", "格式错误")
        ttk.Button(dlg, text="确定", command=save).pack(pady=10)

    def _del(self):
        sel = self.tree.selection()
        if sel:
            a_str = self.tree.item(sel, 'values')[0]; f_str = self.tree.item(sel, 'values')[1]
            a = int(a_str,16); f = int(f_str,16)
            self.app.filter_keys.discard((a,f)); self._refresh()