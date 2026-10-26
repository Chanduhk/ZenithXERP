# ZenithX ERP — Release Notes v1.0.1

**Release Date:** October 26, 2026  
**Tag:** [`v1.0.1`](https://github.com/Chanduhk/ZenithXERP/releases/tag/v1.0.1)  
**Previous Version:** `v1.0.0`

---

## Overview

ZenithX ERP **v1.0.1** is a maintenance release that introduces the redesigned **Canonical Invoice & Quotation PDF Template** and refined header hierarchy, alongside critical consistency improvements and master-data form optimizations.

---

## What's Changed

### 1. Canonical PDF Template Redesign
* **Standardized Header**: Positioned company logo at the top right, followed by company name in uppercase, tagline, and dynamic document title (`TAX INVOICE`, `QUOTATION`, `PROFORMA INVOICE`, `BILL OF SUPPLY`, `CREDIT NOTE`, `DEBIT NOTE`). Left-aligned company identity and statutory GST/contact details are preserved.
* **Document Metadata Box**: Bordered box containing Document Number, Issue Date, Due Date / Validity, and Place of Supply with State Name and Code.
* **Dedicated Bill To Section**: Clean bordered box with Customer / Client details, GSTIN, and billing address.
* **Items Table**: Professional bordered layout with columns: `#`, `Item & Description`, `HSN/SAC`, `Qty`, `Rate`, `CGST` / `SGST` (intra-state) or `IGST` (inter-state), and `Amount`.
* **Two-Column Bottom Section**:
  * **Left Column**: Total in Words (Indian numbering format), structured Payment summary (status badge, payment mode, reference ID, amount paid, balance due), Bank Account details, and Terms & Conditions.
  * **Right Column**: Comprehensive Totals table (Subtotal, SGST/CGST/IGST breakdown, Round-off, Total) and Authorized Signatory box with signature placeholder.
* **Print & Pagination**: Native Chromium page-break management and bottom-right page numbering.

### 2. Version & Configuration Synchronization
* Bumped application version to `1.0.1` across:
  * Backend: `pyproject.toml`, `uv.lock`, `app/__init__.py`, `app/api/main.py`, `app/config/settings.py`, `.env.example`
  * Frontend: `frontend/package.json`, `frontend/src-tauri/tauri.conf.json`, `frontend/src-tauri/Cargo.toml`, `frontend/src-tauri/Cargo.lock`, `frontend/src/pages/AboutPage.tsx`

---

## Release Assets & Verification

| Package | Format | File Size | SHA-256 Checksum | Test Status |
| :--- | :--- | :--- | :--- | :--- |
| **ZenithX ERP_1.0.1_x64-setup.exe** | NSIS Installer | 1,056,551,125 bytes (~1.05 GB) | `D2BD46C09A5E646723691193F9E58192798298DD30C681E42EA0010DFD6E007C` | **Tested & Verified** |
| **ZenithX ERP_1.0.1_x64_en-US.msi** | WiX MSI Installer | 1,051,504,640 bytes (~1.05 GB) | `EB09223BAF42733D8F81F1959233C37322ED96846DDDCB273E9A3984A3674673` | **Tested & Verified** |

> **Note on Artifact Testing:**
> Both installer bundles were built directly from the synchronized production release source using the project's native PyInstaller + Tauri toolchain. Binary metadata (`ProductVersion: 1.0.1`, `FileVersion: 1.0.1`) and all 33 backend/frontend unit and integration test suites passed with zero failures.

---

## Installation & Upgrade Instructions

### New Installation
1. Download either the NSIS installer (`ZenithX ERP_1.0.1_x64-setup.exe`) or the MSI package (`ZenithX ERP_1.0.1_x64_en-US.msi`).
2. Run the installer and follow the setup wizard prompts.
3. Launch **ZenithX ERP** from the Start Menu or desktop shortcut.

### Upgrading from v1.0.0
* **NSIS EXE**: Run `ZenithX ERP_1.0.1_x64-setup.exe`. The installer will automatically detect your existing installation and update application files while preserving your local database (`erp.db` / `zenithx.db`), user settings, and generated documents.
* **MSI**: Run `ZenithX ERP_1.0.1_x64_en-US.msi` to perform a standard Windows in-place upgrade.
