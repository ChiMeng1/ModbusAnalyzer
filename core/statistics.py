from datetime import datetime

class Statistics:
    def __init__(self):
        self.records = {}  # (addr, func) -> dict

    def update(self, addr, func, value):
        key = (addr, func)
        if key not in self.records:
            self.records[key] = {'count': 0, 'last': value, 'min': value, 'max': value,
                                 'sum': 0, 'changes': 0, 'time': datetime.now()}
        r = self.records[key]
        r['count'] += 1
        if value != r['last']:
            r['changes'] += 1
            r['last'] = value
            r['time'] = datetime.now()
        if value < r['min']: r['min'] = value
        if value > r['max']: r['max'] = value
        r['sum'] += value

    def get_all(self):
        data = []
        for (addr, func), r in sorted(self.records.items()):
            avg = r['sum'] / r['count'] if r['count'] else 0
            data.append((f"0x{addr:04X}", f"0x{func:02X}", r['count'], r['last'],
                         r['min'], r['max'], f"{avg:.2f}", r['changes'],
                         r['time'].strftime("%H:%M:%S")))
        return data

    def clear(self):
        self.records.clear()