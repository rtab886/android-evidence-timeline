"""Select known inputs and hash the very bytes consumed by the parsers."""

from dataclasses import dataclass, field
import hashlib
from pathlib import Path
import stat
from typing import Iterator

from .parsers import Event, Skipped, appops, packages

PACKAGE_PATHS = ("02-autorizacoes/permissoes.txt", "permissoes-pacotes.txt", "package.txt")
APPOPS_PATHS = ("02-autorizacoes/appops.txt", "appops-geral.txt", "appops.txt")
CLOCK_PATHS = (
    "03-diagnosticos/horario-aparelho.txt", "horario.txt", "horario-aparelho.txt",
    "03-diagnosticos/tempo-ligado.txt", "tempo-ligado.txt", "tempo-desde-inicializacao.txt",
)


@dataclass
class Timeline:
    events: list[Event] = field(default_factory=list)
    skipped: list[Skipped] = field(default_factory=list)
    hashes: dict[str, str] = field(default_factory=dict)
    clocks: dict[str, str] = field(default_factory=dict)
    ignored: list[str] = field(default_factory=list)
    empty: list[str] = field(default_factory=list)
    decode_errors: int = 0

    def read(self, root: Path, name: str) -> Iterator[str]:
        digest = hashlib.sha256()
        with (root / name).open("rb") as stream:
            for number, raw in enumerate(stream, 1):
                digest.update(raw)
                try:
                    line = raw.decode("utf-8")
                except UnicodeDecodeError:
                    self.decode_errors += 1
                    line = raw.decode("utf-8", errors="replace")
                if number == 1:
                    line = line.removeprefix("\ufeff")
                yield line.rstrip("\r\n")
        self.hashes[name] = digest.hexdigest()


def available(root: Path, names: tuple[str, ...]) -> Iterator[str]:
    for name in names:
        path = root / name
        if path.parent.is_symlink() or path.is_symlink():
            raise ValueError(f"Symbolic link refused / Link simbólico recusado: {name}")
        try:
            mode = path.stat().st_mode
        except FileNotFoundError:
            continue
        if not stat.S_ISREG(mode):
            raise ValueError(f"Expected a regular file / Esperado arquivo regular: {name}")
        yield name


def collect(root: Path) -> Timeline:
    if not root.is_dir() or root.is_symlink():
        raise ValueError("Expected a local directory / Informe uma pasta local sem link simbólico")
    result = Timeline()
    for paths, parse in ((PACKAGE_PATHS, packages), (APPOPS_PATHS, appops)):
        found = list(available(root, paths))
        if not found:
            continue
        name = found[0]
        result.ignored.extend(found[1:])
        before = len(result.events)
        for record in parse(result.read(root, name), name):
            if isinstance(record, Skipped):
                result.skipped.append(record)
            else:
                result.events.append(record)
        if len(result.events) == before:
            result.empty.append(name)

    if not result.hashes:
        raise ValueError("No package or AppOps dump found / Nenhuma fonte de pacotes ou AppOps")
    for name in available(root, CLOCK_PATHS):
        result.clocks[name] = "\n".join(result.read(root, name))
    result.events.sort(key=Event.sort_key)
    return result
