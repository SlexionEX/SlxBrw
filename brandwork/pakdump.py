"""Minimal Chromium .pak (data_pack v5) reader."""
import struct
import sys


def read_pak(path):
    data = open(path, "rb").read()
    version, encoding = struct.unpack_from("<IB", data, 0)
    if version != 5:
        raise SystemExit("unsupported pak version %d" % version)
    count, alias_count = struct.unpack_from("<HH", data, 8)
    base = 12
    entries = []
    for i in range(count):
        rid, off = struct.unpack_from("<HI", data, base + i * 6)
        entries.append((rid, off))
    end_off = struct.unpack_from("<HI", data, base + count * 6)[1]
    enc = "utf-8" if encoding == 1 else "utf-16-le"
    out = {}
    for i, (rid, off) in enumerate(entries):
        stop = entries[i + 1][1] if i + 1 < count else end_off
        out[rid] = data[off:stop].decode(enc, "replace")
    return out


if __name__ == "__main__":
    pak = read_pak(sys.argv[1])
    needle = sys.argv[2] if len(sys.argv) > 2 else None
    if needle is None:
        print("%d strings" % len(pak))
    else:
        hits = [(k, v) for k, v in pak.items() if needle in v]
        for k, v in hits:
            print("[%d] %s" % (k, v))
        print("-- %d hits" % len(hits))
