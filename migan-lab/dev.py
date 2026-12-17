"""Run Uvicorn reload + Vite HMR; stop both process groups on Ctrl+C."""
import argparse
import os
from pathlib import Path
import shutil
import signal
import socket
import subprocess
import sys
import time
import threading

ROOT = Path(__file__).resolve().parent


def available(port):
    with socket.socket() as sock:
        if os.name == "nt":
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        try:
            sock.bind(("127.0.0.1", port))
        except OSError as exc:
            raise RuntimeError(f"Port {port} dang duoc dung. Dung server cu hoac doi port.") from exc


def signal_console(pid):
    """Send Ctrl+C inside a child's private, hidden Windows console only."""
    import ctypes
    kernel = ctypes.windll.kernel32
    kernel.FreeConsole()
    if not kernel.AttachConsole(pid):
        return 1
    kernel.SetConsoleCtrlHandler(None, True)
    if not kernel.GenerateConsoleCtrlEvent(signal.CTRL_C_EVENT, 0):
        return 1
    time.sleep(.2)
    return 0


def stop(process):
    if process.poll() is not None:
        return
    try:
        if os.name == "nt":
            subprocess.run([sys.executable, str(ROOT / "dev.py"), "--signal-console", str(process.pid)],
                           creationflags=subprocess.CREATE_NO_WINDOW, stdin=subprocess.DEVNULL,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=3)
        else:
            os.killpg(process.pid, signal.SIGTERM)
        process.wait(timeout=10)
    except (OSError, subprocess.TimeoutExpired):
        if os.name == "nt":
            subprocess.run(["taskkill", "/PID", str(process.pid), "/T", "/F"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        else:
            os.killpg(process.pid, signal.SIGKILL)
        process.wait()


def pump(name, process):
    for line in process.stdout:
        print(f"[{name}] {line}", end="", flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8080)
    parser.add_argument("--frontend-port", type=int, default=5173)
    parser.add_argument("--backend-only", action="store_true")
    parser.add_argument("--no-reload", action="store_true")
    parser.add_argument("--signal-console", type=int, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.signal_console:
        return signal_console(args.signal_console)
    children = []
    try:
        available(args.port)
        commands = [("backend", [sys.executable, "-m", "uvicorn", "backend.app:app", "--host", "127.0.0.1", "--port", str(args.port)])]
        if not args.no_reload:
            commands[0][1].extend(["--reload", "--reload-dir", str(ROOT / "backend")])
        if not args.backend_only:
            available(args.frontend_port)
            node = shutil.which("node")
            vite = ROOT / "frontend/node_modules/vite/bin/vite.js"
            if not node or not vite.is_file():
                raise RuntimeError("Can Node.js va frontend dependencies. Chay: cd frontend; npm install")
            commands.append(("frontend", [node, str(vite), "--host", "127.0.0.1", "--port", str(args.frontend_port), "--strictPort"]))
        env = {**os.environ, "API_PROXY_TARGET": f"http://127.0.0.1:{args.port}", "PYTHONUNBUFFERED": "1", "PYTHONUTF8": "1"}
        print(f"Backend Uvicorn: http://127.0.0.1:{args.port} /docs", flush=True)
        if not args.backend_only:
            print(f"Frontend React/Vite: http://127.0.0.1:{args.frontend_port} (HMR)", flush=True)
        print("Ctrl+C dung ca hai server.", flush=True)
        for name, command in commands:
            if os.name == "nt":
                # Uvicorn's Windows reloader broadcasts CTRL_C_EVENT inside
                # its console. A process group alone does not isolate it.
                startup = subprocess.STARTUPINFO()
                startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
                startup.wShowWindow = subprocess.SW_HIDE
                options = dict(creationflags=subprocess.CREATE_NEW_CONSOLE, startupinfo=startup,
                               stdin=subprocess.DEVNULL)
            else:
                options = {"start_new_session": True}
            process = subprocess.Popen(command, cwd=ROOT / "frontend" if name == "frontend" else ROOT, env=env,
                                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                       encoding="utf-8", errors="replace", bufsize=1, **options)
            children.append((name, process))
            threading.Thread(target=pump, args=(name, process), daemon=True).start()
        while True:
            for name, process in children:
                if process.poll() is not None:
                    print(f"{name} da dung (exit={process.returncode}).", flush=True)
                    return process.returncode or 1
            time.sleep(.25)
    except KeyboardInterrupt:
        print("\nDang dung dev servers...", flush=True)
        return 0
    except (RuntimeError, OSError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    finally:
        for _, process in reversed(children):
            stop(process)


if __name__ == "__main__":
    raise SystemExit(main())
