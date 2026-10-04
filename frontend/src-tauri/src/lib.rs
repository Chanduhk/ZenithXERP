use tauri::{Manager, RunEvent};
use std::process::{Command, Child};
use std::sync::Mutex;
use std::time::Duration;

struct BackendProcess(Mutex<Option<Child>>);

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    tauri::Builder::default()
        .setup(|app| {
            if cfg!(debug_assertions) {
                app.handle().plugin(
                    tauri_plugin_log::Builder::default()
                        .level(log::LevelFilter::Info)
                        .build(),
                )?;
            }

            let port = std::env::var("ZENITHX_BACKEND_PORT").unwrap_or_else(|_| "8000".to_string());
            let health_url = format!("http://127.0.0.1:{}/api/v1/health", port);
            
            // Step 1: Check if ZenithX is already running on this port
            let client = reqwest::blocking::Client::builder().timeout(Duration::from_millis(500)).build().unwrap_or_default();
            let mut is_already_running = false;
            
            if let Ok(res) = client.get(&health_url).send() {
                if res.status().is_success() {
                    println!("Detected existing ZenithX ERP backend on port {}. Reusing it.", port);
                    is_already_running = true;
                }
            }

            let mut child = if is_already_running {
                None
            } else if cfg!(debug_assertions) {
                // Dynamically locate the virtual environment from the frontend context
                let current_dir = std::env::current_dir()?;
                let mut python_path = None;
                let mut root_dir = None;

                // Search upwards for up to 3 levels to find `.venv`
                let mut search_dir = current_dir.clone();
                for _ in 0..3 {
                    let candidate_win = search_dir.join(".venv").join("Scripts").join("python.exe");
                    if candidate_win.exists() {
                        python_path = Some(candidate_win);
                        root_dir = Some(search_dir.clone());
                        break;
                    }
                    let candidate_unix = search_dir.join(".venv").join("bin").join("python");
                    if candidate_unix.exists() {
                        python_path = Some(candidate_unix);
                        root_dir = Some(search_dir.clone());
                        break;
                    }
                    if !search_dir.pop() {
                        break;
                    }
                }

                let python_path = python_path.ok_or("Could not find .venv/Scripts/python.exe. Make sure the virtual environment exists at the project root.")?;
                let root_dir = root_dir.unwrap();

                println!("Starting FastAPI using Python at {:?} on port {}", python_path, port);

                Some(Command::new(python_path)
                    .args(["-m", "uvicorn", "app.api.main:app", "--port", &port])
                    .current_dir(root_dir)
                    .spawn()
                    .map_err(|e| format!("Failed to spawn FastAPI backend process: {}", e))?)
            } else {
                let resource_path = app.path().resource_dir().map_err(|e| format!("Failed to get resource dir: {}", e))?.join("bin").join("backend.exe");
                println!("Starting FastAPI using bundled executable at {:?} on port {}", resource_path, port);
                Some(Command::new(resource_path)
                    .args(["--port", &port])
                    .spawn()
                    .map_err(|e| format!("Failed to spawn bundled FastAPI backend process: {}", e))?)
            };

            // Readiness check loop
            let client = reqwest::blocking::Client::new();
            let mut ready = false;
            let check_health_url = format!("http://127.0.0.1:{}/api/v1/health", port);
            println!("Waiting for FastAPI backend readiness on {}...", check_health_url);
            for i in 0..600 {
                // Check if the backend process exited prematurely
                if let Some(ref mut c) = child {
                    match c.try_wait() {
                        Ok(Some(status)) => {
                            println!("FastAPI backend process exited unexpectedly with status: {}", status);
                            return Err(format!("FastAPI backend process exited unexpectedly during startup: {}", status).into());
                        }
                        Err(e) => {
                            println!("Error attempting to wait for FastAPI backend: {}", e);
                        }
                        _ => {}
                    }
                }

                if let Ok(res) = client.get(&check_health_url).send() {
                    if res.status().is_success() {
                        ready = true;
                        println!("FastAPI backend became ready after {} ms", i * 200);
                        break;
                    }
                }
                std::thread::sleep(Duration::from_millis(200));
            }

            if !ready {
                println!("FastAPI failed to become ready within 120 seconds. Cleaning up process...");
                if let Some(mut c) = child {
                    let _ = c.kill();
                    let _ = c.wait();
                }
                return Err("FastAPI backend failed to become ready within 120 seconds. Check terminal for backend errors.".into());
            }

            println!("FastAPI backend is ready!");
            // Store the child process handle in Tauri's managed state
            app.manage(BackendProcess(Mutex::new(child)));
            Ok(())
        })
        .build(tauri::generate_context!())
        .expect("error while building tauri application")
        .run(|app_handle, event| {
            if let RunEvent::ExitRequested { .. } | RunEvent::Exit = event {
                // Ensure we only try to lock and kill if we are managing the process
                let state = app_handle.try_state::<BackendProcess>();
                if let Some(state) = state {
                    if let Ok(mut child_lock) = state.0.lock() {
                        if let Some(mut child) = child_lock.take() {
                            println!("Tauri is closing, killing exact owned FastAPI child process...");
                            let _ = child.kill();
                            let _ = child.wait();
                        }
                    }
                }
            }
        });
}
