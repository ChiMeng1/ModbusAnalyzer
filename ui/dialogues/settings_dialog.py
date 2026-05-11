import tkinter as tk
from tkinter import ttk
from ui.styles.themes import apply_theme

class SettingsDialog(tk.Toplevel):
    def __init__(self, parent, app):
        super().__init__(parent, bg='#0B0C10')
        self.app = app
        self.title("主题设置")
        self.geometry("300x200")
        ttk.Label(self, text="选择主题:").pack(pady=10)
        self.var = tk.StringVar(value=app.config.get('theme', 'dark'))
        ttk.Radiobutton(self, text="深空黑", variable=self.var, value='dark').pack(pady=3)
        ttk.Radiobutton(self, text="深海蓝", variable=self.var, value='ocean').pack(pady=3)
        ttk.Radiobutton(self, text="暗夜紫", variable=self.var, value='purple').pack(pady=3)
        def apply():
            theme = self.var.get()
            apply_theme(app.style, theme)
            app.config.set('theme', theme)
            self.destroy()
        ttk.Button(self, text="应用", command=apply).pack(pady=15)