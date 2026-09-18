# ZenithX ERP Functional Audit Report

> [!WARNING]
> **HISTORICAL DOCUMENT**: This audit report describes the legacy PySide6 (Qt) frontend architecture (Phase 0). The current application uses React, TypeScript, and Tauri for the frontend and desktop shell. This document is preserved for historical context only.

Date: 2026-07-05

## Validation Summary

| Check | Status | Evidence |
|---|---|---|
| Unit and integration tests | Passed | `137 passed, 1 warning` |
| Qt event-loop startup | Passed | Offscreen runs exited `0` |
| Startup route registration | Passed | `company_selection`, `company_wizard`, `main_workspace` registered |
| First-run navigation | Passed | Empty database routes to `company_wizard` |
| Registered view instantiation | Passed | `tests/integration/test_ui_recovery_smoke.py` |
| Registered visible button wiring | Passed for registered routes | Smoke test verifies clicked receivers/menus |
| Database persistence | Verified for scoped core flows | Finish, Skip, Profile edit, restart persistence verified |
| Scoped business workflow | Passed | First-run wizard -> dashboard -> settings/profile edit -> save -> shutdown |

## Screens

| Screen | Route/Access | Current Status |
|---|---|---|
| SplashView | Startup | Loads and advances to main shell |
| MainView | Startup shell | Loads and owns root `QStackedWidget` |
| CompanySelectionView | `company_selection` | Reachable; search/filter/sort/new/logout wired |
| CompanyWizardView | `company_wizard` and Settings/Profile | Reachable; next/back/cancel/finish/save draft/skip wired |
| MainWorkspaceView | `main_workspace` | Reachable; sidebar/header/status shell wired |
| DashboardView | Workspace module `dashboard` | Reachable; refresh/export wired, metrics are database-backed |
| CustomerListView | Workspace module `customers` | Reachable; list/search/delete/export buttons wired, create/edit are log-only |
| BillingModuleView | Workspace module `billing` | Reachable wrapper for invoice list/editor |
| InvoiceListView | Billing list | Reachable; delete wired, new wired by module wrapper, edit/print/pdf incomplete |
| InvoiceEditorView | Billing editor | Reachable; back/save/add-line-item wired, edit-load handler incomplete |
| BillingStageView | Not registered | UI exists but unreachable from current navigation |
| ReportView | Not registered | UI exists but unreachable; buttons not audited as working |
| PaymentDialog | Dialog-only | UI exists; not connected to invoice list workflow |
| PrintPreviewDialog | Dialog-only | UI exists; not connected to invoice list workflow |
| ConfirmationDialog | Dialog-only | Generic dialog buttons wired |
| AdvancedSearchDialog | Dialog-only | Generic dialog buttons wired |

## Buttons And Menus

| Area | Buttons/Menu Items | Status |
|---|---|---|
| Company Wizard/Profile | Cancel, Save Draft, Skip, Back, Next/Finish/Save Profile | Wired |
| Company Selection | Logout, Create New Company, Open Company | Wired |
| Company card menu | Edit Company, Backup, Export Data, Delete Company | Wired |
| Workspace Sidebar | Module buttons, collapse toggle | Wired |
| Header | Notifications, user menu Switch Company/Logout | Wired; Profile is not wired |
| Dashboard | Refresh, Export | Wired; export logs only |
| Customer List | New, Edit, Delete, Export CSV, row context menu | Wired; New/Edit/Export are log-only |
| Invoice List | New, Delete, row context menu Delete | Wired |
| Invoice List | Edit, Print, Export PDF, context Print, Record Payment | Incomplete/dead workflow |
| Invoice Editor | Back, Save, Add Line Item | Wired |
| Report View | Sales Register, Tax Summary, Export Excel | View unreachable; button wiring not implemented |
| Billing Stage View | Add Milestone, Edit, Generate Invoice | View unreachable; button wiring not implemented |
| Payment Dialog | Cancel, Record Payment | Dialog-local wiring exists |
| Print Preview Dialog | Close, Print | Dialog-local wiring exists |

## Navigation Routes

| Route/Module | Reachable | Notes |
|---|---:|---|
| `company_selection` | Yes | Registered during startup |
| `company_wizard` | Yes | Registered during startup; first-run target |
| `main_workspace` | Yes | Registered during startup |
| `dashboard` module | Yes | Registered inside workspace |
| `customers` module | Yes | Registered inside workspace |
| `billing` module | Yes | Registered inside workspace |
| `settings` module | Yes | Shared Company Wizard/Profile editor |
| Reports | No | `ReportView` exists but no route/module registration |
| Billing stages | No | `BillingStageView` exists but no route/module registration |
| Payment workflow | No | Dialog exists but invoice list does not open it |
| Print/PDF workflow | No | Services/dialog exist but list buttons do not execute workflow |

## Icons And Resources

| Resource Area | Status |
|---|---|
| QSS themes | Load from `app/ui/themes/light.qss` and `dark.qss` |
| Asset folders | `assets/` and `resources/` are currently empty |
| Buttons/icons | Mostly text/Unicode symbols; no external icon load failures observed |
| IconManager | Present but not broadly exercised by current UI |

## Services

| Service | Status |
|---|---|
| CompanyService | Implemented and tested |
| CompanyWizardService | Implemented for company creation/link/template/storage |
| BusinessTemplateService | Implemented for persisted template settings |
| CustomerService | Implemented at service level; UI create/edit incomplete |
| VendorService | Implemented at service level; no UI route |
| ProductService | Implemented at service level; no UI route |
| ServiceItemService | Implemented at service level; no UI route |
| QuotationService | Partially implemented and tested; no UI route |
| InvoiceService | Implemented for create/update/payment status; UI workflow incomplete |
| PaymentService | Implemented; dialog not integrated into invoice list |
| BillingStageService | Implemented; view not integrated |
| ReportService | Implemented; ReportView not integrated |
| PDFService | Implemented for invoice PDF; button workflow not integrated |
| InventoryService | Implemented and tested; no UI route |
| MRPService | Implemented and tested; no UI route |
| ProjectService/SiteService/TaskService/LaborService/CostingService/DocumentService | Implemented at service level; no registered UI route |
| AuditService | Implemented |
| DocumentStorageService | Implemented |
| CompanyBackupService | Placeholder; `__init__` has `pass`, backup/restore are simulated |
| GSTService | Implemented and used by invoice/PDF logic |
| DashboardService | Implemented for database-backed metrics |

## Repositories And Database

| Area | Status |
|---|---|
| Session architecture | Uses shared `DatabaseSession` and DI-provided scoped session |
| BaseRepository CRUD | Implemented |
| Domain repositories | Registered in DI and covered by service tests |
| SQLAlchemy warning | FK cycle exists between billing/project/quotation tables during `drop_all`; needs model-level cycle resolution |
| Direct service session usage | `ReportService` uses `DatabaseSession` directly for report queries |

## Fixed During This Recovery Pass

| Issue | Fix |
|---|---|
| Views rendered but did not bind ViewModels | Constructors now call `bind_viewmodel()` for registered pages |
| Missing base error API | Added `error_occurred`, `error_cleared`, `set_error`, `clear_error` to `BaseViewModel` |
| ViewModels expected missing state aliases | Added `company_changed` and `current_company_id` to `ApplicationStateManager` |
| Invoice list connected to wrong loading signal | Corrected to `loading_changed` |
| CustomerListViewModel used undefined logger | Added module logger |
| Company Selection Logout was dead | Wired to state logout |
| Company Wizard Save Draft was dead | Now writes `company_wizard_draft.json` |
| Header notification button was dead | Now opens an empty notifications menu |
| No UI recovery gate | Added `tests/integration/test_ui_recovery_smoke.py` |
| Wizard Finish hidden failure | Fixed storage path and route factory imports/logging |
| Wizard Skip missing | Added Skip with mandatory-name-only validation and incomplete-section metadata |
| Profile editing missing | Reused wizard as Settings -> Company Profile editor |
| Dashboard fake metrics | Replaced with `DashboardService` database metrics |
| Company card menu TODO | Wired edit/backup/export/delete actions |

## Remaining Recovery Checklist

1. Resolve SQLAlchemy FK cycle warning for projects/quotations/billing stages/invoices.
2. Remove startup `print()` diagnostics or route them through logging before release.
3. Customer, billing, reports, and print/payment workflows remain outside this scoped recovery request.
