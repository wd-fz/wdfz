"""Repack existing JPEGs under their original ceilings without resizing."""

import subprocess
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image


def _read_dct(path):
    import jpeglib

    data = jpeglib.read_dct(str(path))
    # Materialize CODING data before changing the source file.
    _ = data.Y
    return data


def compact(actor, dest, source):
    """Small changes to GLB bounds can lengthen its JSON chunk."""
    from rotation_fit import budget_save

    from fidelity.assets import Asset

    if dest.stat().st_size <= source.stat().st_size:
        return
    from glbio import Glb
    from relief import pack

    def exact_numbers(value):
        if isinstance(value, float) and value in (0.0, 1.0, -1.0):
            return int(value)
        if isinstance(value, dict):
            return {k: exact_numbers(v) for k, v in value.items()}
        if isinstance(value, list):
            return [exact_numbers(v) for v in value]
        return value

    # Numeric glTF fields can be represented by exact integers. Keep
    # identifiers, integer-valued extras and animation bytes intact.
    parsed = Glb(dest)
    for mat in parsed.doc.get("materials", []):
        for k in ("pbrMetallicRoughness", "emissiveFactor"):
            if k in mat:
                mat[k] = exact_numbers(mat[k])
    pack(parsed, dest, {})
    if dest.stat().st_size <= source.stat().st_size:
        return
    with TemporaryDirectory() as tmp:
        f = Path(tmp) / "source.jpg"
        d = Path(tmp) / "result.jpg"
        snapshot = Path(tmp) / dest.name
        snapshot.write_bytes(dest.read_bytes())
        for i, s in sorted(
            enumerate(actor.doc["images"]), key=lambda p: len(actor.g.image_bytes(p[0]))
        ):
            if s.get("mimeType") != "image/jpeg":
                continue
            buf = actor.g.image_bytes(i)
            f.write_bytes(buf)
            x = _read_dct(f)
            x.write_dct(str(d), flags=["+OPTIMIZE_CODING"])
            if d.stat().st_size >= len(buf):
                continue
            if not np.array_equal(np.array(Image.open(f)), np.array(Image.open(d))):
                raise ValueError("JPEG entropy optimization changed RGB")
            actor.changes[s["bufferView"]] = d.read_bytes()
            test = Asset(snapshot)
            test.changes = actor.changes.copy()
            budget_save(test, dest)
            if dest.stat().st_size <= source.stat().st_size:
                return
        raise ValueError(f"No available space for the new GLB bounds of {source.name}")


def seated_cloth(source, pixels):
    """Protect the original dark trouser island. Recode only the coat."""
    with TemporaryDirectory() as tmp:
        f = Path(tmp) / "source.jpg"
        d = Path(tmp) / "adjusted.jpg"
        out = Path(tmp) / "result.jpg"
        f.write_bytes(source)
        before = _read_dct(f)
        im = Image.open(BytesIO(source))
        if im.size != (2048, 1024) or not np.array_equal(
            before.samp_factor, [[2, 2], [1, 1], [1, 1]]
        ):
            raise ValueError("Unexpected X05 atlas")
        for gain in (1.0, 0.82, 0.62, 0.38, 0.24):
            base = np.asarray(im).astype(np.float32)
            developed = base + gain * (pixels - base)
            rgb = Image.fromarray(np.clip(np.rint(developed), 0, 255).astype(np.uint8))
            # Keep the original quantization in all channels.
            rgb.save(d, subsampling=2, qtables=im.quantization)
            after = _read_dct(d)
            if not np.array_equal(before.qt, after.qt):
                raise ValueError("Changed quantization")
            for x, y in zip(
                [before.Y, before.Cb, before.Cr],
                [after.Y, after.Cb, after.Cr],
                strict=True,
            ):
                n = 2048 // x.shape[1]
                roi = np.s_[480 // n :, 1088 // n : 1648 // n]
                y[roi] = x[roi]
            packed = Path(tmp) / "packed.jpg"
            after.write_dct(str(packed), flags=["+OPTIMIZE_CODING"])
            subprocess.run(
                [
                    "jpegtran",
                    "-progressive",
                    "-optimize",
                    "-outfile",
                    str(out),
                    str(packed),
                ],
                check=True,
            )
            print(gain, out.stat().st_size - len(source))
            if out.stat().st_size <= len(source):
                return out.read_bytes()
    raise ValueError("Seated coat byte budget")


def seat_scans(rgb_jpeg, limit):
    """Fit the R05 atlas without changing colour samples or quantization."""
    with TemporaryDirectory() as folder:
        work = Path(folder)
        source = work / "source.jpg"
        source.write_bytes(rgb_jpeg)
        recipe = work / "seat.scans"
        # DC for all three channels. Refine the two lowest frequencies
        # separately from the fine luma, leaving chroma at full precision.
        recipe.write_text(
            "0,1,2: 0 0 0 0;\n0: 1 2 0 1;\n0: 3 63 0 1;\n"
            "0: 1 63 1 0;\n1: 1 63 0 0;\n2: 1 63 0 0;\n",
            encoding="ascii",
        )
        result = subprocess.run(
            ["jpegtran", "-optimize", "-scans", str(recipe), str(source)],
            stdout=subprocess.PIPE,
            check=True,
        ).stdout
        before = np.asarray(Image.open(source).convert("RGB"))
        after = np.asarray(Image.open(BytesIO(result)).convert("RGB"))
        if not np.array_equal(before, after):
            raise ValueError("Unexpected RGB change from JPEG scan order")
        if len(result) > limit:
            raise ValueError(f"R05 atlas over budget: {len(result)} > {limit}")
        print("R05 atlas original RGB retained", len(rgb_jpeg), "->", len(result))
        return result
