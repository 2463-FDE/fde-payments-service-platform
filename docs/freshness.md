# Generated artifact freshness

The code, docs and Archify views are committed first. Understand Anything then analyzes that implementation commit. Its graph metadata records the analyzed commit exactly.

The final repository commit necessarily differs because it adds the generated graph and graph-derived onboarding guide. That difference is disclosed rather than hidden as a false self-referential HEAD match.

To inspect drift after generation:

```bash
.venv/bin/python scripts/check_generated_freshness.py
```

The check allows only these generated-document paths between the analyzed commit and current HEAD:

- `.ua/`
- `docs/generated/UA_ONBOARDING.md`

Any source, test, configuration or ordinary documentation change makes the graph stale and requires a new Understand Anything run with `UNDERSTAND_NO_WORKTREE_REDIRECT=1`.
