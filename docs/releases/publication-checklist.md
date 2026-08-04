# v1.0.0 publication checklist

## Automated candidate gates

- [ ] CI passes on Python 3.11, 3.12 and 3.13 at the final merge commit.
- [ ] Release evidence regenerates byte-for-byte and its manifest verifies.
- [ ] Wheel and canonical sdist build twice byte-identically.
- [ ] Archive policy, isolated offline installation, dependency and vulnerability checks pass.
- [ ] Downloaded CI artifact contains exactly one wheel, canonical sdist and `SHA256SUMS`.

## Publication gates

- [ ] Create annotated tag `v1.0.0` at exactly the verified merge commit.
- [ ] Publish a non-prerelease GitHub Release using `docs/releases/v1.0.0.md`.
- [ ] Attach the exact verified wheel, canonical sdist and `SHA256SUMS` from one CI matrix job.
- [ ] Download the public attachments and independently run `sha256sum -c SHA256SUMS`.
- [ ] Confirm the public tag target and release endpoints resolve before calling the project released.

Never move the tag after publication. If a defect is found, fix it in a new release candidate and version.
