Status: ready

**Wrote:** /Users/yanismohamed/dev/qltur-g/docs/architecture.md (rewritten from the empty template, describes the code as delivered), /Users/yanismohamed/dev/qltur-g/docs/CHANGELOG.md (new)

**Summary:**
- Branch: there is no feature branch. Everything is on `main` (single local branch, no remote), so "up to date with base" is trivially true. `make check` is green: ruff, mypy, web typecheck and gitleaks pass; 244 pytest and 84 Vitest pass (run in the foreground, nothing left running).
- CI: not readable. The repo has no remote, and `gh run list` says "no git remotes found". This is a note, not a blocker. `.github/workflows` runs the same `make check`.
- Smoke test: I started uvicorn on a temporary SQLite file. `/health` returned ok. `POST /api/rooms` returned a 6-character code with `host: true`. `POST /start` (drapeaux, 5 questions) returned state `question` with a French question, a 🇫🇷 flag and `remaining_ms: 15000`. `/` served the front with 200. I stopped the server afterwards (no uvicorn process left).
- Shortcut debt: No shortcut debt. (The scan found zero `shortcut:` or `ponytail:` markers outside `docs`.)
- Docs: the feature's `## Changements d'architecture` (tickets 02 to 05) are carried into `docs/architecture.md`. The risks accepted in the reviews are in its "Limites" section. `docs/journal.md` has an uncommitted change that was already there before my pass. I did not touch it. `docs/architecture.md` stays `Status: draft`; only the main session sets `approved`.
- Reports read: `qa-report.md` is `pass`, `final-security.md` is `clean` with 5 minor findings (listed in the open questions below).

**Findings:** None blocking. The minor findings from `final-security.md` are not repeated here.

**Commands for the main session, after the user agrees:**
The work is already on `main` and the repo has no remote, so there is nothing to merge. After `factory advance qltur-g final` commits the docs, the push depends on the user adding a remote:
```
git remote add origin <url>   # only if the user wants a remote
git push -u origin main
```

**Open questions:**
1. No remote, so CI could not be checked. Recommendation: create the GitHub repo, push, and confirm the `CI` workflow is green before any deploy.
2. The missing API test for the rollback of the C16 429 (`final-security.md`, mutation M4, quota regression). Recommendation: add it in a short follow-up ticket after this feature.
3. A single `Kind: tooling` ticket for the Caddy limits per IP, the body size limit and a CSP (covers 3 accepted risks and 2 minor findings), plus `Field(max_length=64)` on `pseudo` and `max_length=240` on `custom_theme`. Recommendation: yes, after integration.
