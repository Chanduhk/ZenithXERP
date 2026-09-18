# ZenithX ERP

**Commercial-grade ERP desktop application for Indian SMEs.**

Built with React · TypeScript · Tauri · FastAPI · SQLite

---

## Current Status

**COMPLETED**
- Phase 1: Tauri Foundation
- Phase 2: Desktop ↔ FastAPI Runtime
- Phase 3: Desktop Data & Production Storage
- Phase 4: Desktop Integration + PDF/Print

**NEXT**
- Phase 5: Windows Packaging & Installer
- Phase 6: Full Production Validation & Release

---

## Architecture

                    ZenithX ERP
                         │
                ┌────────┴────────┐
                │                 │
             Tauri             React
          Desktop Shell       Frontend
                │                 │
                └────────┬────────┘
                         │
                    HTTP / API
                         │
                     FastAPI
                         │
              ┌──────────┴──────────┐
              │                     │
           Services             Repositories
              │                     │
              └──────────┬──────────┘
                         │
                     SQLAlchemy
                         │
                       SQLite
                         │
              %APPDATA%\ZenithXERP

### Layer Responsibilities

- **React/TypeScript**: Presentation, UI workflow, client state, API communication.
- **FastAPI/Python**: Business logic, financial calculations, GST calculations, validation, persistence orchestration, authoritative financial data.
- **Repository/SQLAlchemy**: Database persistence and access.
- **SQLite**: Persistent local ERP database.
- **Tauri/Rust**: Desktop shell, application lifecycle, FastAPI child-process lifecycle, desktop integration.

*Note: All financial calculations remain backend-authoritative. The React frontend is responsible for presentation, not authoritative calculations.*

### Canonical Document Architecture

The application uses a unified canonical document template approach for quotations and invoices:

ONE DOCUMENT DATA MODEL
          ↓
CANONICAL DOCUMENT TEMPLATE
          ↓
    ┌─────┼─────┐
    ↓     ↓     ↓
 Preview Print  PDF

The canonical document sections include:
1. DocumentHeader
2. CompanyCustomerSection
3. DocumentMeta
4. ItemsTable
5. TotalsSection
6. AmountInWords
7. PaymentSection
8. TermsSection
9. SignatureSection
10. DocumentFooter

Separate legacy quotation/invoice designs have been unified into this structure. The financial output for quotations and invoices includes the applicable: Subtotal, Taxable Amount, CGST, SGST, IGST, Total Tax, Round Off, and Grand Total.

---

## Quick Start / Setup

### Prerequisites

- Python 3.10+
- Node.js & npm
- Rust & Cargo (for Tauri)
- Windows

### Setup & Development

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd <repository-name>
   ```

2. **Backend Setup**
   ```bash
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   ```

3. **Run Backend (Standalone)**
   ```bash
   .venv\Scripts\python.exe main.py
   ```

4. **Frontend/Desktop Setup**
   ```bash
   cd frontend
   npm install
   ```

5. **Run the Application (Tauri Dev Flow)**
   ```bash
   npm run tauri dev
   ```

**Tauri Development Flow:**
1. Tauri starts Vite.
2. Tauri starts the FastAPI child process.
3. Tauri waits for FastAPI health readiness.
4. Tauri loads the React frontend.

**Backend Tests:**
```bash
pytest
```

**Frontend Build:**
```bash
npm run build
```

---

## Data & Storage

**Production Storage Location:**
`%APPDATA%\ZenithXERP`

The desktop application stores the following locally:
- **Database**: SQLite database file
- **Settings**: Local application settings
- **Logs**: Application logs

*Note: The JWT authentication secret/session persistence is generated and persisted securely by the application locally (it is not regenerated on every restart).*

---

## Modules & Features

- Dashboard
- Customers
- Vendors
- Products
- Services
- Quotations
- Invoices
- Sales Returns
- Vendor Bills
- Vendor Returns
- Inventory
- Payments
- Reports
  - Sales Register
  - Purchase Register
  - Returns
  - Stock
  - Payment Summary
  - GST Report (Taxable, CGST, SGST, IGST, Total GST)
  - Tax Summary
- Settings
- Company Setup
- PDF/Print
- Excel/CSV exports

*Note: Date formatting across the UI and reports is standardized to DD/MM/YYYY. GST values originate from backend-authoritative financial logic.*

---

## License

Proprietary — © Vinyas Technologies. All rights reserved.
