"""DEX fayllar: satrlar jadvalini o'qish va (demo uchun) faqat satrlardan
iborat, hech qanday bajariladigan kodi yo'q DEX yasash."""
import hashlib
import struct
import zlib


def _uleb(buf, p):
    res, shift = 0, 0
    while True:
        b = buf[p]; p += 1
        res |= (b & 0x7F) << shift
        if not b & 0x80:
            return res, p
        shift += 7
        if shift > 35:
            raise ValueError("uleb128")


def _mutf8(raw):
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw.replace(b"\xc0\x80", b"\x00").decode("utf-8", "replace")


def read_strings(buf, limit=400000):
    """DEX satrlar jadvali. Buzilgan fayllarda ham imkon qadar o'qiydi."""
    if len(buf) < 0x70 or not buf.startswith(b"dex\n"):
        raise ValueError("DEX emas")
    n, off = struct.unpack_from("<II", buf, 0x38)
    n = min(n, limit)
    out = []
    for i in range(n):
        try:
            sp = struct.unpack_from("<I", buf, off + 4 * i)[0]
            _ln, p = _uleb(buf, sp)
            e = buf.index(b"\x00", p)
            out.append(_mutf8(buf[p:e]))
        except Exception:
            continue
    return out


def build(strings):
    """Faqat satrlardan iborat yaroqli DEX (class_defs = 0, kod yo'q)."""
    strings = sorted(set(strings), key=lambda s: [ord(c) for c in s])
    n = len(strings)
    header_size = 0x70
    sid_off = header_size
    data_off = sid_off + 4 * n
    sdata, offsets = b"", []
    for s in strings:
        offsets.append(data_off + len(sdata))
        enc = s.encode("utf-8")
        ln, b = len(s), b""
        while True:
            x = ln & 0x7F; ln >>= 7
            b += bytes([x | (0x80 if ln else 0)])
            if not ln:
                break
        sdata += b + enc + b"\x00"
    while (data_off + len(sdata)) % 4:
        sdata += b"\x00"
    map_off = data_off + len(sdata)
    items = [(0x0000, 1, 0), (0x0001, n, sid_off), (0x2002, n, data_off), (0x1000, 1, map_off)]
    maplist = struct.pack("<I", len(items)) + b"".join(struct.pack("<HHII", t, 0, c, o) for t, c, o in items)
    file_size = map_off + len(maplist)
    data_size = file_size - data_off
    hdr = bytearray(header_size)
    hdr[0:8] = b"dex\n035\x00"
    struct.pack_into("<IIIIII", hdr, 0x20, file_size, header_size, 0x12345678, 0, 0, map_off)
    struct.pack_into("<II", hdr, 0x38, n, sid_off)
    # type/proto/field/method/class bo'limlari bo'sh
    struct.pack_into("<II", hdr, 0x68, data_size, data_off)
    body = bytes(hdr) + struct.pack("<%dI" % n, *offsets) + sdata + maplist
    body = bytearray(body)
    body[12:32] = hashlib.sha1(bytes(body[32:])).digest()
    struct.pack_into("<I", body, 8, zlib.adler32(bytes(body[12:])) & 0xFFFFFFFF)
    return bytes(body)
