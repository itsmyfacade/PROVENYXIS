# PROVENYXIS desktop release status

## Current correction

The Windows preview crash was caused by passing `app_dir` to
`uvicorn.Config`. The launcher now imports the ASGI `app` object after setting
the workspace and bundled-frontend environment, then passes that object to
`Config`. The old string-import path and invalid keyword are gone.

`tests/test_desktop_launcher.py` launches the real source launcher in smoke
mode, verifies HTTP health, and verifies process shutdown. The desktop release
workflow also starts the packaged Windows executable in smoke mode before
uploading the artifact.

## Compatibility identifiers

The Python package remains internally named `atlas`, and environment variables
remain `ATLAS_*` until a versioned migration is proven safe for existing
workspaces and AEGIS. These are compatibility identifiers, not current product
branding.

## First run

The desktop launcher creates a writable workspace under the user's
`.provenyxis/workspace` directory and does not seed documents by default.
Sample content is opt-in with `PROVENYXIS_SAMPLE_WORKSPACE=1`. Users can import
documents through the workbench's document library; the backend continues to
enforce its supported-format and size validation.

## Release classification

The Windows portable package is an unsigned preview. It is not a trusted
publisher release and does not bypass SmartScreen or antivirus controls. Code
signing, installer packaging, local installation acceptance, and macOS native
runtime acceptance require additional platform-specific validation.
