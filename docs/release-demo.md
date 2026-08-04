# Reproducible release demo

The release demo is offline and uses only project-owned CC0 synthetic data. It exercises point-in-time
selection, fail-closed return accounting and purged walk-forward evaluation. It does not report real
returns, alpha or investment performance.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'
python scripts/release_evidence.py --output-dir evidence/v1.0.0 --verify
mkdir release-artifacts
python scripts/release_verify.py --output-dir release-artifacts
sha256sum -c release-artifacts/SHA256SUMS
```

`evidence/v1.0.0/manifest.json` binds every report to its generator, source fixture and package version.
The verifier builds twice, inspects archives without extracting them, canonicalizes the sdist, installs
the wheel offline and writes the two artifact hashes to `SHA256SUMS`.
