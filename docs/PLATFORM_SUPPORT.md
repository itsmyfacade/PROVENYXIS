# Platform support matrix

| Target | Artifact | What is verified | Current limitation |
|---|---|---|---|
| Windows x64 | Portable ZIP and Inno Setup installer | Local executable smoke and packaging configuration are verified; native installer acceptance remains separate | Authenticode signing, native GUI interaction and upgrade from an earlier installer are not verified |
| macOS arm64 | Native PyInstaller `.app` preparation | Bundle configuration is present; no completed native graphical run is claimed | macOS runner diagnostic is external/queued; Apple signing, notarization, installation and upgrade are not verified |
| macOS Intel | None | No artifact published | Not built or tested |
| Linux | Source/runtime configuration only | Local Python/API tests where executed | No desktop artifact or installer is published |
| Hosted demo | HTTPS browser workbench | Read-only synthetic demonstration and API/browser checks where recorded | Not a desktop distribution and not a production customer-data service |

The preview artifacts are unsigned development builds. Do not disable SmartScreen, Gatekeeper or antivirus controls.
