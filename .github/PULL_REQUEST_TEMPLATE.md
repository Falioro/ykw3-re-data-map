## Summary

<!-- What does this PR change, and why? Link the related issue: "Closes #123". -->

## Type of change

- [ ] `feat` — new feature
- [ ] `fix` — bug fix
- [ ] `docs` — documentation only
- [ ] `test` / `ci` / `chore` — tooling, tests, maintenance
- [ ] Breaking change (requires a major version bump)

## Verification

- [ ] `python -m compileall -q tools tests`
- [ ] `python -W error::ResourceWarning -m unittest discover -s tests -v`
- [ ] New or changed behavior is covered by an offline test (synthetic fixtures, no local assets)

## Hygiene

- [ ] No secrets, credentials, proprietary binaries, or copyrighted assets are added
- [ ] `CHANGELOG.md` updated under `## [Unreleased]`
- [ ] `README.md` and `README.fr.md` kept in sync (if user-facing behavior changed)
- [ ] Commit messages follow Conventional Commits
