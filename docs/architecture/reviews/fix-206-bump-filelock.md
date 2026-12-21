# Local review — aristech (#206, bump filelock past 30 OSV advisories)

- Date: 2026-12-21
- Scope: branch diff `origin/dev...fix/206-bump-filelock` (`requirements.txt` relock,
  `requirements.in` floor)
- Checks run: adversarial review (findings) · `mise x -- just check`
- Verdict: push gate open · Must 0 · Should 3 (2 fixed, 1 partly) · Nice 1 (noted)

## Pre-push checks

| Step | Result |
|---|---|
| Tests | ✅ `just check` green; 400 passed, 2 skipped (no `cv2`); coverage 97 % |
| Security | ✅ osv-scanner: no issues (30 advisories on the base lock); semgrep, gitleaks clean |

## 🟡 Should Have

- `requirements.in` · the floor `filelock>=4.2.1` still allowed the vulnerable versions; raised
  to `>=4.3.0` with a header comment. Fixed. ADR-0026 keeps its dated `>=4.2.1` (never edited).
- Review report missing. Fixed (this file).
- Runtime compatibility 4.2.4 → 4.7.0 with torch: the resolver accepts 4.7.0 with
  `torch==2.14.1` on Python 3.11, and a scratch venv exercises the `FileLock` API torch uses
  (lock, timeout, context manager). Not run with torch itself or the VespAI weights. Partly fixed.

## 🔵 Nice to Have

- Issue body said filelock is transitive via torch; it is also a direct dependency of
  `requirements.in`. Noted here.

## Out of scope

- `pyproject.toml` vision extra has no filelock or jinja2 security floor (pre-existing).
