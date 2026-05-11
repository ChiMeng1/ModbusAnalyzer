THEMES = {
    'dark': {
        'bg': '#0B0C10', 'fg': '#C5C6C7', 'accent': '#45A29E', 'entry_bg': '#1F2833',
        'button_bg': '#1F2833', 'button_fg': '#C5C6C7', 'tree_bg': '#1F2833', 'tree_fg': '#C5C6C7',
        'heading_bg': '#0B0C10', 'heading_fg': '#45A29E'
    },
    'ocean': {
        'bg': '#0A192F', 'fg': '#CCD6F6', 'accent': '#64FFDA', 'entry_bg': '#172A45',
        'button_bg': '#172A45', 'button_fg': '#CCD6F6', 'tree_bg': '#172A45', 'tree_fg': '#CCD6F6',
        'heading_bg': '#0A192F', 'heading_fg': '#64FFDA'
    },
    'purple': {
        'bg': '#1A1A2E', 'fg': '#E0E0E0', 'accent': '#BB86FC', 'entry_bg': '#2D2D44',
        'button_bg': '#2D2D44', 'button_fg': '#E0E0E0', 'tree_bg': '#2D2D44', 'tree_fg': '#E0E0E0',
        'heading_bg': '#1A1A2E', 'heading_fg': '#BB86FC'
    }
}

def apply_theme(style, theme_name='dark', root=None):
    t = THEMES.get(theme_name, THEMES['dark'])
    style.theme_use('clam')

    # 基础控件
    style.configure('.', background=t['bg'], foreground=t['fg'], fieldbackground=t['entry_bg'])
    style.configure('TLabel', background=t['bg'], foreground=t['fg'])
    style.configure('TFrame', background=t['bg'])
    style.configure('TLabelframe', background=t['bg'], foreground=t['accent'], bordercolor=t['accent'])
    style.configure('TLabelframe.Label', background=t['bg'], foreground=t['accent'])
    style.configure('TButton', background=t['button_bg'], foreground=t['button_fg'], borderwidth=1, focusthickness=0)
    style.map('TButton', background=[('active', t['accent'])])
    style.configure('Toolbar.TButton', background=t['button_bg'], foreground=t['button_fg'], font=('', 9, 'bold'))
    style.configure('Accent.TButton', background=t['accent'], foreground=t['bg'])

    # 输入框
    style.configure('TEntry', fieldbackground=t['entry_bg'], foreground=t['fg'])

    # Combobox：重点修复输入框文字看不见的问题
    style.configure('TCombobox', fieldbackground=t['entry_bg'], foreground=t['fg'],
                    selectbackground=t['accent'], selectforeground=t['bg'])
    style.map('TCombobox',
              fieldbackground=[('readonly', t['entry_bg']), ('disabled', t['entry_bg'])],
              foreground=[('readonly', t['fg']), ('disabled', t['fg'])],
              selectbackground=[('readonly', t['accent'])],
              selectforeground=[('readonly', t['bg'])])

    # 树形控件
    style.configure('Treeview', background=t['tree_bg'], foreground=t['tree_fg'], fieldbackground=t['tree_bg'])
    style.map('Treeview', background=[('selected', t['accent'])])
    style.configure('Treeview.Heading', background=t['heading_bg'], foreground=t['heading_fg'], borderwidth=1)

    # 下拉列表（弹出部分）颜色
    if root:
        root.option_add('*TCombobox*Listbox.background', t['entry_bg'])
        root.option_add('*TCombobox*Listbox.foreground', t['fg'])
        root.option_add('*TCombobox*Listbox.selectBackground', t['accent'])
        root.option_add('*TCombobox*Listbox.selectForeground', t['bg'])