# Offline write safety gate

The legacy mobile queue uses unencrypted AsyncStorage and is not scoped to a verified account or facility. Automatic replay and new enqueue operations are disabled until qualification. Existing records are not automatically deleted or exposed in the conflict view. Do not copy them into support tickets or CI logs.

## Recovery
A designated hospital data protection and clinical team must reconcile unknown outcomes against authoritative server records, using an approved local procedure. Use the existing paper continuity procedure during interruptions. Never assume a timeout means a write was not committed. Do not purge pending records without explicit authorized reconciliation.

## Reactivation requirements
- Encrypted local storage, account and facility binding, controlled logout and device-loss handling.
- Durable per-operation keys and server-side idempotency for each allowlisted write.
- Crash/restart and network-loss tests before and after commit; atomic local state transitions.
- No automatic replay of legacy unscoped records.
- Visible pending, unknown, reconciled, and rejected states.
- Android/iOS device validation and clinical, security and DPO approval.

This change deliberately reduces offline write availability to avoid duplication and cross-account disclosure. It is not a complete offline-first implementation.
