# ZenithX ERP — Quickstart Guide

Welcome to the ZenithX ERP development environment! This guide provides step-by-step instructions for setting up your local machine to build, test, and run the ZenithX ERP application.

## 📌 Application Stack Overview

ZenithX ERP is a modern desktop application built for Windows, utilizing the following architecture:
- **Frontend**: React, TypeScript, Vite
- **Desktop Shell**: Tauri, Rust
- **Backend**: FastAPI, Python
- **Database**: SQLite
- **Storage Location**: `%APPDATA%\ZenithXERP` (for local database, settings, and logs)

---

## ⚙️ Prerequisites

Before you begin, ensure you have the following installed on your Windows machine:

1. **Python (3.10+)**: Required for the FastAPI backend.
2. **Node.js (18+ recommended) & npm**: Required for the React frontend.
3. **Rust & Cargo**: Required for the Tauri desktop shell.
4. **Git**: For cloning the repository.
5. **C++ Build Tools**: Required by Rust/Tauri for Windows native compilation.

---

## 🚀 Setup Instructions

### 1. Clone the Repository
Open your terminal (PowerShell or Command Prompt) and clone the repository:
```bash
git clone <repository-url>
cd <repository-name>
```

### 2. Backend Setup (FastAPI)
The backend requires a Python virtual environment to manage dependencies securely.

```bash
# Ensure you are in the root directory of the project
python -m venv .venv

# Activate the virtual environment
.venv\Scripts\activate

# Install all required Python packages
pip install -r requirements.txt
```

### 3. Frontend & Desktop Setup (React + Tauri)
The frontend and desktop shell are managed together using npm and Tauri's CLI.

```bash
# Navigate to the frontend directory
cd frontend

# Install Node.js dependencies
npm install
```

---

## 🛠️ Running the Application

ZenithX ERP is launched using the Tauri development environment. When you start the application via Tauri, the following sequence occurs automatically:
1. Tauri starts the Vite development server for the React frontend.
2. Tauri spawns the FastAPI backend as a child process.
3. Tauri waits for the FastAPI health check to report readiness.
4. Tauri opens the native desktop window and loads the React UI.

### Start Development Mode
Ensure you are in the `frontend` directory, then run:

```bash
# Run this inside the /frontend directory
npm run tauri dev
```

*Note: The first time you run this command, Cargo will download and compile the Rust crates for the desktop shell, which may take a few minutes.*

---

## 🧪 Testing & Building

### Running Backend Tests
To run the Python backend tests, ensure your virtual environment is active and you are in the root directory:

```bash
# Make sure the virtual environment is activated
.venv\Scripts\activate

# Run Pytest
pytest
```

### Building the Frontend (Standalone)
If you need to verify the frontend builds correctly without launching the desktop app:

```bash
cd frontend
npm run build
```

---

## 📁 Project Structure (At a Glance)

- `/app` - FastAPI backend application (controllers, services, models).
- `/frontend` - React application (Vite) and UI components.
- `/frontend/src-tauri` - Tauri Rust application (desktop shell configuration).
- `/.venv` - Local Python virtual environment (ignored by git).
- `/tests` - Backend pytest suite.
- `%APPDATA%\ZenithXERP` - Where local production data (SQLite DB, logs, secrets) is saved during runtime.

---

## ❓ Troubleshooting

- **Tauri fails to build**: Ensure you have installed the "Desktop development with C++" workload via the Visual Studio Build Tools installer.
- **Python modules not found**: Verify that `.venv\Scripts\activate` has been run in your current terminal session before running backend scripts.
- **Port conflicts**: By default, the application may use specific ports (like 8000 for FastAPI or 5173 for Vite). Ensure these ports are free on your machine before running `npm run tauri dev`.
