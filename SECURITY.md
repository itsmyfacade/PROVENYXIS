# Security policy

PROVENYXIS is an independent preview project and is not a security-certified or commercially supported service.

## Reporting

Do not post credentials, private documents, personal data or exploitable details in a public issue. For a suspected vulnerability, contact the repository owner through a private GitHub security report or another private channel available to the owner. Include the affected revision, environment, reproduction steps and impact without attaching secrets.

## Current boundaries

- Public hosted mode is intended to be read-only synthetic demonstration data.
- The local API must bind to loopback unless an explicitly reviewed deployment configuration says otherwise.
- Client-provided identity headers are not trusted as authorization proof.
- Uploaded content and extracted text are untrusted data.
- Path traversal, unrestricted uploads, arbitrary tool execution and secret exposure are release blockers.
- The desktop previews are unsigned; do not disable SmartScreen, Gatekeeper or antivirus controls.

Authentication, durable identity administration, malware scanning, centralized policy management and production edge controls remain deployment responsibilities and are not claimed as complete by this repository.

## Supported disclosure practice

Please allow time for triage and a corrective release before public disclosure. Do not use this policy to submit credentials or private runtime data.
