import tkinter as tk
from tkinter import ttk, messagebox

class TypeManagerDialog(tk.Toplevel):
    def __init__(self, parent, app):
        super().__init__(parent, bg='#0B0C10')
        self.app = app
        self.title("数据类型配置")
        self.geometry("500x400")

        tree_frame = ttk.Frame(self); tree_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        self.tree = ttk.Treeview(tree_frame, columns=('addr','func','type'), show='headings', height=10)
        self.tree.heading('addr', text='起始地址'); self.tree.heading('func', text='功能码'); self.tree.heading('type', text='类型')
        self.tree.column('addr', width=120); self.tree.column('func', width=100); self.tree.column('type', width=150)
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll = ttk.Scrollbar(tree_frame, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set); scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self._refresh()

        btnf = ttk.Frame(self); btnf.pack(pady=5)
        ttk.Button(btnf, text="添加", command=self._add).pack(side=tk.LEFT, padx=5)
        ttk.Button(btnf, text="删除", command=self._del).pack(side=tk.LEFT, padx=5)
        ttk.Button(btnf, text="清空", command=lambda: (self.app.type_config.clear(), self._refresh())).pack(side=tk.LEFT, padx=5)

    def _refresh(self):
        for row in self.tree.get_children(): self.tree.delete(row)
        for (a,f), d in sorted(self.app.type_config.items()):
            self.tree.insert('', tk.END, values=(f"0x{a:04X}", f"0x{f:02X}", d))

    def _add(self):
        dlg = tk.Toplevel(self, bg='#0B0C10'); dlg.title("添加类型"); dlg.geometry("260x200")
        ttk.Label(dlg, text="地址(0x??):").pack(); ae = ttk.Entry(dlg, width=15); ae.pack()
        ttk.Label(dlg, text="功能码(0x??):").pack(); fe = ttk.Entry(dlg, width=15); fe.pack()
        ttk.Label(dlg, text="类型:").pack(); combo = ttk.Combobox(dlg, values=['UINT16','INT16','HEX','BINARY','ASCII','UINT32_ABCD','UINT32_CDAB','INT32_ABCD','INT32_CDAB','FLOAT32_ABCD','FLOAT32_CDAB'], state='readonly', width=20); combo.current(0); combo.pack()
        def save():
            try:
                a = int(ae.get(),16) if ae.get().startswith('0x') else int(ae.get())
                f = int(fe.get(),16) if fe.get().startswith('0x') else int(fe.get())
                self.app.type_config[(a,f)] = combo.get()
                self._refresh(); dlg.destroy()
            except: messagebox.showerror("错误", "格式错误")
        ttk.Button(dlg, text="保存", command=save).pack(pady=10)

    def _del(self):
        sel = self.tree.selection()
        if sel:
            a = int(self.tree.item(sel, 'values')[0],16); f = int(self.tree.item(sel, 'values')[1],16)
            del self.app.type_config[(a,f)]; self._refresh()