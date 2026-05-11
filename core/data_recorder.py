"""
数据记录器 - 订阅解析数据并存储到 SQLite / CSV
"""
import sqlite3
import csv
from datetime import datetime
from core.event_bus import event_bus

class DataRecorder:
    def __init__(self, db_path='modbus_data.db'):
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self.cursor = self.conn.cursor()
        self._init_db()
        event_bus.subscribe('data_record_request', self._on_data_record)

    def _init_db(self):
        self.cursor.execute('''CREATE TABLE IF NOT EXISTS records (
                               id INTEGER PRIMARY KEY AUTOINCREMENT,
                               timestamp TEXT,
                               direction TEXT,
                               address INTEGER,
                               function INTEGER,
                               reg_start INTEGER,
                               reg_count INTEGER,
                               val_text TEXT,
                               raw_hex TEXT)''')
        self.conn.commit()

    def _on_data_record(self, info):
        """info 字典必须包含: timestamp, type, address, function, reg_start, reg_count, values, raw"""
        ts = info.get('timestamp', datetime.now().isoformat())
        self.cursor.execute(
            "INSERT INTO records (timestamp, direction, address, function, reg_start, reg_count, val_text, raw_hex) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (ts, info.get('type', '?'),
             info.get('address', 0),
             info.get('function', 0),
             info.get('reg_start', -1),
             info.get('reg_count', 0),
             str(info.get('values', [])),
             info.get('raw', ''))
        )
        self.conn.commit()

    def query(self, address=None, function=None, start_time=None, end_time=None, limit=1000):
        """简单查询，返回列表"""
        sql = "SELECT * FROM records WHERE 1=1"
        params = []
        if address is not None:
            sql += " AND address = ?"
            params.append(address)
        if function is not None:
            sql += " AND function = ?"
            params.append(function)
        if start_time:
            sql += " AND timestamp >= ?"
            params.append(start_time)
        if end_time:
            sql += " AND timestamp <= ?"
            params.append(end_time)
        sql += " ORDER BY timestamp DESC LIMIT ?"
        params.append(limit)
        return self.cursor.execute(sql, params).fetchall()

    def export_csv(self, filepath):
        """导出所有记录到 CSV"""
        rows = self.cursor.execute("SELECT * FROM records").fetchall()
        with open(filepath, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['ID', 'Timestamp', 'Direction', 'Address', 'Function',
                             'Reg Start', 'Reg Count', 'Values', 'Raw'])
            writer.writerows(rows)
        return filepath

    def close(self):
        self.conn.close()