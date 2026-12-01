import hashlib
import importlib.metadata
import json
import os
import platform
import subprocess
import sys
import tempfile
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def _git_revision() -> str | None:
    """Return the current Git revision when running inside a checkout."""
    try:
        result = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            check=True,
            capture_output=True,
            text=True,
            timeout=2,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return result.stdout.strip() or None


def _versions(names: tuple[str, ...]) -> dict[str, str | None]:
    versions: dict[str, str | None] = {}
    for name in names:
        try:
            versions[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            versions[name] = None
    return versions


@dataclass(frozen=True, slots=True)
class ExperimentManifest:
    """Immutable provenance record; this is not a cryptographic signature."""

    schema_version: str
    experiment_id: str
    created_at_utc: str
    git_revision: str | None
    python_version: str
    platform: str
    seed: int
    configuration: dict[str, Any]
    configuration_sha256: str
    dimensions: dict[str, int]
    metrics: dict[str, Any]
    dependencies: dict[str, str | None]
    limitations: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-compatible representation."""
        return asdict(self)


def create_experiment_manifest(
    *,
    experiment_id: str,
    seed: int,
    configuration: dict[str, Any],
    dimensions: dict[str, int],
    metrics: dict[str, Any],
    limitations: tuple[str, ...] = (
        "Synthetic or authorized civil/industrial data only.",
        "Benchmark results do not establish field performance.",
    ),
) -> ExperimentManifest:
    """Capture revision, environment, seed, dimensions, metrics, and config digest."""
    if not isinstance(experiment_id, str) or not experiment_id.strip():
        raise ValueError("experiment_id must be non-empty")
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise ValueError("seed must be an integer")
    if any(
        not isinstance(key, str)
        or isinstance(value, bool)
        or not isinstance(value, int)
        or value < 0
        for key, value in dimensions.items()
    ):
        raise ValueError("dimensions must map strings to non-negative integers")
    try:
        canonical = json.dumps(
            configuration, sort_keys=True, separators=(",", ":"), allow_nan=False
        )
        json.dumps(metrics, sort_keys=True, allow_nan=False)
    except (TypeError, ValueError) as exc:
        raise ValueError(
            "configuration and metrics must be finite JSON-compatible values"
        ) from exc

    return ExperimentManifest(
        schema_version="1.0",
        experiment_id=experiment_id.strip(),
        created_at_utc=datetime.now(timezone.utc).isoformat(),
        git_revision=_git_revision(),
        python_version=sys.version.split()[0],
        platform=platform.platform(),
        seed=seed,
        configuration=configuration,
        configuration_sha256=hashlib.sha256(canonical.encode()).hexdigest(),
        dimensions=dimensions,
        metrics=metrics,
        dependencies=_versions(
            ("numpy", "scipy", "scikit-learn", "paho-mqtt", "pyod", "torch", "stonesoup")
        ),
        limitations=limitations,
    )


def write_experiment_manifest(manifest: ExperimentManifest, path: str | Path) -> Path:
    """Atomically write a JSON manifest."""
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(manifest.to_dict(), indent=2, sort_keys=True, allow_nan=False) + "\n"
    descriptor, temporary = tempfile.mkstemp(
        prefix=f".{destination.name}.", suffix=".tmp", dir=destination.parent
    )
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, destination)
    except Exception:
        try:
            os.unlink(temporary)
        except FileNotFoundError:
            pass
        raise
    return destination
