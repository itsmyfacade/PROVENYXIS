# Installation and local use

## Windows preview

Download the Windows installer or portable ZIP from the [preview.22 release](https://github.com/itsmyfacade/PROVENYXIS/releases/tag/v0.1.0-preview.22). Verify the matching `.sha256` file before opening it. The installer does not require Python, Node.js or Docker. The portable ZIP can be extracted to a user-writable directory and launched from there.

These artifacts are unsigned previews. Windows may show normal SmartScreen warnings. Do not bypass security controls; use the checksum and release provenance to decide whether to proceed.

## macOS ARM64 preview

Download the `macos-arm64.zip` asset from the same release, verify its checksum, extract it, and open `PROVENYXIS.app`. The artifact is unsigned and unnotarized, so macOS may require the normal user-controlled approval flow. Intel Macs are not supported by this artifact.

## First launch and workspace data

The desktop runtime uses a user-writable workspace selected by the application or `PROVENYXIS_WORKSPACE` when running a controlled smoke test. Do not store mutable databases inside the installation directory. Back up the workspace database and source documents before upgrades or uninstall.

## Local developer runtime

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev,documents]"
.\.venv\Scripts\python.exe -m uvicorn src.provenyxis.api:app --host 127.0.0.1 --port 8100
```

Open `http://127.0.0.1:8100/ui`. Model-enabled workflows require separately provisioned, license-reviewed model assets; no model cache is included in the repository or preview artifacts.

## Zero-cost source installation

Source installation is the currently available distribution path that does not
claim Windows publisher trust or Apple notarization. Use a fresh virtual
environment, install the documented extras, set a private workspace, and start
the API or desktop launcher using the commands above. Keep optional OCR and
model assets outside the repository until their licenses and provenance are
reviewed. Do not disable SmartScreen, Gatekeeper, antivirus, or other
operating-system controls.

## License and corresponding source

PROVENYXIS-authored material is licensed under AGPL-3.0-only; see the
complete official text in [`LICENSE`](../LICENSE). Release binaries must be
accompanied by access to the exact corresponding source revision and the
packaging/build material needed to reproduce them. Third-party dependencies,
OCR runtimes, native libraries, fonts, icons and model assets retain their own
licenses and notices.

## Update limitations

The updater can validate and stage compatible signed metadata in controlled tests. The production public feed, production trust key and unattended installation are not activated. Check the release notes before upgrading and preserve the workspace independently.
