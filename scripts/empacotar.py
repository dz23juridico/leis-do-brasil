#!/usr/bin/env python3
"""Build and validate the Git archive used by the DZ23 Essential package.

Usage:
    python scripts/empacotar.py <commit> <output.tar.gz> [--prefix PREFIX]

The archive is validated after creation.  A non-zero exit code means that the
archive must not be used as an app package.
"""

from __future__ import annotations

import argparse
import gzip
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
from typing import Iterable


MAX_COMPRESSED = 512 * 1024 * 1024
MAX_UNCOMPRESSED = 2 * 1024 * 1024 * 1024
MAX_ENTRIES = 250_000
MAX_PATH_BYTES = 97
MAX_FILENAME_BYTES = 100
MAX_SEARCHABLE_FILES = 450
MAX_SEARCHABLE_BYTES = 40 * 1024 * 1024

_PAX_TYPES = {b"x", b"g"}
_FORBIDDEN_TYPES = {
    tarfile.SYMTYPE,
    tarfile.LNKTYPE,
    tarfile.CHRTYPE,
    tarfile.BLKTYPE,
    tarfile.FIFOTYPE,
    tarfile.CONTTYPE,
}


class PackageError(RuntimeError):
    """A package validation failure."""


def _utf8_len(value: str) -> int:
    return len(value.encode("utf-8"))


def _git_archive(repo: Path, commit: str, output: Path, prefix: str) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    command = ["git", "archive", "--format=tar", f"--prefix={prefix}", commit]
    try:
        with tempfile.NamedTemporaryFile(
            prefix="leis-do-brasil-", suffix=".tar", dir=output.parent, delete=False
        ) as raw_stream:
            raw_path = Path(raw_stream.name)
        try:
            with raw_path.open("wb") as raw_stream:
                result = subprocess.run(
                    command,
                    cwd=repo,
                    stdout=raw_stream,
                    stderr=subprocess.PIPE,
                    check=False,
                )
            if result.returncode != 0:
                details = result.stderr.decode(errors="replace").strip()
                raise PackageError(f"git archive falhou (exit {result.returncode}): {details}")
            with output.open("wb") as output_stream:
                with gzip.GzipFile(
                    fileobj=output_stream, mode="wb", compresslevel=9, mtime=0
                ) as compressed:
                    _copy_without_pax(raw_path, compressed)
        finally:
            raw_path.unlink(missing_ok=True)
    except OSError:
        output.unlink(missing_ok=True)
        raise


def _copy_without_pax(raw_path: Path, destination: object) -> None:
    """Copy a TAR stream while dropping PAX records emitted by Git."""
    # ``destination`` is a binary file-like object; keeping this helper small
    # avoids accepting arbitrary archive members or rewriting their contents.
    with raw_path.open("rb") as source:
        while True:
            header = source.read(512)
            if not header:
                break
            if len(header) != 512:
                raise PackageError("TAR Git truncado: cabeçalho incompleto")
            if header == b"\0" * 512:
                destination.write(header)
                tail = source.read(512)
                if tail:
                    destination.write(tail)
                break
            typeflag = header[156:157]
            size_field = header[124:136].rstrip(b"\0 ") or b"0"
            try:
                size = int(size_field, 8)
            except ValueError as exc:
                raise PackageError("TAR Git inválido: tamanho ilegível") from exc
            payload_size = (size + 511) // 512 * 512
            payload = source.read(payload_size)
            if len(payload) != payload_size:
                raise PackageError("TAR Git truncado: conteúdo incompleto")
            if typeflag in _PAX_TYPES:
                continue
            destination.write(header)
            destination.write(payload)


def _raw_pax_types(archive: Path) -> set[bytes]:
    """Inspect TAR headers directly so hidden PAX records are not missed."""
    types: set[bytes] = set()
    with gzip.open(archive, "rb") as stream:
        while True:
            header = stream.read(512)
            if not header or header == b"\0" * 512:
                break
            if len(header) != 512:
                raise PackageError("TAR truncado: cabeçalho incompleto")
            typeflag = header[156:157]
            if typeflag in _PAX_TYPES:
                types.add(typeflag)
            size_field = header[124:136].rstrip(b"\0 ") or b"0"
            try:
                size = int(size_field, 8)
            except ValueError as exc:
                raise PackageError("TAR inválido: tamanho de membro ilegível") from exc
            skip = (size + 511) // 512 * 512
            if skip:
                stream.seek(skip, os.SEEK_CUR)
    return types


def _iter_members(archive: Path) -> Iterable[tarfile.TarInfo]:
    try:
        with tarfile.open(archive, mode="r:gz") as tar:
            yield from tar.getmembers()
    except (tarfile.TarError, OSError) as exc:
        raise PackageError(f"TAR inválido ou ilegível: {exc}") from exc


def _validate(archive: Path) -> dict[str, int]:
    compressed = archive.stat().st_size
    if compressed > MAX_COMPRESSED:
        raise PackageError(f"compactado acima do limite: {compressed} > {MAX_COMPRESSED}")

    pax_types = _raw_pax_types(archive)
    if pax_types:
        rendered = ",".join(flag.decode("ascii") for flag in sorted(pax_types))
        raise PackageError(f"membros PAX estendidos encontrados: {rendered}")

    members = list(_iter_members(archive))
    if len(members) > MAX_ENTRIES:
        raise PackageError(f"entradas acima do limite: {len(members)} > {MAX_ENTRIES}")

    uncompressed = 0
    searchable_files = 0
    searchable_bytes = 0
    for member in members:
        member_path = member.name.replace("\\", "/")
        path_bytes = _utf8_len(member_path)
        filename_bytes = _utf8_len(Path(member_path).name)
        if path_bytes > MAX_PATH_BYTES:
            raise PackageError(
                f"caminho acima de {MAX_PATH_BYTES} bytes: {member_path!r} ({path_bytes})"
            )
        if filename_bytes > MAX_FILENAME_BYTES:
            raise PackageError(
                f"nome de arquivo acima de {MAX_FILENAME_BYTES} bytes: {member_path!r}"
            )
        if member.issym() or member.islnk() or member.type in _FORBIDDEN_TYPES:
            raise PackageError(f"tipo de membro proibido: {member_path!r} ({member.type!r})")
        if member.pax_headers:
            raise PackageError(f"cabeçalhos PAX no membro: {member_path!r}")

        if member.isfile():
            uncompressed += member.size
            # `git archive` normally adds a release prefix (for example
            # `leis-do-brasil-<sha>/`).  Validate the corpus path after that
            # prefix instead of silently reporting zero searchable files.
            acervo_marker = "acervo/"
            acervo_index = member_path.find(acervo_marker)
            if acervo_index >= 0 and member_path.lower().endswith(".md"):
                searchable_files += 1
                searchable_bytes += member.size

    if uncompressed > MAX_UNCOMPRESSED:
        raise PackageError(
            f"descompactado acima do limite: {uncompressed} > {MAX_UNCOMPRESSED}"
        )
    if searchable_files > MAX_SEARCHABLE_FILES:
        raise PackageError(
            f"arquivos pesquisáveis acima do limite: {searchable_files} > {MAX_SEARCHABLE_FILES}"
        )
    if searchable_bytes > MAX_SEARCHABLE_BYTES:
        raise PackageError(
            f"acervo pesquisável acima do limite: {searchable_bytes} > {MAX_SEARCHABLE_BYTES}"
        )

    return {
        "compressed": compressed,
        "uncompressed": uncompressed,
        "entries": len(members),
        "searchable_files": searchable_files,
        "searchable_bytes": searchable_bytes,
    }


def _format_mib(value: int) -> str:
    return f"{value / (1024 * 1024):.2f} MiB"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("commit", help="commit ou referência aceita pelo Git")
    parser.add_argument("output", type=Path, help="caminho do arquivo .tar.gz")
    parser.add_argument(
        "--prefix",
        default=None,
        help="prefixo dos membros; padrão: leis-do-brasil-<commit>/",
    )
    args = parser.parse_args(argv)

    repo = Path(__file__).resolve().parents[1]
    output = args.output.expanduser().resolve()
    prefix = args.prefix or f"leis-do-brasil-{args.commit}/"
    if not prefix.endswith("/"):
        prefix += "/"

    try:
        _git_archive(repo, args.commit, output, prefix)
        stats = _validate(output)
    except (PackageError, OSError) as exc:
        print(f"FAIL={exc}", file=sys.stderr)
        return 1

    print(f"ARCHIVE={output}")
    print(f"COMMIT={args.commit}")
    print(f"ENTRIES={stats['entries']}/{MAX_ENTRIES}")
    print(f"COMPRESSED={_format_mib(stats['compressed'])}/{_format_mib(MAX_COMPRESSED)}")
    print(f"UNCOMPRESSED={_format_mib(stats['uncompressed'])}/{_format_mib(MAX_UNCOMPRESSED)}")
    print(f"SEARCHABLE_FILES={stats['searchable_files']}/{MAX_SEARCHABLE_FILES}")
    print(
        "SEARCHABLE_BYTES="
        f"{_format_mib(stats['searchable_bytes'])}/{_format_mib(MAX_SEARCHABLE_BYTES)}"
    )
    print("SYMLINKS=0")
    print("PAX_EXTENDED=0")
    print("RESULT=PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
