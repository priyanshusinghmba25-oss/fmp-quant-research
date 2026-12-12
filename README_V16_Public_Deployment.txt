FMP QUANT RESEARCH — V16 PUBLIC DEPLOYMENT HARDENING
==================================================

PURPOSE
-------
V16 is a separate public-deployment build derived from the locally tested V15
application. It is locked to synthetic demonstration data. It does not provide
a selector or code path for local audited research files. The private V15 local
application remains separate and should be retained unchanged.

WHAT V16 CHANGES
----------------
- Removes the Audited research (local files) environment selector entirely.
- Fixes the public app to use only ./public_demo_data.
- Generates deterministic synthetic CSVs when the demo package is absent or
  incomplete; normal reruns read the generated files.
- Adds a persistent synthetic-data disclosure across the research workspace.
- Replaces sample-specific audited research disclosures in the public
  methodology workspace with public-demo-only documentation.
- Keeps the seven existing research workspaces and their analytical presentation
  structure.
- Restricts CSV downloads to synthetic demo data.
- Does not include the V4 engine, raw NSE inputs, audited CSVs or private reports.

IMPORTANT
---------
All demo tickers, returns, performance metrics, risk statistics, regime labels
and statistical-test values are artificial examples. They are not NSE data,
audited project findings, calibrated market simulations or investment research.
The displayed benchmark series is synthetic and is not an actual NIFTY 200 TRI
series. Do not cite the demo outputs as empirical results.

PACKAGE CONTENTS
----------------
app.py                         Streamlit Cloud entrypoint (V16 public-only)
app_fmp_quant_research_v16.py  Same source for local versioned testing
requirements.txt               Minimal runtime dependencies
.streamlit/config.toml         Theme and safe server defaults
.gitignore                     Excludes environments, secrets and clutter
DATA_FILE_MANIFEST.csv         Include/exclude inventory
deployment_preflight_public.py Checks the clean deployment folder
public_demo_data/.gitkeep      Runtime-generated synthetic CSV location

LOCAL TEST — WINDOWS / VS CODE
------------------------------
1. Extract this ZIP into a NEW, CLEAN folder, not inside the audited project
   submission folder.
2. Open that new folder in VS Code.
3. Open Terminal > New Terminal.
4. Create and activate a clean environment:
     python -m venv .venv
     .venv\Scripts\Activate.ps1
5. Install packages:
     python -m pip install -r requirements.txt
6. Run the preflight check:
     python deployment_preflight_public.py
7. Launch locally:
     python -m streamlit run app.py --server.port 8507
8. Open http://localhost:8507 and verify that no data-environment selector
   exists and that the synthetic-only warning remains visible in every workspace.

GITHUB / STREAMLIT COMMUNITY CLOUD
----------------------------------
1. Use a dedicated deployment branch or, preferably, a dedicated repository
   containing only the files listed in this package.
2. Do not upload the outer or inner MBA submission folders. Do not commit the
   .venv, raw market data, audited output folders, audit reports, V4 source,
   local backups, personal documents, .env files or secrets.
3. Commit the package contents. The Streamlit app entrypoint is app.py.
4. In Streamlit Community Cloud, create an app from the chosen repository,
   branch and app.py path.
5. Keep the app public-demo-only. Do not add audited files or an environment
   switch to this public branch.
6. Test the hosted URL in a browser session not signed in as the repository owner.
7. Re-run the preflight and review the exact Git commit/file list before every
   public release.

DATA RIGHTS GATE
----------------
This synthetic-only build avoids publishing the audited NSE-derived datasets.
If you later decide to publish actual market data, derived results or audit
reports, first verify the exact upstream provider, retrieval terms, hosting and
display rights, and export/redistribution permissions. A professor's direction
to proceed with project development does not itself grant redistribution rights.
A private GitHub repository also does not itself grant data rights.

PRESERVATION / ROLLBACK
----------------------
- Keep app_fmp_quant_research_v15.py and the tested local V15 folder unchanged.
- Keep the V4 engine and audited source folders in the original private project.
- V16 is a separate public-facing build and must not replace V15 local research.

VALIDATION STATUS
-----------------
- Python syntax compilation: passed during package preparation.
- Static public-only checks: passed (no audited environment selector or local
  audited data-folder paths in the V16 source).
- User's local V15 runtime tests: previously reported successful by the user.
- V16 live runtime and hosted deployment: not yet tested; perform the local
  clean-folder test above before connecting GitHub or publishing.
