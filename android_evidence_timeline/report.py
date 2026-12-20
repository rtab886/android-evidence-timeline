"""Write a fresh, self-contained report for each invocation."""

import csv
from datetime import datetime
from pathlib import Path
import tempfile

from .collection import Timeline

FIELDS = ("data_hora", "pacote", "usuario", "evento", "detalhe", "fonte", "linha")

NOTES_PT = """## Como interpretar

- Confira a linha indicada na fonte. Os horários seguem o relógio registrado, sem ajuste de fuso.
- Datas anteriores a 2000 podem indicar um relógio desajustado ou um valor inicial.
- Restauração e reinstalação podem alterar as datas dos pacotes.
- Os registros do AppOps podem ser parciais. Uma contagem de linhas não mede o uso total.
- Um acesso não indica qual conteúdo foi lido ou enviado. Uma rejeição pode ser uma verificação de permissão.
- Considere intermediários (proxy). Estados em segundo plano e horários coincidentes não provam intenção ou causa.
- O tempo de atividade é uma referência desde a inicialização. Não determina a idade do aparelho.
- Os hashes identificam os bytes lidos. Não comprovam a autenticidade da coleta.
- Os relatórios podem conter dados pessoais. Mantenha-os em local privado.
"""

NOTES_EN = """## Interpretation

- Check the referenced source line. Times follow the recorded clock without timezone conversion.
- Dates before 2000 may reflect a clock issue or an initial value.
- Restore and reinstallation can change package dates.
- AppOps records may be partial. Row counts do not measure total usage.
- An access does not identify content read or sent. A rejection may reflect a permission check.
- Consider proxies. Background states and matching timestamps do not establish intent or causation.
- Uptime measures time since boot. It cannot establish device age.
- Hashes identify the bytes read. They do not establish collection authenticity.
- Reports may contain personal data. Keep them private.
"""


def display_field(value: str) -> str:
    """Encode untrusted text without letting it control display or field boundaries."""
    if value.isprintable() and "|" not in value and "\\" not in value:
        return value

    result = []
    for char in value:
        if char == "\\":
            # Distinguish literal escape notation in a dump from our own escapes.
            result.append("\\\\")
        elif char != "|" and char.isprintable():
            result.append(char)
        else:
            code = ord(char)
            if code <= 0xFF:
                result.append(f"\\x{code:02x}")
            elif code <= 0xFFFF:
                result.append(f"\\u{code:04x}")
            else:
                result.append(f"\\U{code:08x}")
    return "".join(result)


def summary(data: Timeline, lang: str) -> str:
    def label(pt: str, en: str) -> str:
        return pt if lang == "pt" else en

    early = sum(e.timestamp[:4] < "2000" for e in data.events)
    lines = [
        "# Android Evidence Timeline", "",
        f"- {label('Eventos', 'Events')} — {len(data.events)}",
        f"- {label('Registros descartados', 'Skipped records')} — {len(data.skipped)}",
        f"- {label('Linhas com erro de UTF-8', 'Lines with invalid UTF-8')} — {data.decode_errors}",
        f"- {label('Datas anteriores a 2000', 'Dates before 2000')} — {early}",
    ]
    if not data.events:
        lines += ["", label(
            "**Nenhum evento reconhecido. Confira o formato e o conteúdo das fontes.**",
            "**No events recognized. Check the source format and contents.**",
        )]
    for name in data.empty:
        lines.append(f"- {label('Fonte sem eventos', 'Source without events')} — " + name)
    for name in data.ignored:
        lines.append(f"- {label('Alternativa ignorada', 'Skipped alternate file')} — " + name)
    if data.skipped:
        lines += ["", "## " + label("Linhas descartadas", "Skipped lines"), ""]
        lines.extend(f"- {r.source}:{r.line} — {r.reason}" for r in data.skipped)
    lines += ["", NOTES_PT if lang == "pt" else NOTES_EN]
    if data.clocks:
        lines += ["## " + label("Referências de tempo", "Clock references"), ""]
        for name, content in data.clocks.items():
            # Only LF separates collected lines. Other separators are input data.
            lines += [name, ""]
            lines.extend("    " + display_field(line) for line in content.split("\n"))
            lines.append("")
    return "\n".join(lines)


def write_report(data: Timeline, destination: Path, lang: str) -> Path:
    destination.mkdir(parents=True, exist_ok=True, mode=0o700)
    prefix = datetime.now().strftime("linha-tempo-%Y%m%d-%H%M%S-")
    out = Path(tempfile.mkdtemp(dir=destination, prefix=prefix))
    with (out / "eventos.csv").open("x", encoding="utf-8", newline="") as table, \
         (out / "eventos.txt").open("x", encoding="utf-8") as text:
        writer = csv.writer(table)
        writer.writerow(FIELDS)
        who = "usuário" if lang == "pt" else "user"
        for event in data.events:
            timestamp, package, user, kind, detail, source = map(display_field, (
                event.timestamp, event.package, event.user, event.kind, event.detail, event.source,
            ))
            writer.writerow((timestamp, package, user, kind, detail, source, event.line))
            text.write(f"{timestamp} | {package} | {who} {user or '?'} | "
                       f"{kind} | {detail} | {source}:{event.line}\n")
    with (out / "fontes-sha256.txt").open("x", encoding="utf-8") as manifest:
        for name, digest in sorted(data.hashes.items()):
            manifest.write(f"{digest}  {name}\n")
    # Last file written, after the tables and source manifest.
    (out / "LEIA-ME.md").write_text(summary(data, lang), encoding="utf-8")
    return out
