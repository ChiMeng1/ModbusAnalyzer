
import tkinter as tk
from tkinter import ttk, messagebox, filedialog, colorchooser, simpledialog
from datetime import datetime
from ui.dialogues.trend_manager import TrendManagerDialog
import webbrowser

from core.event_bus import event_bus
from core.serial_reader import SerialReader
from core.modbus_protocol import parse_frame, check_crc
from core.data_converter import convert_values
from core.statistics import Statistics
from core.config_manager import ConfigManager
from core.update_checker import check_update
from core.data_recorder import DataRecorder
from core.host_engine import HostEngine

from ui.dialogues.serial_config import SerialConfigDialog
from ui.dialogues.filter_manager import FilterManagerDialog
from ui.dialogues.type_manager import TypeManagerDialog
from ui.dialogues.live_viewer import LiveViewer
from ui.dialogues.stats_window import StatsWindow
from ui.dialogues.settings_dialog import SettingsDialog
from ui.dialogues.about_dialog import show_about
from ui.dialogues.host_panel import HostPanel

from ui.widgets.tooltip import ToolTip
from ui.styles.themes import apply_theme
from ui.dialogues.offline_dialog import OfflineDialog
from ui.widgets.trend_canvas import TrendCanvas
VERSION = "4.0.0"

class MainWindow:
    def __init__(self, root):
        self.root = root
        self.root.title(f"ModbusMasterAnalyzer v{VERSION}")
        self.root.geometry("1350x850")
        self.root.configure(bg='#0B0C10')

        self.config = ConfigManager()
        self.reader = SerialReader()
        self.stats = Statistics()
        self.recorder = DataRecorder()              # 新增数据记录器
        self.host_engine = HostEngine(self.reader)  # 新增主机引擎（仅实例，面板触发）
        self.last_request = {}
        self.last_values = {}
        self.paused = False
        self.notes = {}
        self.type_config = {}
        self.filter_keys = set()
        self.filter_mode = 'include'

        self._load_config()

        self.style = ttk.Style()
        apply_theme(self.style, self.config.get('theme', 'dark'), self.root)

        self._create_menubar()
        self._create_toolbar()
        self._create_widgets()
        self._subscribe_events()
        self._check_updates()

        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
        self.trend_curves = []   # 元素: (addr, func, name, color)

    # ---------- Config ----------
    def _load_config(self):
        self.filter_keys = set(tuple(k) for k in self.config.get('filter_keys', []))
        self.filter_mode = self.config.get('filter_mode', 'include')
        # 还原 notes 和 type_config
        self.notes = {}
        notes_dict = self.config.get('notes', {})
        for k, v in notes_dict.items():
            parts = k.split('_')
            if len(parts) == 2:
                self.notes[(int(parts[0], 16), int(parts[1], 16))] = v
        self.type_config = {}
        type_dict = self.config.get('type_config', {})
        for k, v in type_dict.items():
            parts = k.split('_')
            if len(parts) == 2:
                self.type_config[(int(parts[0], 16), int(parts[1], 16))] = v
        # 加载趋势曲线配置
        trend_data = self.config.get('trend_curves', [])
        self.trend_curves = []
        for item in trend_data:
            try:
                addr = int(item['addr'], 16)
                func = int(item['func'], 16)
                name = item.get('name', f"0x{addr:04X}:0x{func:02X}")
                color = item.get('color', '#66BB6A')
                self.trend_curves.append((addr, func, name, color))
                # 如果趋势图已创建，则添加曲线
                if hasattr(self, 'trend_canvas'):
                    self.trend_canvas.add_curve(name, color)
            except: pass

    def _save_config(self):
        self.config.set('filter_keys', list(self.filter_keys))
        self.config.set('filter_mode', self.filter_mode)
        notes_dict = {}
        for (addr, func), note in self.notes.items():
            notes_dict[f"0x{addr:04X}_0x{func:02X}"] = note
        type_dict = {}
        for (addr, func), dtype in self.type_config.items():
            type_dict[f"0x{addr:04X}_0x{func:02X}"] = dtype
        self.config.set('notes', notes_dict)
        self.config.set('type_config', type_dict)
        self.config.save()
        trend_data = []
        for addr, func, name, color in self.trend_curves:
            trend_data.append({"addr": f"0x{addr:04X}", "func": f"0x{func:02X}", "name": name, "color": color})
        self.config.set('trend_curves', trend_data)

    # ---------- Menubar ----------
    def _create_menubar(self):
        menu_frame = ttk.Frame(self.root)
        menu_frame.pack(side=tk.TOP, fill=tk.X)
        menus = [
            ("文件", self._build_file_menu),
            ("视图", self._build_view_menu),
            ("设置", self._build_settings_menu),
            ("帮助", self._build_help_menu),
        ]
        for text, builder in menus:
            mb = tk.Menubutton(menu_frame, text=text, bg='#1F2833', fg='#C5C6C7',
                               activebackground='#45A29E', activeforeground='black',
                               relief=tk.FLAT, bd=1)
            mb.pack(side=tk.LEFT)
            menu = tk.Menu(mb, tearoff=0, bg='#1F2833', fg='#C5C6C7', activebackground='#45A29E')
            mb.configure(menu=menu)
            builder(menu)
            mb.bind("<Enter>", lambda e, m=mb: self._popup_menu(e, m))

    def _popup_menu(self, event, menubutton):
        menu = menubutton.cget("menu")
        if menu:
            try:
                menu.tk_popup(menubutton.winfo_rootx(), menubutton.winfo_rooty() + menubutton.winfo_height())
            except: pass

    def _build_file_menu(self, menu):
        menu.add_command(label="保存项目配置", command=self._save_config)
        menu.add_command(label="加载项目配置", command=self._load_config_dialog)
        menu.add_separator()
        menu.add_command(label="保存原始数据", command=self._save_raw)
        menu.add_command(label="保存解析数据(CSV)", command=self._save_parsed)
        menu.add_command(label="保存统计数据(CSV)", command=self._save_stats)
        menu.add_separator()
        menu.add_command(label="清空原始数据", command=self._clear_raw)
        menu.add_command(label="清空解析表格", command=self._clear_tree)
        menu.add_command(label="清空统计数据", command=self._clear_stats)
        menu.add_separator()
        menu.add_command(label="退出", command=self.root.quit)
        menu.add_command(label="导出备注列表 (CSV)", command=self._save_notes_list)

    def _build_view_menu(self, menu):
        menu.add_command(label="串口配置", command=lambda: SerialConfigDialog(self.root, self.reader, self))
        menu.add_command(label="过滤条件管理", command=lambda: FilterManagerDialog(self.root, self))
        menu.add_command(label="数据类型配置", command=lambda: TypeManagerDialog(self.root, self))
        menu.add_command(label="寄存器实时查看", command=lambda: LiveViewer(self.root, self))
        menu.add_command(label="统计窗口", command=lambda: StatsWindow(self.root, self))
        menu.add_command(label="主机模式", command=lambda: HostPanel(self.root, self))
        menu.add_command(label="离线数据分析", command=lambda: OfflineDialog(self.root, self))

    def _build_settings_menu(self, menu):
        menu.add_command(label="主题设置", command=lambda: SettingsDialog(self.root, self))
        menu.add_command(label="检查更新", command=self._check_updates)

    def _build_help_menu(self, menu):
        menu.add_command(label="使用说明", command=self._show_help)
        menu.add_command(label="关于", command=lambda: show_about(VERSION))

    def _show_help(self):
        messagebox.showinfo("使用说明", "右键表格查看更多操作。")

    def _check_updates(self):
        def callback(has_update, latest_version, download_url):
            if has_update:
                if messagebox.askyesno("发现新版本", f"新版本 {latest_version} 可用！\n是否打开下载页面？"):
                    webbrowser.open(download_url)
            else:
                messagebox.showinfo("检查更新", "当前已是最新版本。")
        check_update(callback)

    # ---------- Toolbar ----------
    def _create_toolbar(self):
        self.toolbar = ttk.Frame(self.root, style='TFrame')   # 保存为实例变量
        self.toolbar.pack(side=tk.TOP, fill=tk.X, padx=5, pady=5)

        self.btn_config = ttk.Button(self.toolbar, text="⚙️ 配置", width=8, style='Toolbar.TButton',
                                     command=lambda: SerialConfigDialog(self.root, self.reader, self))
        self.btn_config.pack(side=tk.LEFT, padx=2); ToolTip(self.btn_config, "串口参数设置")

        self.btn_connect = ttk.Button(self.toolbar, text="🔌 连接", width=8, style='Toolbar.TButton', command=self._toggle_serial)
        self.btn_connect.pack(side=tk.LEFT, padx=2); ToolTip(self.btn_connect, "打开/关闭串口")

        self.btn_pause = ttk.Button(self.toolbar, text="⏯️ 暂停", width=8, style='Toolbar.TButton', command=self._toggle_pause)
        self.btn_pause.pack(side=tk.LEFT, padx=2); ToolTip(self.btn_pause, "暂停/继续解析")

        self.btn_filter = ttk.Button(self.toolbar, text="🔍 过滤", width=8, style='Toolbar.TButton',
                                     command=lambda: FilterManagerDialog(self.root, self))
        self.btn_filter.pack(side=tk.LEFT, padx=2); ToolTip(self.btn_filter, "过滤条件管理")

        ttk.Separator(self.toolbar, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=5)

        self.btn_stats = ttk.Button(self.toolbar, text="📊 统计", width=8, style='Toolbar.TButton',
                                    command=lambda: StatsWindow(self.root, self))
        self.btn_stats.pack(side=tk.LEFT, padx=2); ToolTip(self.btn_stats, "寄存器统计")

        self.btn_types = ttk.Button(self.toolbar, text="🧩 类型", width=8, style='Toolbar.TButton',
                                    command=lambda: TypeManagerDialog(self.root, self))
        self.btn_types.pack(side=tk.LEFT, padx=2); ToolTip(self.btn_types, "数据类型配置")

        self.btn_live = ttk.Button(self.toolbar, text="🎯 实时", width=8, style='Toolbar.TButton',
                                   command=lambda: LiveViewer(self.root, self))
        self.btn_live.pack(side=tk.LEFT, padx=2); ToolTip(self.btn_live, "寄存器实时查看")

        self.btn_host = ttk.Button(self.toolbar, text="🔗 主机", width=8, style='Toolbar.TButton',
                                   command=lambda: HostPanel(self.root, self))
        self.btn_host.pack(side=tk.LEFT, padx=2); ToolTip(self.btn_host, "主机模式")

        ttk.Separator(self.toolbar, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=5)

        self.btn_clear_raw = ttk.Button(self.toolbar, text="🗑️ 清原始", width=9, style='Toolbar.TButton', command=self._clear_raw)
        self.btn_clear_raw.pack(side=tk.LEFT, padx=2); ToolTip(self.btn_clear_raw, "清空原始数据")

        self.btn_clear_tree = ttk.Button(self.toolbar, text="🗑️ 清表格", width=9, style='Toolbar.TButton', command=self._clear_tree)
        self.btn_clear_tree.pack(side=tk.LEFT, padx=2); ToolTip(self.btn_clear_tree, "清空解析表格")

        self.status_frame = ttk.Frame(self.toolbar)
        self.status_frame.pack(side=tk.RIGHT, padx=5)
        self.sts_lbl = ttk.Label(self.status_frame, text="未连接", foreground="#F44336")
        self.sts_lbl.pack(side=tk.LEFT, padx=3)
        ttk.Label(self.status_frame, text="|", foreground='#45A29E').pack(side=tk.LEFT)
        self.pause_lbl = ttk.Label(self.status_frame, text="运行中", foreground="#66BB6A")
        self.pause_lbl.pack(side=tk.LEFT, padx=3)
        ttk.Separator(self.toolbar, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=5)
        self.btn_offline = ttk.Button(self.toolbar, text="📂 离线", width=8, style='Toolbar.TButton',
                                     command=lambda: OfflineDialog(self.root, self))
        self.btn_offline.pack(side=tk.LEFT, padx=2); ToolTip(self.btn_offline, "离线数据分析（回放历史数据）")
        self.btn_trend = ttk.Button(self.toolbar, text="📈 趋势", width=8, style='Toolbar.TButton',
                                    command=self._toggle_trend)
        self.btn_trend.pack(side=tk.LEFT, padx=2); ToolTip(self.btn_trend, "实时/历史趋势曲线")
        self.btn_trend_mgr = ttk.Button(self.toolbar, text="📋 趋势管理", width=10, style='Toolbar.TButton',
                                        command=lambda: TrendManagerDialog(self.root, self))
        self.btn_trend_mgr.pack(side=tk.LEFT, padx=2); ToolTip(self.btn_trend_mgr, "管理趋势曲线")

    # ---------- Main widgets ----------
    def _create_widgets(self):
        # 发送测试
        tf = ttk.LabelFrame(self.root, text="发送测试 (十六进制)", padding=10)
        tf.pack(fill=tk.X, padx=15, pady=5)
        self.test_ent = ttk.Entry(tf, width=60)
        self.test_ent.pack(side=tk.LEFT, padx=5)
        self.test_ent.insert(0, "01 03 00 00 00 01")
        ttk.Button(tf, text="发送", command=self._send_test).pack(side=tk.LEFT, padx=5)

        # 原始数据
        rawf = ttk.LabelFrame(self.root, text="原始数据 (十六进制流)", padding=10)
        rawf.pack(fill=tk.BOTH, expand=False, padx=15, pady=5)
        self.raw_area = tk.Text(rawf, height=8, state='disabled', wrap='word')
        sb1 = ttk.Scrollbar(rawf, command=self.raw_area.yview)
        self.raw_area.configure(yscrollcommand=sb1.set)
        self.raw_area.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        sb1.pack(side=tk.RIGHT, fill=tk.Y)
        # 趋势图面板（可折叠）
        self.trend_frame = ttk.LabelFrame(self.root, text="实时趋势图（点击展开）", padding=5)
        self.trend_frame.pack(fill=tk.BOTH, expand=False, padx=15, pady=5)
        self.trend_visible = False
        self.trend_canvas = TrendCanvas(self.trend_frame, height=150)
        self.trend_canvas.pack(fill=tk.BOTH, expand=True)
        ttk.Button(self.trend_frame, text="📈 显示/隐藏趋势", command=self._toggle_trend).pack(pady=2)
        self.trend_frame.pack_forget()  # 默认隐藏
        # 解析表格
        tabf = ttk.LabelFrame(self.root, text="Modbus 解析 (右键菜单)", padding=10)
        tabf.pack(fill=tk.BOTH, expand=True, padx=15, pady=5)

        cols = ('时间', '类型', '地址', '功能码', '寄存器起始', '数量', '数据值', '备注', '原始帧')
        self.tree = ttk.Treeview(tabf, columns=cols, show='headings', height=12)
        for c in cols: self.tree.heading(c, text=c)
        self.tree.column('时间', width=120); self.tree.column('类型', width=55)
        self.tree.column('地址', width=45); self.tree.column('功能码', width=60)
        self.tree.column('寄存器起始', width=85); self.tree.column('数量', width=50)
        self.tree.column('数据值', width=230); self.tree.column('备注', width=150)
        self.tree.column('原始帧', width=280)

        sb2 = ttk.Scrollbar(tabf, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb2.set)
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        sb2.pack(side=tk.RIGHT, fill=tk.Y)

        self.tree.bind("<Button-3>", self._on_right_click)
        self.tree.bind("<Double-1>", lambda e: self._copy_column('原始帧'))
  #  --------切换趋势图可见性的方法
    def _toggle_trend(self):
        if self.trend_visible:
            self.trend_frame.pack_forget()
            self.trend_visible = False
        else:
            self.trend_frame.pack(fill=tk.BOTH, expand=False, after=self.raw_area)  # 在原始数据后
            self.trend_visible = True
    # ---------- Event subscriptions ----------
    def _subscribe_events(self):
        event_bus.subscribe('serial_rx', self._on_serial_rx)
        event_bus.subscribe('serial_tx', self._on_serial_tx)
        event_bus.subscribe('serial_error', self._on_serial_error)

    def _on_serial_rx(self, data):
        self._append_raw('RX', data.hex(' ').upper())
        self.reader.buffer += data
        self._process_buffer()

    def _on_serial_tx(self, data):
        self._append_raw('TX', data.hex(' ').upper())

    def _on_serial_error(self, msg):
        self._append_raw('系统', msg)
        self.reader.close()
        self.btn_connect.config(text="🔌 连接")
        self.sts_lbl.config(text="错误断开", foreground="#F44336")

    # ---------- Buffer processing ----------
    def _process_buffer(self):
        if self.paused: return
        while len(self.reader.buffer) >= 4:
            guessed = self._guess_length(self.reader.buffer)
            if guessed and len(self.reader.buffer) >= guessed:
                frame = self.reader.buffer[:guessed]
                if check_crc(frame):
                    parsed = parse_frame(frame)
                    self._add_table_row(parsed)
                    self.reader.buffer = self.reader.buffer[guessed:]
                    continue
            if len(self.reader.buffer) < 6: break
            found = False
            for end in range(6, min(len(self.reader.buffer), 257)):
                frame = self.reader.buffer[:end]
                if check_crc(frame):
                    parsed = parse_frame(frame)
                    self._add_table_row(parsed)
                    self.reader.buffer = self.reader.buffer[end:]
                    found = True
                    break
            if not found:
                if len(self.reader.buffer) > 256:
                    self.reader.buffer = self.reader.buffer[1:]
                else:
                    break

    def _guess_length(self, buffer: bytes) -> int:
        if len(buffer) < 2: return 0
        func = buffer[1]
        if func & 0x80: return 5
        if func in (0x01,0x02,0x03,0x04):
            if len(buffer) == 8: return 8
            if len(buffer) >= 3:
                byte_count = buffer[2]
                return 3 + byte_count + 2 if byte_count else 0
            return 0
        if func in (0x05,0x06): return 8
        if func in (0x0F,0x10):
            if len(buffer) >= 6:
                byte_count = buffer[5] if func == 0x10 else buffer[4]
                return 7 + byte_count + 2
            return 0
        return 0

    # ---------- Table row insertion ----------
    def _add_table_row(self, info):
        if self.paused: return
        if not info.get('valid'):
            ts = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            self.tree.insert('', tk.END, values=(ts, '无效', info.get('address','?'), info.get('function','?'),
                                                '-', '-', '-', '-', info.get('error','')))
            return

        ts = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        addr = info['address']
        func = info['function']
        ftype = info['type']

        if ftype == 'request':
            reg_start = info.get('reg_start')
            reg_count = info.get('reg_count')
            if reg_start is not None:
                self.last_request[(addr, func)] = {'reg_start': reg_start, 'reg_count': reg_count}
        elif ftype in ('response', 'write'):
            lookup = self.last_request.get((addr, func))
            if lookup:
                reg_start = lookup['reg_start']
                reg_count = lookup['reg_count']
                if info['values']:
                    addrs = [reg_start + i for i in range(min(len(info['values']), reg_count or 0))]
                    for a, v in zip(addrs, info['values']):
                        self.last_values[a] = v
                        self.stats.update(a, func, v)
            else:
                reg_start = info.get('reg_start')
                reg_count = info.get('reg_count')
                if info.get('values') and reg_start is not None:
                    for i, v in enumerate(info['values']):
                        a = reg_start + i
                        self.last_values[a] = v
                        self.stats.update(a, func, v)
        else:
            reg_start = None
            reg_count = None

        if reg_start is not None and not self._should_display(reg_start, func):
            return

        val_list = info.get('values', [])
        conv_str = str(val_list) if val_list else '-'
        if reg_start is not None and val_list:
            dtype = self.type_config.get((reg_start, func))
            if dtype:
                try:
                    conv_str = convert_values(val_list, dtype)
                except: pass

        note = self.notes.get((reg_start, func), '') if reg_start is not None else ''

        reg_str = f"0x{reg_start:04X}" if reg_start is not None else '-'
        cnt_str = str(reg_count) if reg_count is not None else '-'
        type_disp = {'request':'请求', 'response':'应答', 'write':'写'}.get(ftype, ftype)

        self.tree.insert('', tk.END, values=(ts, type_disp, addr, f"0x{func:02X}", reg_str, cnt_str,
                                             conv_str, note, info['raw']))

        # ----- 发射数据记录事件 -----
        event_bus.emit('data_record_request', {
            'timestamp': ts,
            'type': type_disp,
            'address': addr,
            'function': func,
            'reg_start': reg_start if reg_start is not None else -1,
            'reg_count': reg_count if reg_count is not None else 0,
            'values': val_list,
            'raw': info.get('raw', '')
        })

        # ----- 实时趋势图更新（安全保护）-----
        # ----- 更新趋势曲线（根据配置列表）-----
        if hasattr(self, 'trend_canvas') and reg_start is not None and val_list:
            for t_addr, t_func, t_name, t_color in self.trend_curves:
                if reg_start == t_addr and func == t_func and val_list:
                    self.trend_canvas.update_curve(t_name, val_list[0] if val_list else 0)

    def _should_display(self, addr, func):
        if not self.filter_keys: return True
        if self.filter_mode == 'include':
            return (addr, func) in self.filter_keys
        else:
            return (addr, func) not in self.filter_keys

    # ---------- Right click menu ----------
    def _on_right_click(self, event):
        item = self.tree.identify_row(event.y)
        if not item: return
        self.tree.selection_set(item)
        vals = self.tree.item(item)['values']
        try:
            addr = int(vals[4], 16) if vals[4].startswith('0x') else None
            func = int(vals[3], 16) if vals[3].startswith('0x') else None
        except: addr = func = None

        menu = tk.Menu(self.root, tearoff=0, bg='#1F2833', fg='#C5C6C7', activebackground='#45A29E')
        menu.add_command(label="复制原始帧", command=lambda: self._copy_column('原始帧'))
        menu.add_command(label="复制数据值", command=lambda: self._copy_column('数据值'))
        menu.add_command(label="复制寄存器地址", command=lambda: self._copy_column('寄存器起始'))
        menu.add_separator()
        if addr is not None and func is not None:
            menu.add_command(label="✏️ 修改数据类型", command=lambda: self._edit_type(addr, func))
            menu.add_command(label="📝 编辑备注", command=lambda: self._edit_note(addr, func))
            menu.add_separator()
            menu.add_command(label="🔍 添加到包含过滤", command=lambda: self._add_filter('include', addr, func))
            menu.add_command(label="🚫 添加到排除过滤", command=lambda: self._add_filter('exclude', addr, func))
        menu.add_separator()
        color_menu = tk.Menu(menu, tearoff=0, bg='#1F2833', fg='#C5C6C7')
        menu.add_cascade(label="标记行颜色", menu=color_menu)
        for c_hex, c_name in [("#FF5252","红"),("#FF4081","粉"),("#7C4DFF","紫"),("#536DFE","蓝"),
                              ("#448AFF","亮蓝"),("#69F0AE","绿"),("#FFFF00","黄"),("#FF6E40","橙")]:
            color_menu.add_command(label=c_name, command=lambda c=c_hex: self._mark_color(c))
        color_menu.add_separator()
        color_menu.add_command(label="自定义...", command=self._custom_color)
        menu.add_command(label="清除标记", command=self._clear_mark)
        menu.post(event.x_root, event.y_root)

    def _copy_column(self, col):
        sel = self.tree.selection()
        if sel:
            idx = list(self.tree['columns']).index(col)
            val = self.tree.item(sel[0], 'values')[idx]
            self.root.clipboard_clear()
            self.root.clipboard_append(val)

    def _edit_type(self, addr, func):
        dlg = tk.Toplevel(self.root, bg='#0B0C10'); dlg.title("修改数据类型"); dlg.geometry("300x150")
        ttk.Label(dlg, text=f"地址: 0x{addr:04X}  功能码: 0x{func:02X}").pack(pady=5)
        combo = ttk.Combobox(dlg, values=['UINT16','INT16','HEX','BINARY','ASCII',
                                          'UINT32_ABCD','UINT32_CDAB','INT32_ABCD','INT32_CDAB',
                                          'FLOAT32_ABCD','FLOAT32_CDAB'], state='readonly', width=22)
        cur = self.type_config.get((addr, func))
        combo.set(cur if cur else 'UINT16'); combo.pack(pady=5)
        def apply():
            self.type_config[(addr, func)] = combo.get()
            self._refresh_rows(addr, func); dlg.destroy()
        ttk.Button(dlg, text="确定", command=apply).pack(pady=10)

    def _edit_note(self, addr, func):
        old = self.notes.get((addr, func), '')
        new = simpledialog.askstring("编辑备注", f"地址 0x{addr:04X} 功能码 0x{func:02X} 的备注:", initialvalue=old)
        if new is not None:
            self.notes[(addr, func)] = new
            self._refresh_rows(addr, func)

    def _refresh_rows(self, addr, func):
        dtype = self.type_config.get((addr, func))
        note = self.notes.get((addr, func), '')
        for row_id in self.tree.get_children():
            vals = list(self.tree.item(row_id)['values'])
            row_func = int(vals[3], 16) if vals[3].startswith('0x') else None
            row_addr = int(vals[4], 16) if vals[4].startswith('0x') else None
            if row_addr == addr and row_func == func:
                raw_hex = vals[8]
                try:
                    frame = bytes.fromhex(raw_hex.replace(' ', ''))
                    parsed = parse_frame(frame)
                    vl = parsed.get('values', [])
                    vals[6] = convert_values(vl, dtype) if dtype and vl else str(vl) if vl else '-'
                except: pass
                vals[7] = note
                self.tree.item(row_id, values=vals)

    def _add_filter(self, mode, addr, func):
        if self.filter_mode != mode:
            self.filter_mode = mode
            self.filter_keys.clear()
        self.filter_keys.add((addr, func))
        messagebox.showinfo("过滤",
                            f"已添加过滤条件：0x{addr:04X}:0x{func:02X}，模式={mode}\n新数据将按此规则显示，历史数据已保留。")

    def _mark_color(self, color):
        sel = self.tree.selection()
        if sel:
            tag = f"c_{color.replace('#','')}"
            self.tree.tag_configure(tag, background=color)
            self.tree.item(sel[0], tags=(tag,))

    def _custom_color(self):
        c = colorchooser.askcolor(title="选择颜色")[1]
        if c: self._mark_color(c)

    def _clear_mark(self):
        sel = self.tree.selection()
        if sel: self.tree.item(sel[0], tags=())

    # ---------- Raw / Table actions ----------
    def _append_raw(self, direction, hex_str):
        self.raw_area.configure(state='normal')
        ts = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        self.raw_area.insert(tk.END, f"[{ts}] {direction}: {hex_str}\n")
        self.raw_area.see(tk.END)
        self.raw_area.configure(state='disabled')

    def _clear_raw(self):
        self.raw_area.configure(state='normal')
        self.raw_area.delete('1.0', tk.END)
        self.raw_area.configure(state='disabled')

    def _clear_tree(self):
        for row in self.tree.get_children(): self.tree.delete(row)

    def _clear_stats(self):
        self.stats.clear()

    # ---------- Serial actions ----------
    def _toggle_serial(self):
        if self.reader.running:
            self.reader.close()
            self.btn_connect.config(text="🔌 连接")
            self.sts_lbl.config(text="未连接", foreground="#F44336")
        else:
            port = self.config.get('port', '')
            if not port:
                messagebox.showerror("错误", "请先设置串口参数")
                return
            try:
                self.reader.open(port, int(self.config.get('baud', '9600')),
                                 int(self.config.get('data', '8')),
                                 self.config.get('parity', 'N'),
                                 float(self.config.get('stop', '1')))
                self.btn_connect.config(text="🔌 断开")
                self.sts_lbl.config(text=f"监听中 {port}", foreground="#66BB6A")
            except Exception as e:
                messagebox.showerror("打开失败", str(e))

    def _toggle_pause(self):
        self.paused = not self.paused
        if self.paused:
            self.btn_pause.config(text="▶️ 继续")
            self.pause_lbl.config(text="已暂停", foreground="#FFA726")
        else:
            self.btn_pause.config(text="⏯️ 暂停")
            self.pause_lbl.config(text="运行中", foreground="#66BB6A")

    def _send_test(self):
        if not self.reader.running:
            messagebox.showwarning("提示", "请先打开串口")
            return
        try:
            data = bytes.fromhex(self.test_ent.get().replace(' ', ''))
            self.reader.send(data)
        except: messagebox.showerror("错误", "十六进制格式错误")

    # ---------- Save / Load ----------
    def _save_raw(self):
        file = filedialog.asksaveasfilename(defaultextension=".txt")
        if file:
            with open(file, 'w') as f: f.write(self.raw_area.get('1.0', tk.END))
            messagebox.showinfo("保存", "原始数据已保存")

    def _save_parsed(self):
        file = filedialog.asksaveasfilename(defaultextension=".csv")
        if not file: return
        with open(file, 'w', encoding='utf-8-sig') as f:
            f.write("时间,类型,地址,功能码,寄存器起始,数量,数据值,备注,原始帧\n")
            for row_id in self.tree.get_children():
                f.write(','.join(str(c) for c in self.tree.item(row_id)['values']) + '\n')
        messagebox.showinfo("保存", "解析数据已保存")

    def _save_notes_list(self):
        """导出所有已备注的寄存器地址、功能码及备注"""
        if not self.notes:
            messagebox.showinfo("提示", "当前没有任何备注数据。")
            return
        file = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV文件", "*.csv")])
        if not file:
            return
        with open(file, 'w', encoding='utf-8-sig') as f:
            f.write("寄存器起始地址,功能码,备注\n")
            for (addr, func), note in sorted(self.notes.items()):
                if note.strip():  # 只导出非空备注
                    f.write(f"0x{addr:04X},0x{func:02X},{note}\n")
        messagebox.showinfo("导出", "备注列表已导出。")

    def _save_stats(self):
        file = filedialog.asksaveasfilename(defaultextension=".csv")
        if not file: return
        with open(file, 'w', encoding='utf-8-sig') as f:
            f.write("地址,功能码,请求次数,最后值,最小值,最大值,平均值,变化次数,最后时间\n")
            for row in self.stats.get_all():
                f.write(','.join(str(v) for v in row) + '\n')
        messagebox.showinfo("保存", "统计数据已保存")

    def _load_config_dialog(self):
        file = filedialog.askopenfilename(filetypes=[("JSON","*.json")])
        if file:
            with open(file, 'r') as f:
                import json
                self.config.data = json.load(f)
            self._load_config()
            self._clear_tree()
            messagebox.showinfo("加载", "配置已加载")

    def on_closing(self):
        self._save_config()
        self.reader.close()
        self.recorder.close()
        self.host_engine.stop()
        self.root.destroy()
