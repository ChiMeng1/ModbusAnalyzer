import json
import os

DEFAULT_CONFIG = {
    'port': '',
    'baud': '9600',
    'data': '8',
    'parity': 'N',
    'stop': '1',
    'filter_mode': 'include',
    'filter_keys': [],
    'type_config': {},
    'notes': {},
    'theme': 'dark'
}

class ConfigManager:
    def __init__(self, filename='modbus_config.json'):
        self.filename = filename
        self.data = dict(DEFAULT_CONFIG)
        self.load()

    def load(self):
        if os.path.exists(self.filename):
            try:
                with open(self.filename, 'r') as f:
                    self.data.update(json.load(f))
            except:
                pass

    def save(self):
        with open(self.filename, 'w') as f:
            json.dump(self.data, f, indent=2)

    def get(self, key, default=None):
        return self.data.get(key, default)

    def set(self, key, value):
        self.data[key] = value
        self.save()