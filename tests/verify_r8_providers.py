#!/usr/bin/env python3
"""Verify release DEX class definitions for R8's reflectively loaded D8 providers."""
import argparse
import struct
import sys
import zipfile

EXPECTED = {
    "Lcom/android/tools/r8/threading/providers/blocking/ThreadingModuleBlockingProvider;",
    "Lcom/android/tools/r8/threading/providers/singlethreaded/ThreadingModuleSingleThreadedProvider;",
}


def read_uleb128(data: bytes, offset: int) -> tuple[int, int]:
    result = 0
    shift = 0
    while True:
        byte = data[offset]
        offset += 1
        result |= (byte & 0x7F) << shift
        if byte < 0x80:
            return result, offset
        shift += 7
        if shift > 35:
            raise ValueError("Invalid ULEB128 value in DEX file")


def dex_class_descriptors(data: bytes) -> set[str]:
    if len(data) < 112 or not data.startswith(b"dex\n"):
        raise ValueError("Input is not a valid DEX file")
    string_count, string_off = struct.unpack_from("<II", data, 56)
    type_count, type_off = struct.unpack_from("<II", data, 64)
    class_count, class_off = struct.unpack_from("<II", data, 96)
    strings = []
    for index in range(string_count):
        data_off = struct.unpack_from("<I", data, string_off + index * 4)[0]
        _, cursor = read_uleb128(data, data_off)
        end = data.index(b"\0", cursor)
        strings.append(data[cursor:end].decode("utf-8", errors="replace"))
    types = [struct.unpack_from("<I", data, type_off + index * 4)[0] for index in range(type_count)]
    descriptors = set()
    for index in range(class_count):
        type_index = struct.unpack_from("<I", data, class_off + index * 32)[0]
        if type_index >= len(types):
            raise ValueError("Invalid class type index in DEX file")
        descriptor_index = types[type_index]
        if descriptor_index >= len(strings):
            raise ValueError("Invalid descriptor string index in DEX file")
        descriptors.add(strings[descriptor_index])
    return descriptors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("apk", help="Built Studio APK to inspect")
    args = parser.parse_args()
    found = set()
    with zipfile.ZipFile(args.apk) as apk:
        dex_files = [name for name in apk.namelist() if name.endswith(".dex")]
        if not dex_files:
            print("APK contains no DEX files", file=sys.stderr)
            return 2
        for name in dex_files:
            found.update(dex_class_descriptors(apk.read(name)))
    missing = EXPECTED - found
    if missing:
        print("Missing R8 threading provider DEX definitions:", file=sys.stderr)
        for descriptor in sorted(missing):
            print(f"  {descriptor}", file=sys.stderr)
        return 1
    print("Verified in APK DEX class definitions:")
    for descriptor in sorted(EXPECTED):
        print(f"  {descriptor}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
