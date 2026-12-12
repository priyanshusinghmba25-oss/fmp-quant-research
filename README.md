# FMP Quant Research Platform — V17 private deployment

This branch contains the V17 full audited research application code. It is intentionally separate from the V16 synthetic public demo branch.

## Files

- `app.py` — V17 Streamlit research platform. The seven research workspaces and analytical calculations are retained from the validated V17 source.
- `requirements.txt` — Python runtime dependencies.
- `.streamlit/config.toml` — minimal Streamlit runtime configuration.
- `.gitignore` — prevents local credentials and research datasets from being committed.

## Private data handling

The audited research datasets are **not included** in this repository. The application does not generate synthetic data or silently substitute demo results.

The app expects a private data root containing:

```text
FMP_DATA_ROOT/
├── 05_Corrected_Analysis_Outputs/
├── 06_Audit_and_Quality_Reports/
└── 08_Stock_Attribution_Data/
```

For local use, place the three folders alongside `app.py`, or set the environment variable `FMP_DATA_ROOT` to their parent directory.

For a hosted deployment, configure the Streamlit secret `FMP_DATA_ROOT` only after a secure storage provider has been selected and its files are made available to the app runtime. A secret containing a path does not itself upload or mount files.

Example `.streamlit/secrets.toml` for a runtime where the data has already been mounted:

```toml
FMP_DATA_ROOT = "/mount/private/fmp-data"
```

Do not commit `secrets.toml`, credentials, raw market data, or derived datasets. Verify the source provider's redistribution and hosting terms before moving any market data to a cloud service.

## Run locally

```bash
python -m pip install -r requirements.txt
streamlit run app.py
```

## Deployment entry point

Use `app.py` as the Streamlit Community Cloud entrypoint. The app will display a clear data-connection message until the private audited data store is configured. This is intentional; it prevents the deployment from appearing to show actual audited results when the data is unavailable.

## Research integrity

The application is a visualisation and research interface for the saved audited outputs. It does not rerun or alter the V4 backtesting engine. Historical results are not live trading signals, investment advice, or guarantees of future performance.
