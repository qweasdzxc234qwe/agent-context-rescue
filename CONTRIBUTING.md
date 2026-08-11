# Contributing

Thank you for improving reliable AI development workflows.

1. Open an issue before a large adapter or restore-format change.
2. Never submit real session content, backup archives, API keys, or private paths.
3. Add a sanitized fixture and a regression test for parser changes.
4. Run `python -m unittest discover -s tests -v` before opening a pull request.

The project uses a preview-first safety rule: new code must not mutate tool-managed data unless an explicit, tested restore workflow supports it.
