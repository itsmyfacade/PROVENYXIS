# Public repository controls

This checklist distinguishes repository configuration that is verified from
controls that require direct Founder action.

## Verified current state

- Repository: `itsmyfacade/PROVENYXIS`.
- Visibility: public, authorized on 2026-12-10.
- Default branch: `main`.
- `SECURITY.md`, contributor guidance, PR template and issue templates exist.
- CI workflows exist for Python/browser validation, release quality, desktop
  packaging, macOS diagnostics and CodeQL Python analysis.
- Current source history scan found no credential patterns or private runtime
  artifacts.
- AGPL-3.0-only is present and anonymously readable.
- The nine historical releases are drafts with 52 retained assets; anonymous
  asset checks returned HTTP 404.

## Verified GitHub controls

- `main` branch protection is enabled.
- Required checks are `python` and `browser`.
- One approving pull-request review is required, with stale-review dismissal
  and last-push approval.
- Conversation resolution and linear history are required.
- Force pushes and branch deletion are disabled.
- Secret scanning, push protection and Dependabot security updates are enabled.
- Workflow-level permissions are read-only by default; release write permission
  is scoped to the gated release job.
- CodeQL Python analysis is defined in `.github/workflows/codeql.yml` with
  `security-events: write` limited to its analysis job.

## Remaining settings to verify or enable directly

- Dependency-review enforcement is not configured as a required status check.
- Private vulnerability reporting was not exposed by the inspected API and
  should be confirmed in the repository Security settings.
- CodeQL workflow execution on the public repository is pending the protected
  branch merge of this workflow.

Trusted desktop distribution remains separate: unsigned Windows and
unnotarized macOS artifacts must not be advertised as trusted downloads.
