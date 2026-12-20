"""Stateful parsers for the supported Android text layouts."""

from dataclasses import dataclass
from datetime import datetime
import re
from typing import Iterable, Iterator


@dataclass(frozen=True)
class Event:
    timestamp: str
    package: str
    user: str
    kind: str
    detail: str
    source: str
    line: int

    def sort_key(self) -> tuple:
        return (datetime.fromisoformat(self.timestamp), self.package, self.kind,
                self.source, self.line)


@dataclass(frozen=True)
class Skipped:
    source: str
    line: int
    reason: str


Record = Event | Skipped
STAMP = r"[0-9]{4}-[0-9]{2}-[0-9]{2}[ T][0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,6})?"
PACKAGE = re.compile(r"Package \[([A-Za-z0-9_][A-Za-z0-9_.]*)\]")
USER = re.compile(r"User ([0-9]+):")
PKG_TIME = re.compile(rf"(firstInstallTime|lastUpdateTime)=({STAMP})")
PACKAGE_FIELDS = {
    "firstInstallTime": "instalacao_registrada",
    "lastUpdateTime": "atualizacao_registrada",
}
UID = re.compile(r"Uid (\S+):")
OP_PACKAGE = re.compile(r"Package ([A-Za-z0-9_][A-Za-z0-9_.]*):")
OP_NAME = re.compile(r"([A-Z][A-Z0-9_]*)\s+\(")
OP_TIME = re.compile(rf"(Access|Reject):\s*\[([^]]+)\]\s*({STAMP})(?:\s+(.*))?")


def checked(event: Event) -> Record:
    try:
        datetime.fromisoformat(event.timestamp)
    except ValueError:
        return Skipped(event.source, event.line, "invalid_date")
    return event


def packages(lines: Iterable[str], source: str) -> Iterator[Record]:
    package = user = ""
    package_indent = user_indent = -1
    for number, line in enumerate(lines, 1):
        text = line.strip()
        if not text:
            continue
        indent = len(line) - len(line.lstrip())
        if indent <= package_indent or text.startswith("Package ["):
            package = user = ""
        if indent <= user_indent:
            user = ""
        if match := PACKAGE.match(text):
            package = match[1]
            package_indent = indent
        elif text.startswith("User "):
            match = USER.match(text)
            user = match[1] if match else ""
            user_indent = indent
        elif text.startswith(("firstInstallTime=", "lastUpdateTime=")):
            match = PKG_TIME.fullmatch(text)
            if not package or not match:
                yield Skipped(source, number, "missing_context" if not package else "unsupported_time")
                continue
            yield checked(Event(
                match[2].replace("T", " "), package, user, PACKAGE_FIELDS[match[1]],
                "Metadado local de pacote", source, number,
            ))


def appops(lines: Iterable[str], source: str) -> Iterator[Record]:
    user = package = operation = ""
    uid_indent = package_indent = op_indent = -1
    for number, line in enumerate(lines, 1):
        text = line.strip()
        if not text:
            continue
        indent = len(line) - len(line.lstrip())
        # A sibling or parent closes its previous block, even for unknown ops.
        if indent <= uid_indent:
            user = ""
        if indent <= package_indent:
            package = ""
        if indent <= op_indent:
            operation = ""
        if text.startswith("Uid "):
            package = operation = user = ""
            uid_indent = indent
            uid = UID.match(text)
            if uid and (match := re.match(r"u([0-9]+)", uid[1])):
                user = match[1]
        elif text.startswith("Package "):
            operation = ""
            package_indent = indent
            match = OP_PACKAGE.match(text)
            package = match[1] if match else ""
        elif match := OP_NAME.match(text):
            op_indent = indent
            operation = match[1]
        elif text.startswith(("Access:", "Reject:")):
            if not package or not operation:
                yield Skipped(source, number, "missing_context")
                continue
            match = OP_TIME.fullmatch(text)
            if not match:
                yield Skipped(source, number, "unsupported_time")
                continue
            kind = "acesso" if match[1] == "Access" else "rejeicao"
            detail = f"estado={match[2]}; {match[4] or ''}".rstrip(" ;")
            yield checked(Event(
                match[3].replace("T", " "), package, user, f"{kind}:{operation}",
                detail, source, number,
            ))
