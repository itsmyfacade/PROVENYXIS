# Platform support matrix

| Target | Artifact | What is verified | Current limitation |
|---|---|---|---|
| Windows x64 | Portable ZIP and Inno Setup installer, `v0.1.0-preview.22` | Hosted packaging, installer smoke, executable health and uninstall smoke | Native GUI interaction, Authenticode signing and upgrade from an earlier installer are not claimed |
| macOS arm64 | Native PyInstaller `.app` in ZIP, `v0.1.0-preview.22` | `macos-15` ARM64 bundle metadata, Mach-O, resources, TXT/PDF ingestion, BM25 retrieval, persistence and extracted-ZIP smoke | Native GUI interaction, Apple signing and notarization are not claimed |
| macOS Intel | None | No artifact published | Not built or tested |
| Linux | Source/runtime configuration only | Local Python/API tests where executed | No desktop artifact or installer is published |
| Hosted demo | HTTPS browser workbench | Read-only synthetic demonstration and API/browser checks where recorded | Not a desktop distribution and not a production customer-data service |

The preview artifacts are unsigned development builds. Do not disable SmartScreen, Gatekeeper or antivirus controls.
