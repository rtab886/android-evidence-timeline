"""Command-line interface for offline timeline generation."""

import argparse
import os
from pathlib import Path
import sys

from . import __version__
from .collection import collect
from .report import write_report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="android-evidence-timeline",
        description="Build an offline Android timeline / Organize registros locais do Android.",
    )
    parser.add_argument("collection", type=Path, help="Input folder / Pasta da coleta")
    parser.add_argument("-o", "--output", "--destino", type=Path, default=Path("reports"),
                        help="Output parent / Pasta de resultados (default: ./reports)")
    parser.add_argument("--lang", choices=("pt", "en"), default="pt",
                        help="Report notes / Idioma das notas (default: pt)")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    args = parser.parse_args(argv)
    try:
        root = args.collection.expanduser()
        dest = args.output.expanduser().resolve()
        if dest.is_relative_to(root.resolve()):
            raise ValueError("Output must be outside input / Use um destino fora da coleta")
        data = collect(root)
        old_mask = os.umask(0o077)
        try:
            out = write_report(data, dest, args.lang)
        finally:
            os.umask(old_mask)
    except (OSError, ValueError, RuntimeError) as exc:
        print(f"Error / Erro: {exc}", file=sys.stderr)
        return 1

    if args.lang == "pt":
        print(f"{len(data.events)} evento(s), {len(data.skipped)} registro(s) descartado(s).")
        print(f"Resultado: {out}")
        warning = "Confira os avisos em LEIA-ME.md."
    else:
        print(f"{len(data.events)} event(s), {len(data.skipped)} skipped record(s).")
        print(f"Output: {out}")
        warning = "Check the warnings in LEIA-ME.md."
    if data.skipped or data.empty or data.ignored or data.decode_errors:
        print(warning, file=sys.stderr)
    return 0 if data.events else 3
