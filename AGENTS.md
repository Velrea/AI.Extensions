# AGENTS.md

- This repository is public. Nothing committed, including commit messages and pull request text, names a private repository, an internal system, a machine path, or a person's private details.
- Tests live under `tests/`, never under `plugins/`.
- A plugin's entry in `.claude-plugin/marketplace.json` carries only the name and the source.
- Bump a plugin's version only when installed copies need the change, at most once per pull request. Follow semantic versioning in its `plugin.json`.
- A plugin never names another plugin or its skills. It may name its own skills.
- A README is a pitch for whoever lands on the page: what it does for them and how to install it. How it works and how to test it go in `docs/`.
- Put what a skill does and when to use it in `description`. Describe the kind of situation instead of listing cases. Omit `when_to_use`.
