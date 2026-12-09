# AEGIS integration

The stable consumer boundary is `POST /v1/retrieve`. AEGIS can submit a query, department/project filters and access context, then map each result's stable chunk/document/version/source fields into its evidence registry. No original AEGIS source changes are included in this repository.

The disposable integration copy uses the same five-node graph and maps an ATLAS result to `ATLAS-{chunk_id}` evidence IDs. ATLAS chunk IDs are lowercase hexadecimal values; the disposable AEGIS citation parser accepts both those IDs and AEGIS-native uppercase IDs, then still requires registry membership and lexical claim support.

Run the integration scenarios after starting ATLAS:

```powershell
python scripts/run_investigation.py --mode atlas --question "What evidence explains the budget variance?"
python scripts/run_investigation.py --mode aegis --question "Why would a partner receive HTTP 403 after deployment?" --scenario-id SCN-001
python scripts/run_investigation.py --mode connected --question "Why would a partner receive HTTP 403 after deployment?" --scenario-id SCN-001
```

The connected result is accepted only when its report status, citations and five-node trace are returned by the actual graph. If the ATLAS process cannot bind or its runtime database is read-only, the command fails rather than substituting local evidence.
