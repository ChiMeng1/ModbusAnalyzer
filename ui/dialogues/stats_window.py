import tkinter as tk
from tkinter import ttk, filedialog, messagebox

class StatsWindow(tk.Toplevel):
    def __init__(self, parent, app):
        super().__init__(parent, bg='#0B0C10')
        self.app = app
        self.title("寄存器统计")
        self.geometry("1050x450")
        cols = ('地址','功能码','次数','最后值','最小值','最大值','平均值','变化','最后时间')
        self.tree = ttk.Treeview(self, columns=cols, show='headings')
        for c in cols: self.tree.heading(c, text=c); self.tree.column(c, width=100)
        self.tree.pack(fill=tk.BOTH, expand=True)
        ttk.Button(self, text="导出CSV", command=self._save).pack(pady=5)
        self._refresh()

    def _refresh(self):
        if not self.winfo_exists(): return
        for row in self.tree.get_children(): self.tree.delete(row)
        for d in self.app.stats.get_all(): self.tree.insert('', tk.END, values=d)
        self.after(2000, self._refresh)

    def _save(self):
        file = filedialog.asksaveasfilename(defaultextension=".csv")
        if not file: return
        with open(file, 'w') as f:
            f.write("地址,功能码,次数,最后值,最小值,最大值,平均值,变化,最后时间\n")
            for row_id in self.tree.get_children():
                f.write(','.join(str(v) for v in self.tree.item(row_id)['values']) + '\n')
        messagebox.showinfo("保存", "统计已保存")