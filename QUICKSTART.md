# ZenithX ERP — Quick Start

## 1. What ZenithX ERP is
ZenithX ERP is a commercial-grade, fully offline-capable desktop ERP application for SMEs, designed for comprehensive business management including billing, quotations, inventory, and automated backend-calculated GST reporting.

## 2. Architecture at a glance

```text
React + TypeScript (Presentation)
        ↓
Tauri (Desktop Shell)
        ↓
FastAPI (Business Logic / Source of Truth)
        ↓
Services / Repositories
        ↓
SQLite (Local Storage)
```

**PDF Rendering Workflow:**
```text
FastAPI
  ↓
Local Render Route
  ↓
Bundled Chromium (Headless)
  ↓
Canonical Document Template
  ↓
PDF
```

## 3. Prerequisites
To develop and build ZenithX ERP from source, you must have installed:
- Windows OS
- Python 3.10+
- Node.js & npm
- Rust & Cargo (for Tauri)
- `uv` (recommended for Python environment management)
- Git

## 4. Clone and install
```bash
git clone <repository-url>
cd <repository-name>
```

## 5. Backend setup
The backend requires a Python virtual environment and the Playwright Chromium browser downloaded for development:
```bash
uv venv
uv pip install -r requirements.txt
uv pip install playwright
uv run playwright install chromium
```

## 6. Frontend setup
```bash
cd frontend
npm install
cd ..
```

## 7. Development run
To run the full application in development mode (which automatically starts both the Vite dev server and the FastAPI backend sidecar):
```bash
cd frontend
npm run tauri dev
```

## 8. Test
To run the backend test suite:
```bash
uv run pytest
```

## 9. Build production application
To compile the React frontend, package the FastAPI backend via PyInstaller (including the local Chromium cache), and bundle the Tauri desktop application:
```bash
cd frontend
npm run build:all
```

## 10. Create installer
The previous step (`npm run build:all`) inherently executes `tauri build`. Upon successful completion, the MSI and NSIS installers are available in:
- `frontend/src-tauri/target/release/bundle/msi/ZenithX ERP_0.1.0_x64_en-US.msi`
- `frontend/src-tauri/target/release/bundle/nsis/ZenithX ERP_0.1.0_x64-setup.exe`

## 11. How the application works
- **Authentication**: Users log in securely to generate a localized JWT token.
- **Company Context**: Data is heavily isolated by the active company, established during setup.
- **Backend API**: The React frontend communicates strictly over HTTP with the FastAPI backend on a dynamically assigned internal port.
- **Database**: The SQLite database securely stores all persistent records (Customers, Invoices, Items).
- **Document Workflows**: Complex financial operations are orchestrated by FastAPI and strictly validated before persistence.

## 12. Core business workflows
- **Billing**: Customer → Quotation → Invoice → Payment
- **Purchasing**: Vendor → Vendor Bill → Inventory
- **Returns**: Invoice → Sales Return → Stock adjustment (or Vendor Bill → Vendor Return)
- **Master Data**: Product/Service → Billing/Quotation integration
- **Reports**: Driven completely by backend-generated business data points, ensuring client-agnostic accuracy.

## 13. Document workflow
1. **Preview**: Renders the canonical template inside the React application dynamically.
2. **PDF**: The backend instructs its bundled headless Chromium to invisibly load the canonical template, snapshot it as a PDF, and return the byte array to the user for download.
3. **Print**: Utilizes standard browser/system print dialogs directed at the canonical template.

## 14. Application data locations
Production application data is safely stored in the user's AppData directory:
- **Database**: `%APPDATA%\ZenithXERP\database\zenithx.db`
- **Logs**: `%APPDATA%\ZenithXERP\logs`

## 15. Troubleshooting
- **Backend Port Already in Use**: Ensure no zombie `backend.exe` or `python` processes are clinging to the dynamically assigned backend port (usually default 8000). Kill them via Task Manager if necessary.
- **Frontend Dependencies Missing**: Run `npm install` inside the `/frontend` directory.
- **Playwright Browser Missing (Dev)**: Ensure you have run `uv run playwright install chromium`. (This is only for development; production bundles Chromium automatically).
- **Tauri Build Prerequisites Missing**: Ensure the Visual Studio C++ Build Tools and Rust components are installed.

## 16. Important development rules
- **Keep financial/business logic in FastAPI**: The backend is the absolute source of truth.
- **Do not duplicate backend calculations in React**: Rely on the API models and totals returned by the server.
- **Preserve company isolation**: Ensure repositories and API endpoints rigorously enforce the active company ID.
- **Use backend APIs as source of truth**: Do not attempt to bypass the API to interact with the database directly from the frontend.
- **Do not commit secrets**: Ensure `.env` and configuration tokens remain out of version control.
- **Do not modify canonical document templates casually**: Any changes to `/print` views will directly impact PDF output fidelity.
- **Run tests/build after meaningful changes**: Always validate both tests (`pytest`) and packaging (`npm run build:all`) after structural modifications.
