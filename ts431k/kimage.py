#!/usr/bin/python3 -I
"""kimage.py: change the kernel command line or the initramfs inside a uImage

The kernel of these models has its initramfs and its command line built in
(CMDLINE_FORCE), so U-Boot has no say in either.  Both are replaced where they
are, which leaves every address in the kernel as it was: the new ones must not
be larger than the old ones.

	kimage.py info   UIMAGE
	kimage.py initrd UIMAGE OUT.cpio
	kimage.py make   UIMAGE OUT [--cmdline TEXT] [--initrd CPIO.xz] [--zimage]
"""
import argparse
import ctypes
import re
import struct
import sys
import zlib

HEADER = 64
GZIP = b"\x1f\x8b\x08\x00"


def die(text):
    sys.exit("kimage.py: " + text)


def gzip(data):
    """Smaller than gzip -9 can: the image was made with that one."""
    lib = ctypes.CDLL("libdeflate.so.0")
    lib.libdeflate_alloc_compressor.restype = ctypes.c_void_p
    lib.libdeflate_gzip_compress.restype = ctypes.c_size_t
    c = ctypes.c_void_p(lib.libdeflate_alloc_compressor(12))
    out = ctypes.create_string_buffer(len(data))
    n = lib.libdeflate_gzip_compress(c, data, ctypes.c_size_t(len(data)), out,
                                     ctypes.c_size_t(len(out)))
    lib.libdeflate_free_compressor(c)
    if not n:
        die("libdeflate")
    return out.raw[:n]


class Image:
    """A uImage of a zImage, with the vmlinux that is in it."""

    def __init__(self, path):
        with open(path, "rb") as f:
            data = f.read()
        magic, hcrc, _, size, _, _, dcrc = struct.unpack(">7I", data[:28])
        self.header, self.zimage = data[:HEADER], data[HEADER:HEADER + size]
        if magic != 0x27051956 or len(self.zimage) != size:
            die(path + ": not a uImage")
        if zlib.crc32(self.zimage) != dcrc:
            die(path + ": wrong checksum")
        self.start = self.zimage.find(GZIP)
        if self.start < 0:
            die("no gzip data in the zImage")
        z = zlib.decompressobj(31)
        self.vmlinux = z.decompress(self.zimage[self.start:])
        if not z.eof:
            die("the kernel is cut")
        self.end = len(self.zimage) - len(z.unused_data)

    def cmdline(self):
        """The places of the command line: one for the device tree, one for ATAGs."""
        found = [m for m in re.finditer(rb"[ -~]*console=ttyS0[ -~]*\0+", self.vmlinux)
                 if b"root=" in m.group()]
        if len(set(m.group().rstrip(b"\0") for m in found)) != 1:
            die("%d command lines" % len(found))
        return [(m.start(), m.end()) for m in found]

    def initrd(self):
        """The place of the initramfs: the size of it comes right after it."""
        for m in re.finditer(re.escape(GZIP), self.vmlinux):
            z = zlib.decompressobj(31)
            if z.decompress(self.vmlinux[m.start():], 6) != b"070701":
                continue
            z = zlib.decompressobj(31)
            z.decompress(self.vmlinux[m.start():])
            size = len(self.vmlinux) - m.start() - len(z.unused_data)
            at = m.start() + size
            at += -at % 4
            for a in range(at, at + 64, 4):
                if struct.unpack("<I", self.vmlinux[a:a + 4])[0] == size:
                    return m.start(), size, a
        die("no initramfs in the kernel")

    def write(self, path, only_zimage):
        # The end of the data is an address in the code of the zImage, and the
        # four bytes before it are the size of the kernel: keep it there.
        room = self.end - self.start
        new = gzip(self.vmlinux)
        if len(new) + 4 > room:
            die("%d bytes too large" % (len(new) + 4 - room))
        new += b"\0" * (room - 4 - len(new)) + struct.pack("<I", len(self.vmlinux))
        zimage = self.zimage[:self.start] + new + self.zimage[self.end:]
        head = bytearray(self.header)
        head[24:28] = struct.pack(">I", zlib.crc32(zimage))
        head[4:8] = b"\0" * 4
        head[4:8] = struct.pack(">I", zlib.crc32(bytes(head)))
        with open(path, "wb") as f:
            f.write(zimage if only_zimage else bytes(head) + zimage)
        print("%d of %d bytes used" % (len(new.rstrip(b"\0")), room))


def replace(data, start, end, new):
    if len(new) > end - start:
        die("%d bytes do not fit in %d" % (len(new), end - start))
    return data[:start] + new + b"\0" * (end - start - len(new)) + data[end:]


def make(args):
    image = Image(args.uimage)
    if args.cmdline is not None:
        for start, end in image.cmdline():
            image.vmlinux = replace(image.vmlinux, start, end,
                                    args.cmdline.encode() + b"\0")
    if args.initrd:
        with open(args.initrd, "rb") as f:
            new = f.read()
        start, size, at = image.initrd()
        image.vmlinux = replace(image.vmlinux, start, start + size, new)
        image.vmlinux = (image.vmlinux[:at] + struct.pack("<I", len(new)) +
                         image.vmlinux[at + 4:])
    image.write(args.out, args.zimage)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("command", choices=("info", "initrd", "make"))
    p.add_argument("uimage")
    p.add_argument("out", nargs="?")
    p.add_argument("--cmdline")
    p.add_argument("--initrd")
    p.add_argument("--zimage", action="store_true")
    args = p.parse_args()
    if args.command == "make":
        return make(args)
    image = Image(args.uimage)
    start, end = min(image.cmdline(), key=lambda p: p[1] - p[0])
    ird, size, _ = image.initrd()
    if args.command == "initrd":
        with open(args.out, "wb") as f:
            f.write(zlib.decompress(image.vmlinux[ird:ird + size], 31))
        return None
    print("kernel %d bytes, gzip %d at 0x%x" %
          (len(image.vmlinux), image.end - image.start, image.start))
    print("command line, room for %d: %s" %
          (end - start - 1, image.vmlinux[start:end].rstrip(b"\0").decode()))
    print("initramfs %d bytes at 0x%x" % (size, ird))
    return None


if __name__ == "__main__":
    main()
