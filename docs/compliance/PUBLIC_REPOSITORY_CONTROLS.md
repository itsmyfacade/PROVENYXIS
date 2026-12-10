# Public repository controls

This checklist distinguishes repository configuration that is verified from
controls that require direct Founder action. It does not change repository
visibility.

## Verified current state

- Repository: `itsmyfacade/PROVENYXIS`.
- Visibility: private.
- Default branch: `main`.
- `SECURITY.md`, contributor guidance, PR template and issue templates exist.
- CI workflows exist for Python/browser validation, release quality, desktop
  packaging and macOS diagnostics.
- Current source history scan found no credential patterns or private runtime
  artifacts.

## Required before public visibility

Configure and verify in GitHub repository settings:

- Branch protection or ruleset for `main`.
- Required `atlas-ci` status checks: Python and browser jobs.
- Pull-request review requirement and no direct force-push policy.
- Secret scanning and push protection.
- Dependabot alerts and security updates.
- Dependency review for pull requests where available.
- Actions least-privilege default permissions and approved actions policy.
- Release permissions limited to approved maintainers/workflows.
- Private vulnerability reporting enabled if available.

The authorized connector did not expose read-only confirmation for these
settings. They are therefore **NOT VERIFIED**, not presumed disabled or enabled.

## Publication sequence

1. Founder approves the historical withdrawal list in
   `HISTORICAL_RELEASE_DISPOSITION.md`.
2. Founder removes or withdraws the listed downloadable assets through GitHub's
   release controls without deleting tags.
3. Founder enables and verifies the controls above.
4. Founder changes repository visibility to public.
5. Anonymous checks verify the exact source link from the hosted demo and the
   current source tag/commit.

Trusted desktop distribution remains separate: unsigned Windows and
unnotarized macOS artifacts must not be advertised as trusted downloads.
