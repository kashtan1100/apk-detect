"""Android binary XML (AXML) — o'qish va (demo uchun) yozish.

Decoder real APK fayllardagi AndroidManifest.xml ni o'qiydi: UTF-8 va UTF-16
satr havzalari, resurs ID xaritasi, buzilgan (obfuskatsiyalangan) fayllarga
chidamli. Encoder faqat demo-namunalar yaratish uchun ishlatiladi.
"""
import struct

RES_XML_TYPE = 0x0003
RES_STRING_POOL_TYPE = 0x0001
RES_XML_RESOURCE_MAP_TYPE = 0x0180
RES_XML_START_NAMESPACE = 0x0100
RES_XML_END_NAMESPACE = 0x0101
RES_XML_START_ELEMENT = 0x0102
RES_XML_END_ELEMENT = 0x0103

ANDROID_NS = "http://schemas.android.com/apk/res/android"

# Android atribut resurs ID lari (frameworks/base/core/res/res/values/public.xml)
ATTR_IDS = {
    "label": 0x01010001, "icon": 0x01010002, "name": 0x01010003,
    "permission": 0x01010006, "exported": 0x01010010, "enabled": 0x0101000e,
    "priority": 0x0101001c, "minSdkVersion": 0x0101020c,
    "versionCode": 0x0101021b, "versionName": 0x0101021c,
    "targetSdkVersion": 0x01010270, "excludeFromRecents": 0x01010017,
    "resource": 0x01010025, "theme": 0x01010000, "debuggable": 0x0101000f,
    "allowBackup": 0x01010280, "usesCleartextTraffic": 0x010104ec,
}
ID_TO_ATTR = {v: k for k, v in ATTR_IDS.items()}

TYPE_REFERENCE = 0x01
TYPE_STRING = 0x03
TYPE_INT_DEC = 0x10
TYPE_INT_HEX = 0x11
TYPE_INT_BOOLEAN = 0x12


# ----------------------------------------------------------------- decoder
def _read_string_pool(buf, off):
    (typ, hsize, size, count, style_count, flags, strings_start, _styles_start) = \
        struct.unpack_from("<HHIIIIII", buf, off)
    utf8 = bool(flags & 0x100)
    offsets = struct.unpack_from("<%dI" % count, buf, off + hsize) if count else ()
    base = off + strings_start
    out = []
    for o in offsets:
        p = base + o
        try:
            if utf8:
                n = buf[p]; p += 1
                if n & 0x80:
                    p += 1
                ln = buf[p]; p += 1
                if ln & 0x80:
                    ln = ((ln & 0x7F) << 8) | buf[p]; p += 1
                out.append(buf[p:p + ln].decode("utf-8", "replace"))
            else:
                ln = struct.unpack_from("<H", buf, p)[0]; p += 2
                if ln & 0x8000:
                    ln = ((ln & 0x7FFF) << 16) | struct.unpack_from("<H", buf, p)[0]; p += 2
                out.append(buf[p:p + ln * 2].decode("utf-16-le", "replace"))
        except Exception:
            out.append("")
    return out, size


def decode(buf):
    """AXML -> element daraxti: {'tag','attrs','children'}. Xatoda ValueError."""
    if len(buf) < 8:
        raise ValueError("AXML juda qisqa")
    typ, hsize, total = struct.unpack_from("<HHI", buf, 0)
    if typ != RES_XML_TYPE:
        raise ValueError("AXML sarlavhasi noto'g'ri")
    strings, res_ids = [], []
    root = {"tag": "#root", "attrs": {}, "children": []}
    stack = [root]
    off = hsize
    end = min(len(buf), total if total > 8 else len(buf))
    guard = 0
    while off + 8 <= end and guard < 200000:
        guard += 1
        ctype, chsize, csize = struct.unpack_from("<HHI", buf, off)
        if csize < 8:
            break
        if ctype == RES_STRING_POOL_TYPE:
            strings, _ = _read_string_pool(buf, off)
        elif ctype == RES_XML_RESOURCE_MAP_TYPE:
            n = (csize - chsize) // 4
            res_ids = list(struct.unpack_from("<%dI" % n, buf, off + chsize))
        elif ctype == RES_XML_START_ELEMENT:
            p = off + 16
            ns_i, name_i, a_start, a_size, a_count = struct.unpack_from("<iiHHH", buf, p)
            tag = strings[name_i] if 0 <= name_i < len(strings) else "?"
            attrs = {}
            ap = p + a_start
            for k in range(a_count):
                a_ns, a_name, a_raw, _sz, _r0, dtype, data = struct.unpack_from("<iiiHBBI", buf, ap + k * max(a_size, 20))
                aname = strings[a_name] if 0 <= a_name < len(strings) else ""
                if (not aname or aname.isspace()) and 0 <= a_name < len(res_ids):
                    aname = ID_TO_ATTR.get(res_ids[a_name], "0x%08x" % res_ids[a_name])
                elif 0 <= a_name < len(res_ids) and res_ids[a_name] in ID_TO_ATTR:
                    aname = ID_TO_ATTR[res_ids[a_name]]  # obfuskatsiyaga qarshi
                if a_raw >= 0 and a_raw < len(strings):
                    val = strings[a_raw]
                elif dtype == TYPE_STRING and data < len(strings):
                    val = strings[data]
                elif dtype == TYPE_INT_BOOLEAN:
                    val = data != 0
                elif dtype in (TYPE_INT_DEC, TYPE_INT_HEX):
                    val = data
                elif dtype == TYPE_REFERENCE:
                    val = "@0x%08x" % data
                else:
                    val = data
                attrs[aname] = val
            el = {"tag": tag, "attrs": attrs, "children": []}
            stack[-1]["children"].append(el)
            stack.append(el)
        elif ctype == RES_XML_END_ELEMENT:
            if len(stack) > 1:
                stack.pop()
        off += csize
    return root, strings


def find_all(node, tag):
    for ch in node["children"]:
        if ch["tag"] == tag:
            yield ch
        yield from find_all(ch, tag)


# ----------------------------------------------------------------- encoder
class _Pool:
    def __init__(self, attr_names):
        self.items, self.idx = [], {}
        for a in attr_names:  # resurs xaritasi uchun birinchi bo'lishi shart
            self.add(a)

    def add(self, s):
        if s not in self.idx:
            self.idx[s] = len(self.items)
            self.items.append(s)
        return self.idx[s]

    def build(self):
        offs, data = [], b""
        for s in self.items:
            offs.append(len(data))
            enc = s.encode("utf-16-le")
            data += struct.pack("<H", len(s)) + enc + b"\x00\x00"
        while len(data) % 4:
            data += b"\x00"
        n = len(self.items)
        hsize = 28
        strings_start = hsize + 4 * n
        size = strings_start + len(data)
        return struct.pack("<HHIIIIII", RES_STRING_POOL_TYPE, hsize, size, n, 0, 0, strings_start, 0) + \
            struct.pack("<%dI" % n, *offs) + data


def encode(tree):
    """tree: (tag, {attr: value}, [children]) — android: atributlari nomi bilan."""
    attr_names = []

    def collect(node):
        for k in node[1]:
            if k not in attr_names:
                attr_names.append(k)
        for c in node[2]:
            collect(c)
    collect(tree)
    attr_names.sort(key=lambda a: a not in ATTR_IDS)
    mapped = [a for a in attr_names if a in ATTR_IDS]
    pool = _Pool(mapped)
    ns_uri = pool.add(ANDROID_NS)
    ns_prefix = pool.add("android")
    for a in attr_names:
        pool.add(a)
    body = b""
    line = [1]

    def el(node):
        nonlocal body
        tag, attrs, kids = node
        name_i = pool.add(tag)
        abin = b""
        for k, v in attrs.items():
            a_name = pool.idx[k]
            ns = ns_uri if k in ATTR_IDS else -1
            if isinstance(v, bool):
                raw, dtype, data = -1, TYPE_INT_BOOLEAN, 0xFFFFFFFF if v else 0
            elif isinstance(v, int):
                raw, dtype, data = -1, TYPE_INT_DEC, v
            else:
                si = pool.add(str(v))
                raw, dtype, data = si, TYPE_STRING, si
            abin += struct.pack("<iiiHBBI", ns, a_name, raw, 8, 0, dtype, data)
        n = len(attrs)
        chunk = struct.pack("<HHIIi", RES_XML_START_ELEMENT, 16, 36 + 20 * n, line[0], -1) + \
            struct.pack("<iiHHHHHH", -1, name_i, 20, 20, n, 0, 0, 0) + abin
        body += chunk
        line[0] += 1
        for c in kids:
            el(c)
        body += struct.pack("<HHIIiii", RES_XML_END_ELEMENT, 16, 24, line[0], -1, -1, name_i)
        line[0] += 1

    el(tree)
    ns_start = struct.pack("<HHIIiii", RES_XML_START_NAMESPACE, 16, 24, 0, -1, ns_prefix, ns_uri)
    ns_end = struct.pack("<HHIIiii", RES_XML_END_NAMESPACE, 16, 24, line[0], -1, ns_prefix, ns_uri)
    rmap = struct.pack("<HHI", RES_XML_RESOURCE_MAP_TYPE, 8, 8 + 4 * len(mapped)) + \
        struct.pack("<%dI" % len(mapped), *[ATTR_IDS[a] for a in mapped])
    sp = pool.build()
    payload = sp + rmap + ns_start + body + ns_end
    return struct.pack("<HHI", RES_XML_TYPE, 8, 8 + len(payload)) + payload
