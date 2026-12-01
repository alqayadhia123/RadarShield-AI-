# Contributing

Thank you for helping improve RadarShield-AI.

## Project boundary

Contributions must remain within the educational, defensive-resilience scope in [docs/safety_scope.md](docs/safety_scope.md). Use generic synthetic data and abstract state models only. Do not add live sensor integrations, operational target tracking, electronic attack, jamming, spoofing, weapon guidance, or real-world defence-system interfaces.

## Development workflow

1. Open an issue describing the research or engineering objective.
2. Explain the data source and licensing, or document the synthetic generator assumptions.
3. Make a focused, minimal change.
4. Add tests for normal behaviour, invalid inputs, and relevant numerical edge cases.
5. Run the following checks locally:

   ```bash
   python -m pip install -e ".[dev]"
   pytest
   ruff check .
   ruff format --check .
   ```

6. Update documentation and record limitations.
7. Submit a pull request with the motivation, implementation summary, test evidence, and safety-scope assessment.

## Quality requirements

- Keep public functions typed and documented.
- Prefer deterministic tests with explicit seeds.
- Reject non-finite numerical inputs where they would invalidate results.
- Do not report synthetic metrics as field or operational performance.
- Avoid adding mandatory dependencies when an optional extra is sufficient.
- Do not include secrets, personal data, classified data, or restricted operational datasets.

## Review criteria

A change is ready for review when its purpose, provenance, tests, failure modes, documentation, and safety implications are clear.
