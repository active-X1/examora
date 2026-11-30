# ADR 0003: Offline data strategy

- Status: Proposed — implement in Phase 2
- Decision: Service worker for app shell/assets and IndexedDB for versioned downloadable content, bookmarks, notes and queued user changes.
- Constraints: Offline data is not authoritative for payment, entitlement, final scoring or account status. Sync operations require IDs, schema versions, deduplication and server validation.
