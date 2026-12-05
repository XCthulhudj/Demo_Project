def _make_table():
    poly = 0x82F63B78
    tab = []
    for i in range(256):
        c = i
        for _ in range(8):
            c = (c>>1)^poly if c&1 else c>>1
        tab.append(c)
    return tab

_CRC_TAB = _make_table()

def crc32c_calc(data: bytes, crc: int = 0xFFFFFFFF) -> int:
    for b in data:
        crc = _CRC_TAB[(crc^b) & 0xFF] ^ (crc>>8)
    return crc ^ 0xFFFFFFFF