"""Reads the crockery's .glb files, which are packed with EXT_meshopt_compression: Blender cannot open those.

What is packed and how is written down at https://github.com/KhronosGroup/glTF/tree/main/extensions/2.0/Vendor/EXT_meshopt_compression
Only what these files use is here: attributes of version 0, triangles of version 1, no filters.
"""
import json
import struct

import numpy as np

TYPES = {5120: "i1", 5121: "u1", 5122: "<i2", 5123: "<u2", 5125: "<u4", 5126: "<f4"}
WIDE = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}


def attributes(data, count, stride):
    """Bytes are kept a column at a time, sixteen to a group, as what each adds to the one before."""
    if data[0] != 0xA0:
        raise ValueError(f"packed attributes of a kind this does not know: {data[0]:#x}")
    out, last = np.zeros((count, stride), np.uint8), list(data[len(data) - stride:])
    at, block = 1, min((8192 // stride) & ~15, 256)
    for start in range(0, count, block):
        n = min(block, count - start)
        groups = (n + 15) // 16
        for k in range(stride):
            head = data[at:at + (groups + 3) // 4]
            at += len(head)
            column = []
            for g in range(groups):
                bits = (0, 2, 4, 8)[head[g // 4] >> (g % 4 * 2) & 3]
                if bits == 0:
                    column += [0] * 16
                elif bits == 8:
                    column += data[at:at + 16]
                    at += 16
                else:
                    small = data[at:at + 2 * bits]
                    at += 2 * bits
                    top = (1 << bits) - 1
                    for byte in small:
                        for shift in range(8 - bits, -1, -bits):
                            v = byte >> shift & top
                            if v == top:        # too large for so few bits: it comes after the group
                                v = data[at]
                                at += 1
                            column.append(v)
            v = last[k]
            for i in range(n):
                v = v + (column[i] >> 1 ^ -(column[i] & 1)) & 255
                out[start + i, k] = v
            last[k] = v
    return out.tobytes()


def triangles(data, count):
    """Each triangle as an edge or a corner that was seen a moment ago, and what is new."""
    if data[0] != 0xE1:
        raise ValueError(f"packed triangles of a kind this does not know: {data[0]:#x}")
    out, edges, corners = [], [(0, 0)] * 16, [0] * 16        # the newest first
    aux, at, new, last = data[len(data) - 16:], 1 + count // 3, 0, 0

    def number():
        nonlocal at, last
        v = shift = 0
        while True:
            byte = data[at]
            at += 1
            v |= (byte & 127) << shift
            shift += 7
            if byte < 128:
                last += v >> 1 ^ -(v & 1)
                return last

    def edge(*ab):
        edges.insert(0, ab)
        edges.pop()

    def corner(v):
        corners.insert(0, v)
        corners.pop()

    for i in range(count // 3):
        code = data[1 + i]
        if code < 0xF0:
            a, b = edges[code >> 4]
            c, fresh = code & 15, True
            if c == 0:
                c, new = new, new + 1
            elif c < 13:
                c, fresh = corners[c], False
            elif c < 15:
                c = last = last + (-1 if c == 13 else 1)
            else:
                c = number()
            if fresh:
                corner(c)
            edge(c, b)
            edge(a, c)
        else:
            if code < 0xFE:
                ways = (0, aux[code & 15] >> 4, aux[code & 15] & 15)
                far = 16
            else:
                pair = data[at]
                at += 1
                if pair == 0:
                    new = 0
                ways, far = (0 if code == 0xFE else 15, pair >> 4, pair & 15), 15
            seen, abc = list(corners), []
            for w in ways:                      # what is new counts up before anything is read from the rest
                if w == 0:
                    abc.append(new)
                    new += 1
                else:
                    abc.append(None if w == far else seen[w - 1])
            abc = [number() if v is None else v for v in abc]
            for v, w in zip(abc, ways):
                if w == 0 or w == far:
                    corner(v)
            a, b, c = abc
            edge(b, a)
            edge(c, b)
            edge(a, c)
        out += (a, b, c)
    return np.array(out).reshape(-1, 3)


def unpack(path):
    """(corners, places in the picture, triangles, {name: a picture's file}) of a model with one mesh in it."""
    raw = open(path, "rb").read()
    n = struct.unpack_from("<I", raw, 12)[0]
    doc, blob = json.loads(raw[20:20 + n]), raw[28 + n:]

    def view(i):
        v = doc["bufferViews"][i]
        packed = v.get("extensions", {}).get("EXT_meshopt_compression")
        if not packed:
            return blob[v.get("byteOffset", 0):][:v["byteLength"]]
        if packed.get("filter", "NONE") != "NONE":
            raise ValueError("this one is filtered")
        data = blob[packed.get("byteOffset", 0):][:packed["byteLength"]]
        return attributes(data, packed["count"], packed["byteStride"])

    def values(i):
        a = doc["accessors"][i]
        kind, wide = np.dtype(TYPES[a["componentType"]]), WIDE[a["type"]]
        data = np.frombuffer(view(a["bufferView"]), np.uint8).reshape(a["count"], -1)[:, :kind.itemsize * wide]
        v = np.frombuffer(data.tobytes(), kind).reshape(a["count"], wide).astype(float)
        return v / np.iinfo(kind).max if a.get("normalized") else v

    (mesh,), (part,) = doc["meshes"], doc["meshes"][0]["primitives"]
    index = doc["accessors"][part["indices"]]
    packed = doc["bufferViews"][index["bufferView"]]["extensions"]["EXT_meshopt_compression"]
    faces = triangles(blob[packed.get("byteOffset", 0):][:packed["byteLength"]], index["count"])
    return values(part["attributes"]["POSITION"]), values(part["attributes"]["TEXCOORD_0"]), faces, {p["name"]: view(p["bufferView"]) for p in doc["images"]}
