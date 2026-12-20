# Changelog

## 0.1.1

- Render terminal controls, bidirectional formatting marks and other nonprintable characters as visible escapes in text, CSV and Markdown reports.
- Escape literal backslashes and pipe delimiters so readers can distinguish source text from report formatting. Preserve original input bytes, hashes and source line references.
- Add regression tests covering AppOps, clock references and both report languages.

## 0.1.0

- Extract package installation and update records and AppOps access and rejection entries from local Android text dumps.
- Merge events in chronological order with user context, relative source paths and one-based line numbers.
- Generate CSV, text, a SHA-256 manifest and report notes in Portuguese or English.
- Report invalid timestamps, missing context, unused input alternatives and empty results.
- Include a fictional two-user example and offline regression tests.
