# ModbusMasterAnalyzer

🚀 **工业级 Modbus RTU/ASCII 串口分析平台** —— 集监听、解析、主机模式、数据记录、实时趋势与离线分析于一体。

[![Version](https://img.shields.io/badge/version-4.5.0-blue.svg)]()
[![License](https://img.shields.io/badge/license-MIT-green.svg)]()

## 📸 界面预览

> 深色科技风主题，支持多主题切换（深空黑 / 深海蓝 / 暗夜紫）。

![主界面](screenshots/main_window.png)

## ✨ 核心功能

- **串口监听**：实时捕捉 RS-232 / RS-485 总线上的原始十六进制数据流，支持双向区分（TX/RX）。
- **Modbus 解析**：
  - 自动识别 Modbus RTU / ASCII 帧，校验 CRC。
  - 解析请求（读/写线圈、寄存器）与应答，显示从站地址、功能码、寄存器起始地址、数量、数据值。
  - 支持**请求/应答智能关联**，自动补全应答帧的寄存器地址。
- **数据转换**：
  - 支持 UINT16、INT16、HEX、BINARY、ASCII 及 32 位浮点/整数（ABCD/CDAB/BADC/DCBA 字节序）。
  - 可按**地址 + 功能码**组合独立设置转换类型，并实时刷新表格。
- **过滤与备注**：
  - 按寄存器地址 + 功能码组合进行包含/排除过滤。
  - 右键快捷过滤、列表式过滤管理。
  - 为任意寄存器组合添加**自定义备注**，下次自动显示，方便记忆寄存器含义。
- **统计分析**：实时统计每个寄存器地址+功能码的请求次数、最后值、最小值、最大值、平均值、变化次数。
- **主机模式（Master）**：
  - 内置 Modbus 主机引擎，可配置多个从站读取任务（地址、功能码、起始
  运行
python main.py
打包为独立 EXE（Windows）
pip install pyinstaller
pyinstaller --name "Modbus分析工具" --windowed --icon=icon.ico --hidden-import=serial --hidden-import=serial.tools.list_ports --clean main.py
生成的文件在 dist/Modbus分析工具/ 下。

📖 使用说明
监听模式
点击工具栏 ⚙️ 配置 或菜单 视图 → 串口配置，设置串口参数。

点击 🔌 连接 打开串口。

数据将在 原始数据区 实时显示，并在 解析表格 中展示 Modbus 帧。

右键表格行可：

复制原始帧 / 数据值 / 寄存器地址

修改该地址+功能码的数据类型

编辑备注

快速添加到包含 / 排除过滤

标记行颜色

过滤与备注
工具栏 🔍 过滤 打开过滤管理窗口，可添加地址+功能码组合，选择包含或排除模式。

右键 编辑备注 可为该组合添加说明文字，下次解析会自动显示在“备注”列。

主机模式
工具栏 🔗 主机 打开主机模式面板。

点击 添加请求 输入从站地址、功能码、起始地址、数量、显示格式，添加到列表。

点击 启动，程序将按配置循环发送请求并显示响应。

实时趋势
工具栏 📋 趋势管理 打开管理窗口，添加想观察的寄存器地址+功能码组合，设置曲线名称和颜色。

打开趋势图面板（工具栏 📈 趋势 或底部按钮），即可看到实时曲线。

鼠标在曲线上可拖拽平移、滚轮缩放。

离线分析
菜单 视图 → 离线数据分析 或工具栏 📂 离线。

选择一个包含十六进制数据的 .txt 或 .csv 文件，选择回放速度，点击开始。数据将像实时一样注入，可用于分析历史通讯。

数据记录
所有解析数据自动存入 modbus_data.db SQLite 数据库。

菜单 文件 → 保存解析数据(CSV) / 保存统计数据(CSV) 可导出分析结果。

🧱 项目架构（V4.5）
text
ModbusAnalyzer/
├── core/                    # 核心引擎
│   ├── event_bus.py         # 事件总线（松耦合通信）
│   ├── serial_reader.py     # 串口读写、后台线程、离线注入
│   ├── modbus_protocol.py   # Modbus CRC、帧解析
│   ├── data_converter.py    # 数据类型转换工厂
│   ├── statistics.py        # 实时统计模型
│   ├── config_manager.py    # 配置加载/保存
│   ├── update_checker.py    # 自动更新检查
│   ├── host_engine.py       # 主机引擎（主动请求）
│   ├── data_recorder.py     # SQLite 记录器
│   └── offline_analyzer.py  # 离线分析引擎
├── ui/                      # 图形界面
│   ├── main_window.py       # 主窗口（工具栏、菜单、表格、事件绑定）
│   ├── dialogues/           # 各种独立弹窗
│   ├── widgets/             # 自定义控件（趋势图、提示框）
│   └── styles/              # 主题与样式
├── models/                  # 数据模型
├── utils/                   # 工具函数
├── tests/                   # 测试用例
├── main.py                  # 程序入口
├── requirements.txt
├── build.bat
└── README.md
🤝 贡献与反馈
欢迎提交 Issue 或 Pull Request。如需添加新功能或自定义协议解析，可参考 core/ 中的模块通过事件总线扩展。

📄 开源协议
本项目基于 MIT License 开源。