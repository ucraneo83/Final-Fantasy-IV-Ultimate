"""LZSS for the field data of the converted GBA maps (ex/field9.asm Unpack9).

Format: a 16-bit unpacked size, then groups of a flag byte (bit 0 first)
and 8 items: flag 1 = a literal byte; flag 0 = a match, a 16-bit word w:
copy (w >> 12) + 3 bytes from distance (w & $fff) + 1 back in the output.
The stream ends when the size is reached.
"""

MIN, MAX, WIN = 3, 18, 4096


def compress(data, chain=96):
    out = bytearray(len(data).to_bytes(2, "little"))
    heads = {}
    i, n = 0, len(data)
    flags_at, bit = None, 8
    while i < n:
        if bit == 8:
            flags_at, bit = len(out), 0
            out.append(0)
        best_len, best_d = 0, 0
        if i + MIN <= n:
            key = data[i:i + MIN]
            lst = heads.get(key, [])
            for p in reversed(lst[-chain:]):
                d = i - p
                if d > WIN:
                    break
                ln = MIN
                while ln < MAX and i + ln < n and data[p + ln] == data[i + ln]:
                    ln += 1
                if ln > best_len:
                    best_len, best_d = ln, d
                    if ln == MAX:
                        break
        step = best_len if best_len >= MIN else 1
        if best_len >= MIN:
            w = (best_len - MIN) << 12 | (best_d - 1)
            out += w.to_bytes(2, "little")
        else:
            out[flags_at] |= 1 << bit
            out.append(data[i])
        bit += 1
        for j in range(i, i + step):
            if j + MIN <= n:
                heads.setdefault(data[j:j + MIN], []).append(j)
        i += step
    return bytes(out)


def decompress(src):
    n = int.from_bytes(src[:2], "little")
    out = bytearray()
    p = 2
    while len(out) < n:
        flags = src[p]
        p += 1
        for b in range(8):
            if len(out) >= n:
                break
            if flags >> b & 1:
                out.append(src[p])
                p += 1
            else:
                w = int.from_bytes(src[p:p + 2], "little")
                p += 2
                s = len(out) - (w & 0xFFF) - 1
                for k in range((w >> 12) + MIN):
                    out.append(out[s + k])
    return bytes(out)
