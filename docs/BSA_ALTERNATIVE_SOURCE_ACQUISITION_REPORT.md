# VerdictReason — Alternative Official BSA Source Acquisition Report

> **Retrieval Date:** `2026-12-20T15:22:00+05:30` | **Result:** **`PARTIAL`**
> **Baseline Integrity:** `backend/data/raw/bsa/a2023-47.pdf` (`554b2b4ae3d9f09bf31e6e1ba2b2cb8a4e7f4f5ffd6f3156736752cbbce116d5`), corpus chunks, mappings, and `pending_review` statuses remain untouched.

---

## 1. Acquisition Summary

| Target | URL | HTTP Status / Error | Content-Type / Magic | Size (Bytes) | Pages | SHA-256 | Document Identity |
| :--- | :--- | :--- | :--- | :---: | :---: | :--- | :--- |
| **1. 2025 Consolidated BSA (India Code)** | `https://upload.indiacode.nic.in/view-casepdf?id=AC_CEN_5_23_00049_2023-47_1719292804654&type=act` | **Failed:** `URLError [WinError 10060]` (connection timed out) | *(N/A)* | `0` | *(N/A)* | *(N/A)* | **Not retrieved** |
| **2. Original 2023 Gazette Act (Meghalaya Law Dept.)** | `https://meglaw.gov.in/acts/The_Bharatiya_Sakshya_Adhiniyam_No_47_of_2023.pdf` | **`200 OK`** | `application/pdf` / `%PDF-1.6` | `1,218,408` | `47` | `31ee68ea57b5303bf6697b5d8cb2004b9eb9180d7e9cbcbbdbf5bccab7cda5c1` | **Original 2023 Gazette Act** (`NO. 47 OF 2023`, `25th December, 2023`) |

- **Temporary Save Path (Target 2):** `C:\Users\Kulsu\.gemini\antigravity\brain\65ae8117-6b8e-42ad-8c34-cf8685f6b5c9\scratch\bsa_acq\meglaw_2023_gazette.pdf`

## 2. Distinction & Limitations
- **Original 2023 Act vs. 2025 Consolidated Text:** `meglaw_2023_gazette.pdf` is the `47`-page original enacted `2023-12-25` Gazette print, distinct from the `54`-page `2025-10-06` India Code consolidated baseline (`a2023-47.pdf`).
- **Currency Limitation:** Because `upload.indiacode.nic.in` timed out (`WinError 10060`), no post-`2025-10-06` consolidated text was retrieved; post-`2025-10-06` statutory currency remains **`currency_unconfirmed`**.
