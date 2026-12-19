# AI.Extensions

The plugins Velrea uses day to day in development, published for anyone to use.

## Claude Code

```bash
claude plugin marketplace add Velrea/AI.Extensions
```

Then install a plugin by name:

```bash
claude plugin install <plugin>@ai-extensions
```

## Codex

[Sessions](plugins/sessions/) is available in Codex.

```bash
codex plugin marketplace add Velrea/AI.Extensions
codex plugin add sessions@ai-extensions
```

## Plugins

- [general](plugins/general/): small skills that fill gaps in what Claude Code does on its own. Each adds only what Claude Code misses, and is reduced or retired once Claude Code does that reliably without it.
- [mermaid](plugins/mermaid/): Mermaid diagrams that read cleanly where they are published, each rendered the way GitHub shows it so it can be looked at and fixed before it is committed.
- [project](plugins/project/): keeps a repository's documentation and project management in good condition.
- [sessions](plugins/sessions/): put one session in charge of dividing work among child sessions, reviewing their contributions, and verifying the result.
- [workshop](plugins/workshop/): draws out what the user wants, builds on their ideas, and helps them choose.

## License

MIT. See [LICENSE.md](LICENSE.md).
