#!/usr/bin/env python3
"""Generate ShizoAI logo PNG using pure Python (no PIL)."""
import struct
import zlib
import os

def create_shizoai_logo(path, width=200, height=60):
    pixels = []
    for y in range(height):
        row = []
        for x in range(width):
            t = y / height
            r = int(236 + (139 - 236) * t)
            g = int(72 + (92 - 72) * t)
            b = int(153 + (246 - 153) * t)

            cx, cy = -1, -1
            if x < 12 and y < 12:
                cx, cy = 11, 11
            elif x > width-13 and y < 12:
                cx, cy = width-12, 11
            elif x < 12 and y > height-13:
                cx, cy = 11, height-12
            elif x > width-13 and y > height-13:
                cx, cy = width-12, height-12

            if cx >= 0 and (x-cx)**2 + (y-cy)**2 > 144:
                row.extend([0, 0, 0, 0])
            else:
                row.extend([r, g, b, 255])
        pixels.append(bytes(row))

    raw_data = b''.join(pixels)

    def write_png_chunk(chunk_type, data):
        chunk = chunk_type + data
        return struct.pack('>I', len(data)) + chunk + struct.pack('>I', zlib.crc32(chunk) & 0xffffffff)

    signature = b'\x89PNG\r\n\x1a\n'
    ihdr_data = struct.pack('>IIBBBBB', width, height, 8, 6, 0, 0, 0)
    ihdr = write_png_chunk(b'IHDR', ihdr_data)

    raw_with_filter = b''
    for row in pixels:
        raw_with_filter += b'\x00' + row

    compressed = zlib.compress(raw_with_filter)
    idat = write_png_chunk(b'IDAT', compressed)
    iend = write_png_chunk(b'IEND', b'')

    with open(path, 'wb') as f:
        f.write(signature + ihdr + idat + iend)

    print(f"Logo saved to {path}")

if __name__ == '__main__':
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'img', 'shizoai_logo.png')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    create_shizoai_logo(out)
