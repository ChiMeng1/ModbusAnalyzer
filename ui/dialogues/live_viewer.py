import tkinter as tk
from tkinter import ttk
from core.data_converter import convert_values, get_register_count

class LiveViewer(tk.Toplevel):
    def __init__(self, parent, app):
        super().__init__(parent, bg='#0B0C10')
        self.app = app
        self.title("寄存器实时数值")
        self.geometry("400x350")
        ttk.Label(self, text="地址(0x??):").pack(pady=5)
        self.ae = ttk.Entry(self, width=15); self.ae.pack()
        ttk.Label(self, text="功能码(0x??):").pack(pady=5)
        self.fe = ttk.Entry(self, width=15); self.fe.insert(0, "03"); self.fe.pack()
        ttk.Label(self, text="格式:").pack(pady=5)
        self.fmt = ttk.Combobox(self, values=['UINT16','INT16','HEX','BINARY','ASCII','FLOAT32_ABCD','FLOAT32_CDAB'], state='readonly', width=20)
        self.fmt.current(0); self.fmt.pack()
        self.result = tk.StringVar(value="等待...")
        ttk.Label(self, textvariable=self.result, font=('Consolas',14), foreground='#66BB6A').pack(pady=20)
        self._refresh()

    def _refresh(self):
        if not self.winfo_exists(): return
        try:
            a = int(self.ae.get(),16) if self.ae.get().startswith('0x') else int(self.ae.get())
            f = int(self.fe.get(),16) if self.fe.get().startswith('0x') else int(self.fe.get())
        except:
            self.result.set("格式错误")
            self.after(1000, self._refresh)
            return
        dtype = self.app.type_config.get((a,f))
        fmt = dtype if dtype else self.fmt.get()
        val = self.app.last_values.get(a)
        if val is None:
            self.result.set("暂无数据")
        else:
            values = [val]
            if get_register_count(fmt) > 1:
                nv = self.app.last_values.get(a+1)
                if nv is not None: values.append(nv)
            try:
                self.result.set(convert_values(values, fmt).strip())
            except Exception as e:
                self.result.set(f"错误: {e}")
        self.after(1000, self._refresh)