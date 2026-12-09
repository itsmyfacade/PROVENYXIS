# Data model

`documents` identify logical sources; `versions` identify content hashes; `chunks` carry active-version text and source metadata; `jobs` record processing status and error text. Retrieval returns `EvidenceChunk` plus lexical/dense scores and a rank explanation.
