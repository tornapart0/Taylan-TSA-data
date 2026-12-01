# Can upstream gauges improve three-hour high-water forecasts?

Competition research working copy • December 2026

Double-click Run Study.command on Taylan’s Mac, or run python3 study.py with NumPy installed. The run regenerates the simulated dataset, both prediction files, event logs and results. The PNG illustrates the first held-out simulated event. This study uses a new fixed-feature graph model and scores the downstream outlet only.

## Dataset generation and AI disclosure

OpenAI ChatGPT (Codex, GPT-6) authored the deterministic simulation, analysis code and this working summary on December 1, 2026. The exact user instruction was “create changes and adjust the projkect until the project is aptly suited for TSA compeition”. It followed a discussion about upstream gauges, synthetic storms, observed validation, fair baselines, event scoring and the national TSA climate and environmental sustainability theme. The assistant chose the assumptions and generated the CSV by executing synthetic() in study.py, seed 20261201. The CSV rows are simulation outputs from AI-authored code. Preserve this distinction in the team’s AI disclosure. The student should confirm that this generation method satisfies their chapter’s interpretation of the event prompt.

ai_river.csv contains 26,280 rows. Hour is an integer from 0 to 8759. Station is an integer from 1 (headwater) to 3 (outlet). Rain_mm is hourly precipitation depth in millimetres. Flow_m3s is simulated hourly discharge in cubic metres per second. The generator creates regional pulses with site-specific size and timing, adds noise, and propagates upstream discharge after four hours. This assumption favors a model that can see upstream observations. Simulated stations have no geographic coordinates.

## Study design

Each forecast uses 12 hours of known rain and flow to estimate outlet flow three hours ahead. Models train on the first 80% by target time, and are scored on the final 20%. The two neural models use the same seeded hidden layer, ridge-fitted output, and outlet inputs. Only the directed message from the immediate upstream gauge changes. All normalization parameters and the outlet’s 95th-percentile high-water threshold come from training hours. The observed comparison refits each model on that river’s training period. It measures model design performance across two settings and does not test direct transfer of simulated weights.

An event is a continuous run of above-threshold hours. An alarm is a continuous run of predicted above-threshold target hours. An alarm counts as false if it overlaps no actual event. Event lead is onset minus the forecast issue time of the first correctly predicted above-threshold target in the episode. Positive lead counts as early. Crossings close together may be part of the same storm. The research threshold has no official flood-stage meaning.

## Findings

Adding the upstream gauge reduced simulation MAE from 3.47 to 3.09 m³/s (11%). Both learned models warned early for all six episodes, with the same median lead of 2.5 hours. The upstream model had two false alarm episodes versus three for the local model. Six episodes provide limited evidence about alarm rates. At Conowingo, persistence had the lowest MAE (228.88 m³/s), followed by the local model (275.49) and the graph model (306.86). No observed test hour crossed the training threshold. Real-world high-water detection remains unevaluated.

## Next evidence and competition materials

Collect a longer discharge and rainfall record with multiple independent high-water events, reserve a later interval before fitting, and report event-level uncertainty. False alarms and missed warnings have different costs for communities. Discuss that tradeoff alongside how simulated channel routing simplifies local inflows, variable travel times and reservoir operations.

For competition, the students should independently interpret the evidence, document their own contributions, complete the AI disclosure and use the official portfolio and poster format. No team ID, student work log, or student-authorship attestation has been created.

## Sources

- Observed input and original project: https://github.com/tornapart0/Taylan-TSA-data/tree/main/outputs/Flood-Susquehanna/observations-3h/dataset
- National theme and poster template: https://tsaweb.org/competitions/themes-and-problems
- National event guide: https://www.pca-tsa.org/HS/HS%20-%20Data%20Science%20and%20Analytics.pdf
