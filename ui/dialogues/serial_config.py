import tkinter as tk
from tkinter import ttk, messagebox
import serial.tools.list_ports

class SerialConfigDialog(tk.Toplevel):
    def __init__(self, parent, reader, app):
        super().__init__(parent, bg='#0B0C10')
        self.title("串口参数设置")
        self.geometry("400x220")
        self.resizable(False, False)
        self.reader = reader
        self.app = app                      # <-- 保存 app 引用

        ttk.Label(self, text="串口号:").grid(row=0, column=0, sticky='w', padx=10, pady=5)
        port_val = self.app.config.get('port', '')
        self.port_var = tk.StringVar(value=port_val)
        ports = [p.device for p in serial.tools.list_ports.comports()]
        self.port_cb = ttk.Combobox(self, textvariable=self.port_var, width=12, values=ports)
        self.port_cb.grid(row=0, column=1, padx=5)

        ttk.Label(self, text="波特率:").grid(row=1, column=0, sticky='w', padx=10, pady=5)
        self.baud_var = tk.StringVar(value=self.app.config.get('baud', '9600'))
        ttk.Combobox(self, textvariable=self.baud_var, width=8,
                     values=['300','600','1200','2400','4800','9600','19200','38400','57600','115200']).grid(row=1, column=1, padx=5)

        ttk.Label(self, text="数据位:").grid(row=2, column=0, sticky='w', padx=10, pady=5)
        self.data_var = tk.StringVar(value=self.app.config.get('data', '8'))
        ttk.Combobox(self, textvariable=self.data_var, width=4, values=['5','6','7','8'], state='readonly').grid(row=2, column=1, padx=5)

        ttk.Label(self, text="校验:").grid(row=3, column=0, sticky='w', padx=10, pady=5)
        self.par_var = tk.StringVar(value=self.app.config.get('parity', 'N'))
        ttk.Combobox(self, textvariable=self.par_var, width=4, values=['N','E','O'], state='readonly').grid(row=3, column=1, padx=5)

        ttk.Label(self, text="停止位:").grid(row=4, column=0, sticky='w', padx=10, pady=5)
        self.stop_var = tk.StringVar(value=self.app.config.get('stop', '1'))
        ttk.Combobox(self, textvariable=self.stop_var, width=4, values=['1','1.5','2'], state='readonly').grid(row=4, column=1, padx=5)

        def apply():
            self.app.config.set('port', self.port_var.get())
            self.app.config.set('baud', self.baud_var.get())
            self.app.config.set('data', self.data_var.get())
            self.app.config.set('parity', self.par_var.get())
            self.app.config.set('stop', self.stop_var.get())
            if self.reader.running:
                self.reader.close()
                try:
                    self.reader.open(self.port_var.get(), int(self.baud_var.get()),
                                     int(self.data_var.get()), self.par_var.get(),
                                     float(self.stop_var.get()))
                    self.app.sts_lbl.config(text=f"监听中 {self.port_var.get()}", foreground="#66BB6A")
                except Exception as e:
                    messagebox.showerror("错误", str(e))
            self.destroy()
        ttk.Button(self, text="应用（重启串口）", command=apply).grid(row=5, column=0, columnspan=2, pady=15)