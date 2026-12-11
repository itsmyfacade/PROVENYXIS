# PROVENYXIS desktop release status

## Cross-platform hardening status

The macOS PyInstaller path uses an onedir `COLLECT` tree inside
`PROVENYXIS.app`. Windows retains its one-file executable and Inno Setup
installer path. The reusable `scripts/native_acceptance.py` harness launches
the packaged executable, checks health and readiness, ingests synthetic TXT and
PDF fixtures, verifies retrieval citation lineage and insufficient-evidence
behavior, restarts against the same workspace, and checks an external sentinel.

The macOS diagnostic workflow runs that harness on an ARM64 runner and writes
only non-sensitive log evidence. It does not upload bundles or executables.
Production release publication is currently fail-closed because the repository
does not have an approved private artifact transport for moving final binaries
between platform jobs before authorization. GitHub Actions artifacts are not
treated as a private release transport.

`scripts/resolve_release_version.py` is the single workflow version resolver.
Tagged jobs require a validated `v0.1.0-preview.N` tag. Manual diagnostics use
the validated `diagnostic_version` input and cannot turn a branch name into a
release version.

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

The current Windows hardening pass compiled an unsigned installer with Inno
Setup 7.1.1, installed it into a disposable directory, ran the final installed
executable through the native acceptance harness, and uninstalled it
successfully. Installer SHA-256:
`d15404a6d1f636674d788ca8d8032f20c39ab16ac58bbbce92d5299a23982564`.
This is functional acceptance only. Historical upgrade acceptance remains
unexecuted because no legitimate previous installer was available.

The controlled two-version disposable test subsequently completed
`SYNTHETIC_UPGRADE_MECHANICS_ACCEPTANCE`: `0.1.0-preview.1` upgraded to
`0.1.0-preview.2`, executable metadata changed, native acceptance passed
before and after upgrade, the workspace and external sentinel were preserved,
and uninstall removed the installed executable. This is synthetic installer
mechanics evidence, not historical production upgrade acceptance.

## Private artifact transport decision record

The current recommendation is Founder-controlled local release staging on the
release workstation. It has zero incremental service cost, keeps unsigned or
uncleared binaries out of public Actions artifacts, and allows the Founder to
review final digests and role-separated evidence before any publication step.
The staging directory must be disposable, access-controlled, excluded from Git,
and bound to an immutable manifest containing the exact source commit, platform,
architecture, version, artifact hashes and sizes, SBOM, notices, inventories,
platform acceptance evidence, licensing decision and Founder authorization.
After verification, staged material is deleted or retained only in the private
release archive according to the retention decision.

Private repository or private workflow staging is a possible zero-incremental-
cost alternative only after visibility, Actions artifact retention, access,
reviewer and administrative bypass settings are verified. Private object
storage with short-lived scoped credentials provides stronger separation but
adds service and credential-management requirements. A dedicated release runner
or workstation provides the clearest custody boundary but adds operational
maintenance. None of these alternatives is configured here, so the release
workflow remains fail-closed and public distribution remains disabled.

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
