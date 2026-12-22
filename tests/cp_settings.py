"""Reads each settings.toml with CircuitPython's own parser, which accepts less than TOML does.

Runs only in CircuitPython's Unix build:  micropython tests/cp_settings.py FILE...
Replaces the root file system with one in memory, because os.getenv() reads /settings.toml.
"""

import os
import sys


class MemoryDisk:
    def __init__(self, blocks):
        self.data = bytearray(blocks * 512)

    def readblocks(self, block, buf, off=0):
        start = block * 512 + off
        buf[:] = self.data[start : start + len(buf)]

    def writeblocks(self, block, buf, off=0):
        start = block * 512 + (off or 0)
        self.data[start : start + len(buf)] = buf

    def ioctl(self, op, arg):
        return {4: len(self.data) // 512, 5: 512}.get(op, 0)


files = []
for path in sys.argv[1:]:
    with open(path, "rb") as file:
        files.append((path, file.read()))
assert files, "no files given"

disk = MemoryDisk(128)
os.VfsFat.mkfs(disk)
os.umount("/")
os.mount(os.VfsFat(disk), "/")

for path, content in files:
    with open("/settings.toml", "wb") as file:
        file.write(content)
    keys = []
    for line in content.decode().split("\n"):
        if "=" in line and not line.startswith("#"):
            keys.append(line.split("=")[0].strip())
    assert keys, path
    for key in keys:
        assert os.getenv(key) is not None, (path, key)
    print("ok", path, len(keys), "settings")
