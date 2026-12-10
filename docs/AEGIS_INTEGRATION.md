# AEGIS integration

The stable consumer boundary is `POST /v1/retrieve`. AEGIS can submit a query, department/project filters and access context, then map each result's stable chunk/document/version/source fields into its evidence registry. No original AEGIS source changes are included in this repository.

The AEGIS integration maps each PROVENYXIS result to the canonical `PROVENYXIS-{chunk_id}` evidence namespace. The adapter preserves the stable chunk, document, version, and source fields, and the AEGIS parser still requires registry membership and lexical claim support.

Run the integration scenarios after starting PROVENYXIS:

```powershell
python scripts/run_investigation.py --mode provenyxis --question "What evidence explains the budget variance?"
python scripts/run_investigation.py --mode aegis --question "Why would a partner receive HTTP 403 after deployment?" --scenario-id SCN-001
python scripts/run_investigation.py --mode connected --question "Why would a partner receive HTTP 403 after deployment?" --scenario-id SCN-001
```

The connected result is accepted only when its report status, citations and five-node trace are returned by the actual graph. If the PROVENYXIS process cannot bind or its runtime database is read-only, the command fails rather than substituting local evidence.
