from pathlib import Path

b = Path("orig/data/WOLF3D.EXE").read_bytes()
i = 32
out = bytearray()


def byte():
    global i
    i += 1
    return b[i - 1]


def word():
    return byte() + (byte() << 8)


bits = word()
n = 16


def bit():
    global bits, n
    v = bits & 1
    bits >>= 1
    n -= 1
    if not n:
        bits = word()
        n = 16
    return v


while True:
    if bit():
        out.append(byte())
        continue
    if not bit():
        length = 2 + bit() * 2 + bit()
        off = byte() - 256
    else:
        lo = byte()
        hi = byte()
        off = (lo | ((hi & 248) << 5)) - 8192
        length = (hi & 7) + 2
        if length == 2:
            length = byte()
            if length == 0:
                break
            if length == 1:
                continue
            length += 1
    for _ in range(length):
        out.append(out[off])
Path(__file__).with_name("stock.img").write_bytes(out)
print(len(out), out[:32].hex())
