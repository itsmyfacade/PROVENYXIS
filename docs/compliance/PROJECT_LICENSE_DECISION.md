# Project license decision summary

PROVENYXIS-authored material is licensed under AGPL-3.0-only. This document
remains a comparison record and is not legal advice; it does not change the
licenses of third-party components.

| Question | MIT | Apache-2.0 |
|---|---|---|
| Redistribution | Broad permission to use, modify, combine and redistribute in source or binary form, subject to preserving the copyright and license notice | Broad permission to use, modify, combine and redistribute, with license, modification notices, attribution/NOTICE and patent terms preserved as applicable |
| Patent position | No express contributor patent grant or retaliation clause in the short license text | Express contributor patent license and termination provision for patent litigation |
| Contributions | No inbound contribution terms beyond the chosen license; a separate CLA or contribution agreement would need to be explicit | Contributions are generally submitted under Apache-2.0 unless a separate agreement says otherwise |
| Practical compatibility | Simple and widely compatible with permissive dependencies; downstream users receive fewer explicit patent protections | More explicit patent protection and notice requirements; still permissive, but requires more compliance text |
| Product fit | Smaller compliance surface for a portfolio source project if patent language is not a priority | Stronger fit when downstream commercial use and patent clarity are priorities, provided notices and contributor policy are maintained |

The Founder should choose one license after confirming ownership of all project-authored material and reviewing third-party asset boundaries. Selecting MIT or Apache-2.0 for PROVENYXIS would not relicense PyMuPDF, Tesseract, model weights, fonts, icons or other third-party components. Their original terms and notices remain applicable.

References: [MIT License](https://opensource.org/license/mit), [Apache License 2.0](https://www.apache.org/licenses/LICENSE-2.0.html), and [PyMuPDF licensing](https://pymupdf.io/licensing).
