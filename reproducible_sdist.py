"""
Make setuptools/uv-produced sdists bit-reproducible.

setuptools embeds build-time mtimes (root dir, freshly generated PKG-INFO),
the invoking user's uid/gid/uname/gname and a gzip header mtime into
``*.tar.gz`` sdists, and (as of setuptools 80.x, tested 2026-12-12) ignores
``SOURCE_DATE_EPOCH`` for those fields. Two builds of identical tree content
therefore produce different sha256 sums.

This helper repacks an sdist deterministically instead of chasing the build
backend:
- every tar member gets a fixed mtime (``SOURCE_DATE_EPOCH``, default 0),
  uid/gid 0 and empty uname/gname, and the original member order is kept
  (setuptools order is itself deterministic);
- the outer gzip stream is written with mtime=0.

Usage: python3 reproducible_sdist.py <in.tar.gz> [<out.tar.gz>]
(rewrites in place without the second argument)

Run ``python3 reproducible_sdist.py --self-test`` to check determinism of the
normalization itself.
"""

import gzip
import io
import os
import sys
import tarfile
import tempfile

NORMAL_MTIME = int(os.environ.get("SOURCE_DATE_EPOCH", "0"))


def normalize(path: str, out_path: str = None) -> str:
    """Rewrite the sdist at ``path`` with deterministic metadata; returns the output path."""
    out_path = out_path or path
    with open(path, "rb") as f:
        raw = gzip.decompress(f.read())
    buf = io.BytesIO(raw)
    result = io.BytesIO()
    with tarfile.open(fileobj=buf) as src, tarfile.open(fileobj=result, mode="w") as dst:
        for member in src.getmembers():
            if member.type in (tarfile.XHDTYPE, getattr(tarfile, "XGLTYPE", ""), tarfile.SOLARIS_XHDTYPE):
                # PAX extended headers may smuggle the old mtime in; drop them,
                # the rebuilt plain headers carry all needed information
                continue
            info = tarfile.TarInfo(member.name)
            info.type = member.type
            info.mode = member.mode & 0o7777
            info.size = member.size
            info.mtime = NORMAL_MTIME
            info.linkname = member.linkname
            fileobj = src.extractfile(member) if member.isfile() else None
            dst.addfile(info, fileobj)
    data = gzip.compress(result.getvalue(), mtime=0)
    with open(out_path, "wb") as f:
        f.write(data)
    return out_path


def _self_test() -> bool:
    import hashlib

    with tempfile.TemporaryDirectory() as d:
        src = os.path.join(d, "temci-0.tar.gz")
        payload = b"hello temci"
        with open(src, "wb") as outer:
            with gzip.GzipFile(fileobj=outer, mode="wb", mtime=999999999) as g:
                with tarfile.open(fileobj=g, mode="w") as t:
                    info = tarfile.TarInfo("temci-0/x")
                    info.size = len(payload)
                    info.mtime = 1234567890
                    info.uid, info.gid = os.getuid(), os.getgid()
                    info.uname, info.gname = "someone", "staff"
                    t.addfile(info, io.BytesIO(payload))
        a = os.path.join(d, "a.tar.gz")
        b = os.path.join(d, "b.tar.gz")
        normalize(src, a)
        normalize(src, b)
        hash_a = hashlib.sha256(open(a, "rb").read()).hexdigest()
        hash_b = hashlib.sha256(open(b, "rb").read()).hexdigest()
        # content must survive normalization
        with tarfile.open(a) as t:
            survived = t.extractfile("temci-0/x").read()
        return hash_a == hash_b and survived == payload


if __name__ == "__main__":
    if sys.argv[1:] == ["--self-test"]:
        sys.exit(0 if _self_test() else 1)
    if len(sys.argv) < 2:
        print(__doc__, file=sys.stderr)
        sys.exit(2)
    out = sys.argv[2] if len(sys.argv) > 2 else None
    print(normalize(sys.argv[1], out))
