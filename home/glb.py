"""The house as a 3D file (binary glTF 2.0) that other programs open: Pascal, Blender, three.js, a browser. Metres, y up.

One node for every part that stands somewhere, named and with its building step and its text in `extras`; one mesh for every kind.
"""
import json
import struct

from . import shape

CLEAR = {"glass": 0.35, "snow": 0.6}                # how solid a see-through look is
METAL = {"steel": 0.6, "rod": 0.8, "screw": 0.7}


def linear(hex_colour):
    """#rrggbb as glTF wants it: light, not the eye's scale."""
    out = []
    for i in (1, 3, 5):
        c = int(hex_colour[i:i + 2], 16) / 255
        out.append(round(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4, 4))
    return out


def material(look, design):
    clear = CLEAR.get(look)
    out = {"name": look, "pbrMetallicRoughness": {"baseColorFactor": [*linear(shape.colour(look, design)), clear or 1], "metallicFactor": METAL.get(look, 0), "roughnessFactor": 0.45 if look in METAL else 0.8}}
    return {**out, "alphaMode": "BLEND"} if clear else out


def triangles(pieces):
    """Corners and normals of all faces of some solids, and the order that makes triangles of them."""
    points, normals, order = [], [], []
    for solid in pieces:
        for face in shape.faces(solid, (0, 0, 0)):
            a, b, c = face[0], face[1], face[2]
            u, v = [q - p for p, q in zip(a, b)], [q - p for p, q in zip(a, c)]
            n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]]
            size = sum(x * x for x in n) ** 0.5
            if size < 1e-12:                                    # a face without area
                continue
            first = len(points)
            points += face
            normals += [[x / size for x in n]] * len(face)
            order += [i for k in range(1, len(face) - 1) for i in (first, first + k, first + k + 1)]
    return points, normals, order


def pack(gltf, data):
    text = json.dumps(gltf, ensure_ascii=False, separators=(",", ":")).encode()
    text += b" " * (-len(text) % 4)
    data += b"\0" * (-len(data) % 4)
    return struct.pack("<4sII", b"glTF", 2, 28 + len(text) + len(data)) + struct.pack("<I4s", len(text), b"JSON") + text + struct.pack("<I4s", len(data), b"BIN\0") + data


def write(design, world, site="inland"):
    """The bytes of a .glb file. site: whose ground screws to draw, "inland" or "coast"."""
    parts = [p for p in shape.parts(design, world) if p["stage"] and p["only"] in ("", site)]
    if not parts:
        raise ValueError(f"nobody has drawn {design['name']}")
    looks = list(dict.fromkeys(p["look"] for p in parts))
    nodes, meshes, accessors, views, data = [{"name": design["name"], "children": []}], [], [], [], bytearray()

    def store(values, form, component, kind, target, limits=False):
        flat = [x for v in values for x in v] if kind == "VEC3" else values
        views.append({"buffer": 0, "byteOffset": len(data), "byteLength": len(flat) * struct.calcsize(form), "target": target})
        data.extend(struct.pack(f"<{len(flat)}{form}", *flat))
        data.extend(b"\0" * (-len(data) % 4))
        accessor = {"bufferView": len(views) - 1, "componentType": component, "count": len(values), "type": kind}
        if limits:                                              # as the file holds them, in 32 bits
            stored = [struct.unpack("<3f", struct.pack("<3f", *v)) for v in values]
            accessor |= {"min": [min(v[k] for v in stored) for k in range(3)], "max": [max(v[k] for v in stored) for k in range(3)]}
        accessors.append(accessor)
        return len(accessors) - 1

    for p in parts:
        points, normals, order = triangles(p["pieces"])
        small = len(points) < 65536
        meshes.append({"name": p["name"], "primitives": [{"attributes": {"POSITION": store(points, "f", 5126, "VEC3", 34962, True), "NORMAL": store(normals, "f", 5126, "VEC3", 34962)},
                                                          "indices": store(order, "H" if small else "I", 5123 if small else 5125, "SCALAR", 34963), "material": looks.index(p["look"])}]})
        for at in p["at"]:
            node = {"name": p["name"], "mesh": len(meshes) - 1, "extras": {"stage": p["stage"], "about": p["about"]}}
            if any(at):
                node["translation"] = [float(x) for x in at]
            nodes[0]["children"].append(len(nodes))
            nodes.append(node)
    return pack({"asset": {"version": "2.0", "generator": "portable-home"}, "scene": 0, "scenes": [{"name": design["name"], "nodes": [0]}], "nodes": nodes, "meshes": meshes, "accessors": accessors,
                 "bufferViews": views, "buffers": [{"byteLength": len(data)}], "materials": [material(look, design) for look in looks]}, bytes(data))
