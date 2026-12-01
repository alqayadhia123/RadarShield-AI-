"""Portable experiment manifests for reproducible synthetic research runs."""
from __future__ import annotations
import hashlib, importlib.metadata, json, os, platform, subprocess, sys, tempfile
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

def _git_revision() -> str | None:
    try:
        result = subprocess.run(["git", "rev-parse", "HEAD"], check=True, capture_output=True, text=True, timeout=2)
    except (OSError, subprocess.SubprocessError):
        return None
    return result.stdout.strip() or None

def _versions(names: tuple[str, ...]) -> dict[str, str | None]:
    output = {}
    for name in names:
        try: output[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError: output[name] = None
    return output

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
        return asdict(self)

def create_experiment_manifest(*, experiment_id: str, seed: int, configuration: dict[str, Any],
    dimensions: dict[str, int], metrics: dict[str, Any],
    limitations: tuple[str, ...] = ("Synthetic or authorized civil/industrial data only.",
    "Benchmark results do not establish field performance.")) -> ExperimentManifest:
    """Capture revision, environment, seed, dimensions, metrics, and config digest."""
    if not isinstance(experiment_id, str) or not experiment_id.strip():
        raise ValueError("experiment_id must be non-empty")
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise ValueError("seed must be an integer")
    if any(not isinstance(k, str) or isinstance(v, bool) or not isinstance(v, int) or v < 0 for k,v in dimensions.items()):
        raise ValueError("dimensions must map strings to non-negative integers")
    try:
        canonical = json.dumps(configuration, sort_keys=True, separators=(",", ":"), allow_nan=False)
        json.dumps(metrics, sort_keys=True, allow_nan=False)
    except (TypeError, ValueError) as exc:
        raise ValueError("configuration and metrics must be finite JSON-compatible values") from exc
    return ExperimentManifest("1.0", experiment_id.strip(), datetime.now(timezone.utc).isoformat(),
        _git_revision(), sys.version.split()[0], platform.platform(), seed, configuration,
        hashlib.sha256(canonical.encode()).hexdigest(), dimensions, metrics,
        _versions(("numpy","scipy","scikit-learn","paho-mqtt","pyod","torch","stonesoup")), limitations)

def write_experiment_manifest(manifest: ExperimentManifest, path: str | Path) -> Path:
    """Atomically write a JSON manifest."""
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(manifest.to_dict(), indent=2, sort_keys=True, allow_nan=False) + "\n"
    fd, temporary = tempfile.mkstemp(prefix=f".{destination.name}.", suffix=".tmp", dir=destination.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            stream.write(payload); stream.flush(); os.fsync(stream.fileno())
        os.replace(temporary, destination)
    except Exception:
        try: os.unlink(temporary)
        except FileNotFoundError: pass
        raise
    return destination
