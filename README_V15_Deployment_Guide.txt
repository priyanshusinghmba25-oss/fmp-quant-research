FMP QUANT RESEARCH — V15 DEPLOYMENT PREPARATION KIT
====================================================

PURPOSE
-------
This kit prepares the V14.1 app for a first hosted deployment. It does NOT
publish the app, connect GitHub, upload datasets, or change V4 calculations.

RECOMMENDED ROUTE
-----------------
Phase 1: Private GitHub repository + Streamlit Community Cloud deployment.
Phase 2: Controlled beta with a small group of student testers.
Phase 3: Custom domain / branded public launch after licence, security,
         performance and user-testing checks are complete.

IMPORTANT: A public app does not require a public source-code repository.
Streamlit Community Cloud supports deploying from a private GitHub repo
and configuring the app to be public. Confirm the current visibility
settings during deployment.

KIT CONTENTS
------------
app.py                         V14.1 app entrypoint copy
requirements.txt               Python package dependencies
.streamlit/config.toml         App theme and headless server settings
.gitignore                     Excludes virtualenv, secrets and local clutter
DATA_FILE_MANIFEST.csv         Expected data files and release checks
deployment_preflight.py        Checks presence of required/optional data files
05_Corrected_Analysis_Outputs/ Empty placeholder; copy approved outputs here
06_Audit_and_Quality_Reports/  Empty placeholder; copy approved audit files here
08_Stock_Attribution_Data/     Empty placeholder; copy approved stock files here

REPOSITORY STRUCTURE
--------------------
Keep app.py and the three data folders at the repository root, as shown.
The app resolves these folders relative to app.py.

DATA RIGHTS — STOP GATE
----------------------
Do not push any market-data file to GitHub or deploy it until you have
confirmed the source provider's terms permit:
- hosted processing by the selected platform;
- public display of derived results;
- public download/export of any data exposed by the app;
- redistribution of raw or transformed data, if applicable.

A private repository is not a substitute for a data licence. Also note
that the current app provides CSV export controls. A public user may be
able to download those exported datasets from the app. Review each export
before enabling a public launch.

The exact upstream vendor, retrieval timestamp and redistribution terms
were not confirmed in the research audit documentation. Complete the
source register before launch.

SECURITY / PUBLICATION CHECKS
-----------------------------
- Keep .streamlit/secrets.toml and credentials out of GitHub.
- Do not include .venv, local machine paths, personal documents or unrelated
  project files.
- Use a dedicated repository containing only app code, approved data and
  documentation.
- Keep the V4 engine and original raw inputs outside the public deployment
  repository unless there is an explicit, documented reason and permission.
- Do not add login, personal data collection or analytics tracking without
  a separate privacy/security review.
- Review the CSV download buttons and decide exactly which files can be
  made available to anonymous users.
- Test app startup, all seven workspaces, filters, downloads and mobile layout.
- Retain a versioned offline backup before each deployment.

LOCAL PRE-FLIGHT
----------------
1. Copy only the approved audited output files into their matching folders.
2. Open a terminal in this folder.
3. Install requirements in a separate deployment test environment:
      python -m pip install -r requirements.txt
4. Run the file-presence check:
      python deployment_preflight.py
5. Start the app:
      streamlit run app.py
6. Test locally before connecting GitHub.

STREAMLIT COMMUNITY CLOUD DEPLOYMENT
------------------------------------
Official entry point:
https://share.streamlit.io/

You will need a GitHub account and repository admin access.
Recommended safe sequence:
1. Create a dedicated PRIVATE GitHub repository.
2. Add app.py, requirements.txt, .streamlit/config.toml, manifest,
   deployment_preflight.py, and only the data files approved for hosting.
3. Review every file in the GitHub commit before pushing.
4. Sign in to Streamlit Community Cloud and connect GitHub.
5. Deploy the app by selecting the repository, branch and app.py entrypoint.
6. Configure app visibility as public only after the data-rights and
   export review has passed.
7. Test the hosted URL using a browser session not signed in as the owner.

CUSTOM DOMAIN
-------------
Start with the hosted Streamlit URL. Treat a custom domain as a later
branding/hosting decision. Confirm the current domain-routing support and
architecture before buying a domain or promising a custom URL.

CURRENT STATUS
--------------
This is a deployment-preparation template. It contains no audited data
files, and it has not been deployed to GitHub or Streamlit Cloud.
The app code passed syntax compilation. Live deployment and runtime
compatibility still require local preflight and user testing.
