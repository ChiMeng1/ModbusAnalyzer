"""
离线分析引擎 - 从文件回放十六进制数据
"""
import threading
import time
from core.event_bus import event_bus

class OfflineAnalyzer:
    def __init__(self, reader):
        self.reader = reader
        self.running = False
        self.thread = None
        self.speed = 1.0   # 回放速度倍率，1=原始时间间隔，0=最快

    def load_and_play(self, filepath, speed=1.0, interval=0.01):
        """
        读取文件并启动回放线程
        filepath: 文件路径
        speed: 回放速度倍率，1=原始时间间隔，0=逐行最快
        interval: speed=0 时每行间隔秒数
        """
        if self.running:
            self.stop()
        self.running = True
        self.thread = threading.Thread(target=self._play, args=(filepath, speed, interval), daemon=True)
        self.thread.start()

    def stop(self):
        self.running = False
        if self.thread and self.thread.is_alive():
            self.thread.join(timeout=1)

    def _play(self, filepath, speed, interval):
        try:
            with open(filepath, 'r') as f:
                lines = f.readlines()
        except Exception as e:
            event_bus.emit('offline_error', f"读取文件失败: {e}")
            self.running = False
            return

        last_time = None
        for line in lines:
            if not self.running:
                break
            # 解析行格式：[HH:MM:SS.mmm] RX: AA BB ...
            # 或者直接 "AA BB CC" 格式
            hex_str = None
            if ']: ' in line:
                # 包含时间戳
                parts = line.split(']: ', 1)
                if len(parts) == 2:
                    hex_str = parts[1].strip()
                    if ' ' in hex_str:
                        hex_str = hex_str.split(' ', 1)[1]  # 去掉方向标识 RX/TX
                    else:
                        hex_str = parts[1].strip()
            elif line.strip():
                hex_str = line.strip()

            if not hex_str:
                continue

            # 将十六进制字符串转为字节
            try:
                data = bytes.fromhex(hex_str.replace(' ', '').replace('-', ''))
            except ValueError:
                continue

            # 模拟时间间隔
            if speed > 0.001:
                current_time = time.time()
                if last_time is not None:
                    elapsed = current_time - last_time
                    need_sleep = max(0, (elapsed * speed))
                    time.sleep(need_sleep)
                last_time = current_time
            else:
                time.sleep(interval)

            # 注入数据
            self.reader.inject(data)

        event_bus.emit('offline_finished', '回放完成')
        self.running = False