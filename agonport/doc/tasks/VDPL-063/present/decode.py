"""Score a completed little-endian latches.bin. Guest gaps use nominal 1 ms PRT ticks."""

import struct


def decode(data, direct):
    width = 18 if direct else 8
    if len(data) != 8 + 600 * width + 3:
        raise ValueError("incomplete latch log")
    previous_serial, previous_time = struct.unpack_from("<II", data)
    rows = []
    waits = []
    for index in range(600):
        offset = 8 + index * width
        serial, timestamp = struct.unpack_from("<II", data, offset)
        if (serial - previous_serial) % 2**32 != 1:
            raise ValueError(f"nonconsecutive changed-page serial at frame {index + 1}")
        if direct and struct.unpack_from("<I", data, offset + 8)[0] != timestamp:
            raise ValueError(f"submitted timestamp mismatch at frame {index + 1}")
        interval = (timestamp - previous_time) % 2**32 if index else None
        if interval == 0:
            raise ValueError("duplicate frame timestamp")
        if direct:
            waits.append(
                tuple(
                    int.from_bytes(data[offset + i : offset + i + 3], "little")
                    for i in (12, 15)
                )
            )
        rows.append((index + 1, serial, timestamp, interval))
        previous_serial, previous_time = serial, timestamp
    return rows, waits, int.from_bytes(data[-3:], "little")
