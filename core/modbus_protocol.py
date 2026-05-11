def calc_crc16(data: bytes) -> int:
    crc = 0xFFFF
    for byte in data:
        crc ^= byte
        for _ in range(8):
            lsb = crc & 0x0001
            crc >>= 1
            if lsb:
                crc ^= 0xA001
    return crc

def check_crc(frame: bytes) -> bool:
    if len(frame) < 4:
        return False
    return calc_crc16(frame[:-2]) == (frame[-2] | (frame[-1] << 8))

def parse_frame(frame: bytes) -> dict:
    if not check_crc(frame):
        return {'valid': False, 'error': 'CRC Error', 'raw': frame.hex(' ').upper()}
    addr = frame[0]
    func = frame[1]
    data = frame[2:-2]
    result = {'valid': True, 'address': addr, 'function': func, 'raw': frame.hex(' ').upper(),
              'type': 'unknown', 'reg_start': None, 'reg_count': None, 'values': []}

    if func in (0x01, 0x02, 0x03, 0x04):
        if len(frame) == 8:
            result['type'] = 'request'
            if len(data) >= 4:
                result['reg_start'] = (data[0] << 8) | data[1]
                result['reg_count'] = (data[2] << 8) | data[3]
        else:
            result['type'] = 'response'
            byte_count = data[0]
            expected = 3 + byte_count + 2
            if len(frame) == expected:
                values = []
                for i in range(1, 1 + byte_count, 2):
                    if i + 1 < len(data):
                        values.append((data[i] << 8) | data[i+1])
                result['values'] = values
    elif func in (0x05, 0x06):
        result['type'] = 'write'
        if len(data) >= 4:
            result['reg_start'] = (data[0] << 8) | data[1]
            result['reg_count'] = 1
            if func == 0x06:
                result['values'] = [(data[2] << 8) | data[3]]
            else:
                result['values'] = [0xFF00 if data[2] == 0xFF else 0x0000]
    elif func in (0x0F, 0x10):
        if len(frame) == 8:
            result['type'] = 'response'
            if len(data) >= 4:
                result['reg_start'] = (data[0] << 8) | data[1]
                result['reg_count'] = (data[2] << 8) | data[3]
        else:
            result['type'] = 'request'
            if len(data) >= 5:
                result['reg_start'] = (data[0] << 8) | data[1]
                result['reg_count'] = (data[2] << 8) | data[3]
                byte_count = data[4]
                values = []
                for i in range(5, 5 + byte_count, 2):
                    if i + 1 < len(data):
                        values.append((data[i] << 8) | data[i+1])
                result['values'] = values
    elif func >= 0x80:
        result['type'] = 'error_response'
    return result