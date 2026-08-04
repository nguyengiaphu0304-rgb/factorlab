# ADR-004: Rebuild and verify release artifacts offline

## Status

Accepted for the v1.0.0 release candidate.

## Context

Build success alone does not show that a package contains the intended files, can be installed without
network resolution, or can be reproduced. Raw source archives may also encode nondeterministic tar or
gzip metadata.

## Decision

Build the wheel and sdist twice with a fixed source epoch. Require byte-identical wheels. Validate each
sdist without extraction, then repack regular allowlisted files in sorted order with fixed metadata and
require byte-identical canonical archives. Reject traversal, absolute or backslash paths, duplicate,
link or special members, identity/version drift, forbidden paths and resource-budget violations. Install
the wheel in a clean environment using `--no-index --no-deps`, import the package and verify its public
exports. Publish only the resulting wheel, canonical sdist and checksum file.

## Consequences

The evidence is reproducible and limits archive attack surface. It does not authenticate the publisher;
SHA-256 is integrity evidence, not signing or trusted provenance. A future release may add attestations
without weakening this offline verification path.
