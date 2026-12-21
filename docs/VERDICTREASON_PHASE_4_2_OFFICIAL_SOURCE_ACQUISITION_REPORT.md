# VerdictReason — Phase 4.2 Official Source Acquisition Report

**Date:** `2026-12-20`
**Newly Acquired Official Documents:** `0`

---

## 1. Live Portal Acquisition Attempts & Exact Blockers

| Portal | Target URL | Method 1: Sandboxed `httpx.get()` | Method 2: Chrome `browser` Subagent |
| :--- | :--- | :--- | :--- |
| India Code (Root) | `https://www.indiacode.gov.in/` | `ConnectError: [Errno 11001] getaddrinfo failed` (DNS failure) | `ENOENT` on `DevToolsActivePort` (Chrome remote debugging not active) |
| India Code (BSA Record) | `https://www.indiacode.nic.in/handle/123456789/21494` | `ConnectError: [Errno 11001] getaddrinfo failed` (DNS failure) | `ENOENT` on `DevToolsActivePort` |
| eGazette of India | `https://egazette.gov.in/` | `ConnectError: [Errno 11001] getaddrinfo failed` (DNS failure) | `ENOENT` on `DevToolsActivePort` |
| Ministry of Home Affairs | `https://www.mha.gov.in/` | `ConnectError: [Errno 11001] getaddrinfo failed` (DNS failure) | `ENOENT` on `DevToolsActivePort` |

## 2. Exact Manual Acquisition Checklist
1. Open `https://www.indiacode.nic.in/handle/123456789/21494` and `https://www.indiacode.gov.in/` in a networked browser and download the latest consolidated BSA PDF into a Phase 4.2 intake folder (without overwriting `backend/data/raw/bsa/a2023-47.pdf`).
2. Search `https://egazette.gov.in/` for any BSA amendment, corrigendum, or notification published after `2025-10-06`.
3. Verify `S.O. 849(E)` and any subsequent BSA notifications on `https://www.mha.gov.in/`.
4. Record official URL, issuing authority, publication date, retrieval timestamp, page count, and SHA-256 for every downloaded PDF.
