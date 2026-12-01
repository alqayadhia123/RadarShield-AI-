# Experiment Tracking

`radarshield.experiments` generates portable JSON provenance records containing:

- schema version, experiment identifier, and UTC timestamp;
- Git revision when available, Python version, and platform;
- random seed and input dimensions;
- canonical configuration and SHA-256 digest;
- evaluation metrics, selected dependency versions, and limitations.

The digest detects configuration changes; it is not a digital signature. For stronger
provenance, archive dataset checksums, a dependency lockfile, source revision, and
reports together. Never include secrets, personal data, precise site coordinates, or
broker credentials in experiment manifests.
