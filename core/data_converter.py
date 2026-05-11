"""
Modbus 数据转换模块
支持 UINT16、INT16、HEX、BINARY、ASCII 及各种 32 位格式
"""

import struct

def convert_values(values: list[int], dtype: str) -> str:
    """将寄存器值列表按指定数据类型转换成易读字符串"""
    if not values:
        return '-'

    # ---------- 单个寄存器类型 ----------
    if dtype in ('UINT16', 'INT16', 'HEX', 'BINARY'):
        converted = []
        for v in values:
            if dtype == 'UINT16':
                converted.append(str(v))
            elif dtype == 'INT16':
                converted.append(str(v if v < 32768 else v - 65536))
            elif dtype == 'HEX':
                converted.append(f"0x{v:04X}")
            else:  # BINARY
                converted.append(f"{v:016b}")
        return ', '.join(converted)

    # ---------- ASCII ----------
    elif dtype == 'ASCII':
        try:
            byte_list = []
            for v in values:
                byte_list.append((v >> 8) & 0xFF)
                byte_list.append(v & 0xFF)
            # 去掉末尾的空字节
            while byte_list and byte_list[-1] == 0:
                byte_list.pop()
            return ''.join(chr(b) if 32 <= b < 127 else '.' for b in byte_list)
        except:
            return '无效ASCII'

    # ---------- 双寄存器类型 (32 位) ----------
    elif dtype in ('UINT32_ABCD', 'UINT32_CDAB', 'INT32_ABCD', 'INT32_CDAB',
                   'FLOAT32_ABCD', 'FLOAT32_CDAB', 'FLOAT32_BADC', 'FLOAT32_DCBA'):
        results = []
        for i in range(0, len(values), 2):
            chunk = values[i:i+2]
            if len(chunk) < 2:
                results.append(f"0x{chunk[0]:04X}" if chunk else "")
                continue

            # 根据顺序组合 32 位值
            if dtype.endswith('ABCD'):
                combined = (chunk[0] << 16) | chunk[1]
            elif dtype.endswith('CDAB'):
                combined = (chunk[1] << 16) | chunk[0]
            else:
                combined = (chunk[0] << 16) | chunk[1]

            # 特殊浮点字节交换处理
            if dtype == 'FLOAT32_BADC':
                raw = struct.pack('>HH', chunk[0], chunk[1])
                swapped = bytes([raw[1], raw[0], raw[3], raw[2]])
                val = struct.unpack('>f', swapped)[0]
                results.append(f"{val:.4f}")
            elif dtype == 'FLOAT32_DCBA':
                raw = struct.pack('>HH', chunk[0], chunk[1])
                swapped = bytes([raw[3], raw[2], raw[1], raw[0]])
                val = struct.unpack('>f', swapped)[0]
                results.append(f"{val:.4f}")
            elif dtype.startswith('FLOAT32'):
                if dtype == 'FLOAT32_ABCD':
                    b = struct.pack('>HH', chunk[0], chunk[1])
                elif dtype == 'FLOAT32_CDAB':
                    b = struct.pack('<HH', chunk[0], chunk[1])
                else:
                    b = struct.pack('>HH', chunk[0], chunk[1])
                val = struct.unpack('>f' if 'ABCD' in dtype else '<f', b)[0]
                results.append(f"{val:.4f}")
            else:  # 整数 32 位
                if dtype.startswith('INT32'):
                    val = combined - 2**32 if combined >= 2**31 else combined
                else:
                    val = combined
                results.append(str(val))
        return ', '.join(results)

    return ', '.join(str(v) for v in values)


def get_register_count(dtype: str) -> int:
    """返回该数据类型占用的寄存器个数"""
    if dtype in ('UINT16', 'INT16', 'HEX', 'BINARY', 'ASCII'):
        return 1
    elif dtype in ('UINT32_ABCD', 'UINT32_CDAB', 'INT32_ABCD', 'INT32_CDAB',
                   'FLOAT32_ABCD', 'FLOAT32_CDAB', 'FLOAT32_BADC', 'FLOAT32_DCBA'):
        return 2
    return 1