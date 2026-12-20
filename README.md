# Android Evidence Timeline

[Português do Brasil](README.pt-BR.md) · [Synthetic inputs](examples/synthetic) · [Privacy and security](SECURITY.md)

Follow an Android event back to the exact line that produced it. This small Python tool combines package installation and update timestamps with AppOps access and rejection records in a single offline timeline.

It works on existing text files. It has no runtime dependencies outside the Python standard library and makes no device or network connections.

## Try the example

From the project root, with Python 3.10 or newer, run

```sh
python3 -m android_evidence_timeline examples/synthetic --lang en
```

Expect **7 events and 0 skipped records** in a new folder under `reports/`. The example includes two Android users. These three rows show why keeping the user ID matters.

| Recorded time | Package | User | Event | Source |
|---|---|---|---|---|
| 2026-02-04 18:30:00 | org.example.notes | 10 | Installation | [package.txt, line 7](examples/synthetic/package.txt#L7) |
| 2026-02-05 10:00:00.250 | org.example.notes | 0 | Contacts access | [appops.txt, line 5](examples/synthetic/appops.txt#L5) |
| 2026-02-06 16:02:03 | org.example.notes | 10 | Microphone access rejected | [appops.txt, line 9](examples/synthetic/appops.txt#L9) |

All data in this example is fictional. The contacts entry belongs to user 0. The microphone rejection belongs to user 10. The common package name alone would obscure that distinction.

## Analyze a local copy

Keep real data outside the repository. Use a stable, private working copy of text dumps you have permission to analyze. Choose an output parent outside the input folder.

```sh
python3 -m android_evidence_timeline /path/to/collection -o /path/to/reports --lang en
```

The positional folder is required. `-o`, `--output` and `--destino` are equivalent. `--lang en` selects English notes and messages. Portuguese (`pt`) is the default. The CSV schema, event codes and file names stay the same in both modes.

For an optional command-line installation inside a virtual environment, run `python3 -m pip install .` and use `android-evidence-timeline --help`. Installation may fetch build tools. Running directly from this directory needs no installation.

### Input files

Provide at least one package or AppOps dump in UTF-8. The parser reads the first existing path in each row, in the order shown. The report lists unused alternatives.

| Source | Relative paths in priority order |
|---|---|
| Package Manager | `02-autorizacoes/permissoes.txt`, `permissoes-pacotes.txt`, `package.txt` |
| AppOps | `02-autorizacoes/appops.txt`, `appops-geral.txt`, `appops.txt` |

Optional clock references include `03-diagnosticos/horario-aparelho.txt`, `horario.txt`, `horario-aparelho.txt`, `03-diagnosticos/tempo-ligado.txt`, `tempo-ligado.txt` and `tempo-desde-inicializacao.txt`. Their contents appear in the report without changing event times.

The parser expects indented text blocks like the [example](examples/synthetic). It recognizes `firstInstallTime`, `lastUpdateTime`, `Access:` and `Reject:` with local timestamps such as `2026-02-05 10:00:00.250`. A space or `T` can separate date and time. Fractional seconds are optional, up to six digits. Other layouts, relative times, timezone conversions, archives and full bug reports are outside the supported format.

### Read the results

Each run creates a separate directory. No prior report is reused.

Starting with 0.1.1, reports show control characters as visible escapes. For example, `\x1b` represents ESC and `\x7c` represents a pipe inside a field. Literal backslashes are doubled, so `\\x1b` indicates that the source already contained that text. Check the referenced line for the original value. Hashes still cover the original bytes.

| File | Contents |
|---|---|
| `eventos.csv` | Sorted events in UTF-8 with a header |
| `eventos.txt` | One event per line with its source reference |
| `fontes-sha256.txt` | SHA-256 of the bytes read, with paths relative to the input folder |
| `LEIA-ME.md` | Counts, skipped lines, warnings, clock references and interpretation notes |

The CSV columns are `data_hora` (recorded time), `pacote` (package), `usuario` (user), `evento` (event), `detalhe` (detail), `fonte` (source file) and `linha` (one-based line number). A blank user means the parser could not attribute the entry to a user. The codes `instalacao_registrada`, `atualizacao_registrada`, `acesso:OP` and `rejeicao:OP` represent recorded installation, update, access and rejection, respectively.

A skipped candidate may have an impossible date (`invalid_date`), an unsupported timestamp (`unsupported_time`) or no recognized enclosing block (`missing_context`). Unrecognized lines outside these markers are ignored. A zero skip count cannot establish complete coverage. Check the source before drawing conclusions.

| Exit code | Meaning |
|---|---|
| `0` | At least one event was written. Review any warnings. |
| `1` | Input or output error. Discard any incomplete report. |
| `2` | Invalid command-line arguments. |
| `3` | Recognized input file names but zero readable events. A diagnostic report was written. |

## Interpretation and privacy

- Treat each timestamp as a recorded value. Device clock changes, restore and reinstallation can affect the sequence. Events with equal timestamps are ordered deterministically for display.
- AppOps may retain only part of the history. An access entry does not establish what data was read or transmitted. A rejection can reflect a permission check. Review proxy details and user IDs.
- A source digest lets you compare file contents. It cannot establish the authenticity of the original record or the integrity of a device.
- Source references are relative, but details and clock text may contain private data. Keep both inputs and reports private. Use synthetic fixtures for issues and tests.

## Development

```sh
python3 -m unittest discover -s tests -v
```

Tests use synthetic fixtures and temporary directories. The project grew out of the Portuguese command `linha-tempo-android`. The installed command uses its own name to keep existing installations separate.

[MIT license](LICENSE) · [Change log](CHANGELOG.md)
