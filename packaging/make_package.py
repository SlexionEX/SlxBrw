#!/usr/bin/env python3
"""Build the offline payload for the Slexion Browser installer.

Payload layout (all integers little endian on disk, except the qCompress
length prefix which is big endian by Qt convention):

    "SLXPAY01"          8 bytes magic
    u32                 format version (1)
    u32                 entry count
    u64                 total uncompressed size of all entries
    repeated entries:
        u32             name length in bytes (UTF-8, '/'-separated)
        u64             total uncompressed size
        u32             chunk size used while packing
        u32             chunk count
        char[nameLen]   relative path
        repeated chunks:
            u8          method: 0 = stored, 1 = zlib (qCompress compatible)
            u32         stored size
            u32         uncompressed size
            char[]      chunk data

The finished installer is  setup.exe + payload + trailer, where the trailer is
the last 32 bytes of the file:

    "SLXTRAIL"          8 bytes
    u64                 payload offset inside the file
    u64                 payload size
    "SLXEND!!"          8 bytes
"""

import argparse
import os
import struct
import sys
import zlib

CHUNK = 8 * 1024 * 1024
MAGIC = b"SLXPAY01"
TRAILER_MAGIC = b"SLXTRAIL"
TRAILER_END = b"SLXEND!!"


def qcompress(data: bytes) -> bytes:
    """qUncompress() expects a big-endian original size followed by zlib."""
    return struct.pack(">I", len(data)) + zlib.compress(data, 6)


def collect(root: str):
    files = []
    for dirpath, _dirnames, filenames in os.walk(root):
        for name in filenames:
            full = os.path.join(dirpath, name)
            rel = os.path.relpath(full, root).replace("\\", "/")
            files.append((rel, full))
    files.sort(key=lambda item: item[0])
    return files


def build_payload(root: str, out_path: str) -> dict:
    files = collect(root)
    total_raw = sum(os.path.getsize(full) for _rel, full in files)
    total_comp = 0

    with open(out_path, "wb") as out:
        out.write(MAGIC)
        out.write(struct.pack("<IIQ", 1, len(files), total_raw))
        for rel, full in files:
            raw_size = os.path.getsize(full)
            chunks = []
            with open(full, "rb") as fh:
                while True:
                    block = fh.read(CHUNK)
                    if not block:
                        break
                    comp = qcompress(block)
                    if len(comp) >= len(block):
                        chunks.append((0, block, len(block)))
                    else:
                        chunks.append((1, comp, len(block)))
            name = rel.encode("utf-8")
            out.write(struct.pack("<IQII", len(name), raw_size, CHUNK,
                                  len(chunks)))
            out.write(name)
            for method, blob, raw_len in chunks:
                out.write(struct.pack("<BII", method, len(blob), raw_len))
                out.write(blob)
                total_comp += len(blob)
            print(f"  {rel:<44} {raw_size / 1048576:8.2f} MiB")
    size = os.path.getsize(out_path)
    print(f"\npayload: {size / 1048576:.1f} MiB "
          f"(raw {total_raw / 1048576:.1f} MiB, "
          f"{100.0 * size / max(total_raw, 1):.0f}%)")
    return {"count": len(files), "size": size, "raw": total_raw}


def merge(exe_path: str, payload_path: str, out_path: str) -> int:
    with open(exe_path, "rb") as fh:
        head = fh.read()
    offset = len(head)
    with open(payload_path, "rb") as fh:
        payload = fh.read()
    trailer = TRAILER_MAGIC + struct.pack("<QQ", offset, len(payload)) + TRAILER_END
    with open(out_path, "wb") as out:
        out.write(head)
        out.write(payload)
        out.write(trailer)
    return os.path.getsize(out_path)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--staging", default=os.path.join(os.path.dirname(__file__), "staging"))
    ap.add_argument("--setup", default=os.path.join(os.path.dirname(__file__), "build", "SlxSetup.exe"))
    ap.add_argument("--out-dir", default=os.path.dirname(__file__))
    args = ap.parse_args()

    if not os.path.isdir(args.staging):
        print(f"staging directory missing: {args.staging}", file=sys.stderr)
        return 2

    payload = os.path.join(args.out_dir, "payload.bin")
    print(f"packing {args.staging}")
    info = build_payload(args.staging, payload)
    print(f"payload written: {payload} ({info['count']} files)")

    if not os.path.isfile(args.setup):
        print(f"\nsetup executable not built yet: {args.setup}")
        return 0

    final = os.path.join(args.out_dir, "SlexionBrowser-Setup.exe")
    size = merge(args.setup, payload, final)
    print(f"installer: {final} ({size / 1048576:.1f} MiB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
