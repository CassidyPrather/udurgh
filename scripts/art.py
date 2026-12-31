#!/usr/bin/env python3
"""Pictures for the walls of los petit usagi: from a file here to the server that the world fetches them from.

    scripts/art.py add dusk.png --title "Dusk" --by "Somebody" [--when 2024] [--set name] [--hang "Rain/photo"]
    scripts/art.py places            tell the server which places the world has now (dist/art-places.json, which putting
                                     the world together writes)
    scripts/art.py key               fetch the secret part of the address into UserSettings/art.key, for an upload from here
    scripts/art.py list              or any other command of "usagi art": pieces, hang, take, name, delete

--host NAME, or UDURGH_HOST, says which server; ssh has to let you in. Nothing that goes up is kept in the repository.
Adding needs: pip install pillow etcpak astc-encoder-py
"""
import argparse
import base64
import json
import os
import shlex
import subprocess
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KEY = os.path.join(HERE, "UserSettings", "art.key")
LONG = {"pc": 1024, "quest": 640}  # texels along the longer side


def ask(host, words, sent=None):
    """Runs "usagi art ..." on the server and returns what it said."""
    done = subprocess.run(["ssh", "-o", "BatchMode=yes", host, "usagi art " + " ".join(map(shlex.quote, words))], input=sent, capture_output=True)
    said = done.stdout.decode(errors="replace").strip()
    if done.returncode:
        sys.exit(said or done.stderr.decode(errors="replace").strip() or "the server said no")
    return said


def smaller(picture, wide, high):
    from PIL import Image
    return picture.resize((wide, high), Image.LANCZOS)


def packed(picture, kind):
    """A picture and its smaller copies as the graphics card keeps them, the bottom row first."""
    from PIL import Image
    most = max(picture.size)
    scale = min(1, LONG[kind] / most)
    # Blocks of four, so that every graphics card takes it.
    wide, high = (max(4, round(side * scale / 4) * 4) for side in picture.size)
    mips = max(wide, high).bit_length()
    data = b""
    for m in range(mips):
        size = max(1, wide >> m), max(1, high >> m)
        one = smaller(picture, *size).transpose(Image.FLIP_TOP_BOTTOM)
        if kind == "pc":
            import etcpak
            # The encoder wants whole blocks; the smallest copies are filled up from their own edge.
            full = tuple((side + 3) // 4 * 4 for side in size)
            if full != size:
                padded = one.resize(full, Image.NEAREST)
                padded.paste(one, (0, 0))
                one = padded
            data += bytes(etcpak.compress_bc7(one.tobytes(), *full))
        else:
            data += astc(one)
    return {"width": wide, "height": high, "mips": mips, "format": "BC7" if kind == "pc" else "ASTC_6x6", "data": base64.b64encode(data).decode()}


_astc = None


def astc(picture):
    global _astc
    import astc_encoder as a
    if _astc is None:
        config = a.ASTCConfig(a.ASTCProfile.LDR_SRGB, 6, 6, 1, 80)
        _astc = a.ASTCContext(config), a.ASTCSwizzle.from_str("RGBA")
    context, swizzle = _astc
    image = a.ASTCImage(a.ASTCType.U8, *picture.size, 1, data=picture.tobytes())
    return context.compress(image, swizzle)


def read(path):
    from PIL import Image, ImageOps
    Image.MAX_IMAGE_PIXELS = None
    picture = ImageOps.exif_transpose(Image.open(path)).convert("RGBA")
    # Nothing shows through a painting.
    whole = Image.new("RGBA", picture.size, "white")
    whole.alpha_composite(picture)
    return whole


def main(argv):
    sys.stdout.reconfigure(errors="replace")
    if not argv or argv[0] in ("-h", "--help", "help"):
        print(__doc__)
        return 0
    host = os.environ.get("UDURGH_HOST", "")
    if "--host" in argv:
        at = argv.index("--host")
        host = argv[at + 1]
        argv = argv[:at] + argv[at + 2:]
    if not host:
        sys.exit("which server? --host NAME or UDURGH_HOST")
    if argv[0] == "add":
        parse = argparse.ArgumentParser(prog="art.py add")
        parse.add_argument("file")
        for field in ("title", "by", "when", "set", "url", "hang"):
            parse.add_argument("--" + field, default="")
        a = parse.parse_args(argv[1:])
        picture = read(a.file)
        came = {field: getattr(a, field) for field in ("title", "by", "when", "set", "url")}
        came.update({kind: packed(picture, kind) for kind in LONG})
        number = ask(host, ["add"], json.dumps(came).encode())
        print(number, a.title or os.path.basename(a.file))
        if a.hang:
            print(ask(host, ["hang", a.hang, number]))
        return 0
    if argv[0] == "places" and len(argv) == 1:
        with open(os.path.join(HERE, "dist", "art-places.json"), "rb") as f:
            print(ask(host, ["places"], f.read()))
        return 0
    if argv[0] == "key" and len(argv) == 1:
        os.makedirs(os.path.dirname(KEY), exist_ok=True)
        with open(KEY, "w") as f:
            f.write(ask(host, ["key"]))
        print("in", os.path.relpath(KEY, HERE))
        return 0
    print(ask(host, argv))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
