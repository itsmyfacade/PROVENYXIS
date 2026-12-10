# AGPL-3.0-only publication gate

This is an engineering readiness record, not legal advice.

## Effective project license

PROVENYXIS-authored material is licensed under the **GNU Affero General Public
License, version 3 only (AGPL-3.0-only)**. The complete, unmodified official
license text is present at `LICENSE`. The Founder has confirmed ownership of
the original project-authored work and authorized this license for that scope.

The AGPL choice applies only to project-authored material. It does not relicense
third-party packages, model weights, Tesseract or tessdata, native libraries,
fonts, icons, generated corpus data, or the protected AEGIS repository.

## Ownership and attribution record

The current Git history contains one author identity: Oneidy Constanza-Garcia
(`itsmyfacade@gmail.com`). The Founder has additionally represented that the
original project-authored work was independently developed and is not subject
to employer, client, contractor or external-contributor ownership agreements.
This record does not relicense third-party assets or the protected AEGIS
project.

## Distribution obligations to prepare for

- Preserve copyright, license and applicable third-party notices.
- Provide Corresponding Source for distributed covered binaries, including the
  applicable build and packaging material needed to reproduce them.
- For a modified network service, provide the Corresponding Source offer or
  access required by AGPL section 13.
- Keep model, OCR and native-runtime terms separate from the project license.
- Record release source revision, artifact hashes, SBOM and notices together.
- Do not imply that the AGPL grants trademark rights or permission to redistribute
  the original AEGIS project.

## Compatibility review

The current production documents extra excludes PyMuPDF. It remains a
development-only fixture dependency and must not be included in public build
environments unless its AGPL/commercial terms are separately accepted.

Tesseract binaries/tessdata, native PDF/image libraries, model weights,
tokenizers, fonts and icons require their own notices and redistribution checks.

## Release gate

Status: **TECHNICALLY PREPARED; PUBLIC VISIBILITY NOT AUTHORIZED**. The
ownership/license gate is satisfied by the Founder authorization. Third-party
artifact clearance, platform signing/notarization, update-feed trust and
repository visibility remain separate publication decisions.
