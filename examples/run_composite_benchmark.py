"""Run the composite synthetic benchmark suite and save its provenance."""

from __future__ import annotations

import json
from pathlib import Path

from radarshield.benchmark_suite import run_composite_synthetic_suite, save_suite_manifest


def main() -> None:
    summary, manifest = run_composite_synthetic_suite()
    output = save_suite_manifest(
        manifest,
        Path("artifacts/experiments/composite-synthetic-benchmark.json"),
    )
    print(
        json.dumps(
            {
                "experiment_id": manifest.experiment_id,
                "anomaly_metrics": summary.anomaly_metrics,
                "candidate_anomaly_metrics": summary.candidate_anomaly_metrics,
                "anomaly_comparison": summary.anomaly_comparison,
                "resilience_cases": len(summary.resilience_cases),
                "manifest": str(output),
                "limitations": list(manifest.limitations),
            },
            indent=2,
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
