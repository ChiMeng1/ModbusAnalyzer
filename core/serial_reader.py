import serial
import threading
import time
from core.event_bus import event_bus

class SerialReader:
    def __init__(self):
        self.ser = None
        self.running = False
        self.thread = None
        self.buffer = b''

    def open(self, port, baudrate=9600, bytesize=8, parity='N', stopbits=1):
        if self.running:
            self.close()
        parity_map = {'N': serial.PARITY_NONE, 'E': serial.PARITY_EVEN, 'O': serial.PARITY_ODD}
        self.ser = serial.Serial(port=port, baudrate=baudrate, bytesize=bytesize,
                                 parity=parity_map[parity], stopbits=stopbits, timeout=0.05)
        self.running = True
        self.thread = threading.Thread(target=self._listen, daemon=True)
        self.thread.start()

    def close(self):
        self.running = False
        if self.thread and self.thread.is_alive():
            self.thread.join(timeout=0.5)
        if self.ser and self.ser.is_open:
            self.ser.close()
        self.ser = None

    def _listen(self):
        while self.running:
            try:
                if self.ser and self.ser.is_open and self.ser.in_waiting:
                    data = self.ser.read(self.ser.in_waiting)
                    if data:
                        event_bus.emit('serial_rx', data)
                time.sleep(0.01)
            except (serial.SerialException, OSError):
                if self.running:
                    event_bus.emit('serial_error', '串口已断开')
                self.running = False
                break

    def send(self, data: bytes):
        if self.ser and self.ser.is_open:
            self.ser.write(data)
            event_bus.emit('serial_tx', data)

    def inject(self, data: bytes):
        """用于离线分析注入数据"""
        event_bus.emit('serial_rx', data)