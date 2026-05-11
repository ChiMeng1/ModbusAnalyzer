"""
Modbus 主机引擎 - 主动发送请求，匹配响应
"""
import threading
import time
from datetime import datetime
from core.event_bus import event_bus
from core.modbus_protocol import calc_crc16, parse_frame, check_crc

class HostEngine:
    def __init__(self, serial_reader):
        self.reader = serial_reader          # SerialReader 实例
        self.requests = []                    # 待发送的请求列表
        self.results = {}                     # request_id -> {info, callback}
        self.running = False
        self.thread = None
        self._lock = threading.Lock()
        self._request_counter = 0

    def start(self):
        if self.running: return
        self.running = True
        self.thread = threading.Thread(target=self._loop, daemon=True)
        self.thread.start()

    def stop(self):
        self.running = False
        if self.thread and self.thread.is_alive():
            self.thread.join(timeout=1)

    def add_request(self, slave_addr, func, reg_start, reg_count, callback=None):
        """
        向队列中添加一个 Modbus 请求。
        slave_addr: 从站地址 (1-247)
        func: 功能码 (0x03/0x04/0x06 等)
        reg_start: 起始寄存器地址
        reg_count: 寄存器数量
        callback: 可选回调函数，接收解析后的数据字典 {'values': [...], 'timestamp': ...}
        返回 request_id
        """
        with self._lock:
            self._request_counter += 1
            req_id = self._request_counter
            self.requests.append({
                'id': req_id,
                'slave_addr': slave_addr,
                'func': func,
                'reg_start': reg_start,
                'reg_count': reg_count,
                'callback': callback,
                'sent': False,
                'timestamp': None
            })
            return req_id

    def _loop(self):
        """发送线程：定时轮询请求队列，发送未发送的请求"""
        while self.running:
            # 如果有未发送的请求，按顺序发送
            for req in self.requests:
                if not req['sent'] and self.reader.ser and self.reader.ser.is_open:
                    self._send_request(req)
                    req['sent'] = True
                    req['timestamp'] = time.time()
            time.sleep(0.1)

    def _send_request(self, req):
        """构建 Modbus 帧并发送"""
        raw = bytearray()
        raw.append(req['slave_addr'])
        raw.append(req['func'])
        raw.append((req['reg_start'] >> 8) & 0xFF)
        raw.append(req['reg_start'] & 0xFF)
        raw.append((req['reg_count'] >> 8) & 0xFF)
        raw.append(req['reg_count'] & 0xFF)
        crc = calc_crc16(raw)
        raw.append(crc & 0xFF)
        raw.append((crc >> 8) & 0xFF)
        frame = bytes(raw)
        self.reader.send(frame)
        event_bus.emit('host_request_sent', req)   # 可用于日志

    def handle_response(self, data):
        """接收到数据时，尝试匹配未完成的请求"""
        # 尝试从开头解析一帧
        frame = data
        if not check_crc(frame):
            # 简单丢弃，由主界面缓冲区自行处理
            return
        parsed = parse_frame(frame)
        if not parsed['valid']:
            return
        # 匹配请求：根据从站地址和功能码
        for req in self.requests:
            if req['sent'] and req['slave_addr'] == parsed['address'] \
                    and req['func'] == parsed['function']:
                result = {
                    'values': parsed.get('values', []),
                    'timestamp': datetime.now().strftime("%H:%M:%S.%f")[:-3]
                }
                if req['callback']:
                    req['callback'](result)
                event_bus.emit('host_response_matched', req, result)
                # 匹配后移除请求（只匹配一次）
                self.requests.remove(req)
                break