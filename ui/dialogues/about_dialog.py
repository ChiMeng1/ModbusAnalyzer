from tkinter import messagebox

def show_about(version):
    messagebox.showinfo("关于", f"ModbusMasterAnalyzer\n版本 {version}\n工业级 Modbus 分析平台")