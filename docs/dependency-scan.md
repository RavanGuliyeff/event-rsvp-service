# Dependency Vulnerability Scan

Tool: `pip-audit` 2.10.1, run by the `dependency-scan` job in `.github/workflows/ci.yml` on every push and pull request.
Scanned files: `requirements.txt` (runtime) and `requirements-dev.txt` (development and test).

## Results

| Date | Version | Scope | Findings | Action |
|---|---|---|---|---|
| 2026-12-24 | 1.0.0 | Runtime and dev dependencies | No known vulnerabilities found | None needed |

## Policy

- All dependencies are pinned to exact versions, so the scan always checks what is really installed.
- The pipeline fails when a vulnerability is found, so a pull request cannot be merged with a known issue.
- When a finding appears, we first upgrade to the fixed version. If no fix exists, we record the CVE here with the reason it does or does not affect this service.
- The Docker image uses the official `python:3.12-slim` base image, which receives security updates. Rebuilding the image picks them up.
