# AGPL-3.0-only publication gate

This is an engineering readiness record, not legal advice.

## Proposed project license

The proposed governing license for PROVENYXIS source is **GNU Affero General
Public License, version 3 only (AGPL-3.0-only)**. The official unmodified
license text must be added as `LICENSE` only after the copyright holder confirms
authority to license the project. Until then, the repository remains private
and the project license is not effective.

The AGPL choice applies only to project-authored material. It does not relicense
third-party packages, model weights, Tesseract or tessdata, native libraries,
fonts, icons, generated corpus data, or the protected AEGIS repository.

## Ownership evidence and open confirmation

The current Git history contains one author identity: Oneidy Constanza-Garcia
(`itsmyfacade@gmail.com`). That is repository evidence, not independent proof
of copyright ownership, work-made-for-hire status, contributor assignment, or
third-party asset rights. The Founder must confirm those facts before changing
visibility or publishing covered source and binaries.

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

Status: **BLOCKED_EXTERNAL** for public publication until the Founder confirms
copyright ownership, authorizes AGPL-3.0-only, and resolves the remaining
third-party distribution and signing decisions.
