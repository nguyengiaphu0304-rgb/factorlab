# Support and recovery matrix

| Area | Verified scope | Recovery or failure behavior |
| --- | --- | --- |
| Python | CPython 3.11, 3.12, 3.13 on GitHub-hosted Ubuntu | Reinstall the verified wheel offline; unsupported runtimes fail metadata constraints. |
| Input | Bounded UTF-8 JSON and project-owned synthetic fixtures | Invalid, duplicate, oversized or temporally inconsistent input fails closed. |
| Evidence | Canonical JSON with SHA-256 and independent replay | Regenerate from the bound fixture/generator; any byte drift fails verification. |
| Package | Pure-Python wheel and canonical sdist | Verify `SHA256SUMS`, install wheel with `--no-index --no-deps`. |
| Network | No network required at runtime or in release demo | Live provider behavior and outages are out of scope. |
| Storage | Local files written atomically by the CLI | Retain source data and provenance externally; FactorLab is not a data warehouse. |

Windows, macOS, alternate Python implementations, distributed storage and production recovery are not
verified support claims.
