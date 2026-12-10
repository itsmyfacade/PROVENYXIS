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

## Canonical identifiers and migration behavior

The Python package is named `provenyxis`, and environment variables use the
`PROVENYXIS_*` namespace. Existing workspaces are migrated non-destructively to
the canonical paths, while historical records and AEGIS retrieval integration
remain resolvable through the supported migration behavior. These are active
PROVENYXIS identifiers, not compatibility branding.

## First run

The desktop launcher creates a writable workspace under the user's
`.provenyxis/workspace` directory and does not seed documents by default.
Sample content is opt-in with `PROVENYXIS_SAMPLE_WORKSPACE=1`. Users can import
documents through the workbench's document library; the backend continues to
enforce its supported-format and size validation.

## Release classification

The Windows portable package is an unsigned preview. It is not a trusted
publisher release and does not bypass SmartScreen or antivirus controls.

## Execution 04 evidence

The local Windows PyInstaller build completed from `desktop/PROVENYXIS.spec`.
The frozen executable became healthy in smoke mode, and the same executable
was extracted from a newly created portable ZIP and became healthy from the
extracted directory. The locally produced ZIP was
`PROVENYXIS-0.1.0-execution04-windows-x64-portable.zip` with SHA-256
`3feba43cce3fa60e97d47ab4220187d72d3aca39c370d4253a052b2babcfe80f`.
This locally generated binary is evidence for development validation only and
is intentionally not committed to source control.

`desktop/PROVENYXIS.iss` defines the Windows installer and the release
workflow builds and silently install-tests it on a runner with Inno Setup 6.
The hosted `v0.1.0-preview.15` Windows job compiled the installer, installed
the application, launched the installed executable in smoke mode, ran the
uninstaller, and confirmed delayed executable removal. Inno Setup is not
installed on the current development host, so this acceptance is hosted
Windows evidence rather than a local install run. No earlier installer was
available for upgrade testing.

The desktop workflow now treats Windows and macOS as independent jobs, emits
per-file SHA-256 records, includes CycloneDX-style Python dependency inventory
and third-party notice inventory, and only downloads macOS artifacts when the
macOS job succeeds. The macOS artifact, runtime, signing and notarization
remain unverified until a native runner executes the job. The hosted macOS job
for `v0.1.0-preview.15` was cancelled before steps and produced no artifact.

The isolated Docker acceptance also passed build/startup/health/readiness,
real upload and BM25 retrieval, restart retrieval, volume backup, restore into
a new volume, restored retrieval, and clean teardown. The backup archive and
temporary restore resources were removed after the test.

The SBOM and notice generators are machine-readable inventory tools. They do
not by themselves constitute legal clearance for native binaries, OCR assets,
model weights, or commercial redistribution.
