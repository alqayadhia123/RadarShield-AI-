# Safety Scope and Data Boundaries

## Permitted scope

RadarShield-AI is limited to educational and defensive-resilience research using generic synthetic signals and abstract point-state simulations. Permitted work includes:
- Basic DSP concepts such as FFT and spectrograms on generic tones and noise.
- Statistical anomaly detection on generated feature vectors.
- Abstract state-estimation and tracking exercises with no real-world sensor feeds.
- Software fault injection, missing-data tests, reproducibility, and uncertainty reporting.

## Excluded scope

Do not add features that enable or optimize:
- Jamming, spoofing, electronic attack, or disruption of communications/sensors.
- Real-world target detection, identification, tracking, geolocation, or engagement.
- Weapon guidance, fire-control, tactical sensor management, or air-defence evasion.
- Reverse engineering, exploitation, or bypass of deployed defence systems.

## Data policy

- Use synthetic data or clearly licensed public educational data only.
- Do not ingest classified, restricted, personal, or operationally sensitive data.
- Do not connect to live RF hardware or operational networks.
- Document provenance, license, transformations, and limitations for every external dataset.

## Review gate

Every new module must include: (1) a clear research purpose, (2) data provenance, (3) unit tests, (4) failure modes, and (5) an explicit safety review against this document.
