"""Interactive, per-user launcher for the supervised local ICT 3.0 panel."""

from __future__ import annotations

import ctypes
from ctypes import wintypes
from datetime import datetime, timezone
import hashlib
from http.client import HTTPConnection
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from urllib.parse import urlsplit


ROOT = Path(__file__).resolve().parents[1]
APP_URL = "http://127.0.0.1:8766/"
APP_TITLE = "app-ict3.0 · Mesa de análisis"
WINDOWS_TITLE = "ICT 3.0 — Abrir aplicación"


def log_event(folder: Path, event: str, **details) -> None:
    entry = {"time_utc": datetime.now(timezone.utc).isoformat(), "event": event, **details}
    try:
        folder.mkdir(parents=True, exist_ok=True)
        with (folder / "launcher.log").open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(entry, ensure_ascii=False) + "\n")
    except OSError:
        # The interactive diagnostic remains available if the log is unwritable.
        pass


def require_frontend() -> None:
    url = urlsplit(APP_URL)
    connection = HTTPConnection(url.netloc, timeout=3)
    try:
        connection.request("GET", url.path)
        response = connection.getresponse()
        valid = (
            response.status == 200 and response.headers.get_content_type() == "text/html"
            and f"<title>{APP_TITLE}</title>".encode() in response.read(65536)
        )
    finally:
        connection.close()
    if not valid:
        raise RuntimeError("El servidor respondió, pero no entregó el panel de ICT 3.0.")


def open_panel(open_backend, frontend, desktop) -> dict:
    result = open_backend()
    if not result.get("ok"):
        raise RuntimeError(result.get("error") or result.get("state") or
                           "El supervisor no confirmó el arranque de ICT 3.0.")
    frontend()
    desktop.show()
    return result


class Desktop:
    def __init__(self, folder: Path):
        self.folder = folder
        self.user32 = ctypes.WinDLL("user32", use_last_error=True)
        self.kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        self.shell32 = ctypes.WinDLL("shell32", use_last_error=True)
        self.ntdll = ctypes.WinDLL("ntdll")
        self.window_callback = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

        self.user32.EnumWindows.argtypes = [self.window_callback, wintypes.LPARAM]
        self.user32.GetWindowThreadProcessId.argtypes = [
            wintypes.HWND, ctypes.POINTER(wintypes.DWORD)
        ]
        self.user32.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
        self.user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
        self.user32.IsWindowVisible.argtypes = [wintypes.HWND]
        self.user32.IsZoomed.argtypes = [wintypes.HWND]
        self.user32.IsIconic.argtypes = [wintypes.HWND]
        self.user32.ShowWindowAsync.argtypes = [wintypes.HWND, ctypes.c_int]
        self.user32.BringWindowToTop.argtypes = [wintypes.HWND]
        self.user32.SetForegroundWindow.argtypes = [wintypes.HWND]
        self.user32.GetForegroundWindow.restype = wintypes.HWND
        self.user32.PostMessageW.argtypes = [
            wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM
        ]
        self.user32.FlashWindow.argtypes = [wintypes.HWND, wintypes.BOOL]
        self.user32.MessageBoxW.argtypes = [
            wintypes.HWND, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.UINT
        ]
        self.kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
        self.kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        self.kernel32.OpenProcess.restype = wintypes.HANDLE
        self.kernel32.QueryFullProcessImageNameW.argtypes = [
            wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD)
        ]
        self.kernel32.LocalFree.argtypes = [wintypes.HLOCAL]
        self.kernel32.LocalFree.restype = wintypes.HLOCAL
        self.kernel32.CreateMutexW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR]
        self.kernel32.CreateMutexW.restype = wintypes.HANDLE
        self.kernel32.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
        self.kernel32.WaitForSingleObject.restype = wintypes.DWORD
        self.kernel32.ReleaseMutex.argtypes = [wintypes.HANDLE]
        self.shell32.CommandLineToArgvW.argtypes = [wintypes.LPCWSTR, ctypes.POINTER(ctypes.c_int)]
        self.shell32.CommandLineToArgvW.restype = ctypes.POINTER(wintypes.LPWSTR)
        self.ntdll.NtQueryInformationProcess.argtypes = [
            wintypes.HANDLE, wintypes.ULONG, ctypes.c_void_p,
            wintypes.ULONG, ctypes.POINTER(wintypes.ULONG),
        ]
        self.ntdll.NtQueryInformationProcess.restype = wintypes.LONG

    def message(self, message: str, flags: int = 0x40) -> int:
        return self.user32.MessageBoxW(None, message, WINDOWS_TITLE, flags | 0x10000)

    def launch_mutex(self):
        name = f"Local\\ICT3_Desktop_{self.folder.name}"
        handle = self.kernel32.CreateMutexW(None, False, name)
        if not handle:
            raise ctypes.WinError(ctypes.get_last_error())
        wait = self.kernel32.WaitForSingleObject(handle, 0)
        if wait in (0, 0x80):  # WAIT_OBJECT_0, WAIT_ABANDONED
            return handle
        error = ctypes.get_last_error()
        self.kernel32.CloseHandle(handle)
        if wait == 0x102:  # WAIT_TIMEOUT: another click is processing.
            return None
        raise ctypes.WinError(error)

    def release_mutex(self, handle) -> None:
        self.kernel32.ReleaseMutex(handle)
        self.kernel32.CloseHandle(handle)

    def profile(self, executable_name: str) -> Path:
        return self.folder / executable_name.removesuffix(".exe")

    def argv(self, command: str) -> list[str]:
        count = ctypes.c_int()
        argv = self.shell32.CommandLineToArgvW(command, ctypes.byref(count))
        if not argv:
            raise ctypes.WinError(ctypes.get_last_error())
        try:
            return [argv[index] for index in range(count.value)]
        finally:
            self.kernel32.LocalFree(ctypes.cast(argv, wintypes.HLOCAL))

    def owns_browser_window(self, pid: int) -> bool:
        process = self.kernel32.OpenProcess(0x1000, False, pid)
        if not process:
            return False
        try:
            path = ctypes.create_unicode_buffer(32768)
            size = wintypes.DWORD(len(path))
            if not self.kernel32.QueryFullProcessImageNameW(process, 0, path, ctypes.byref(size)):
                return False
            executable = Path(path.value).name.lower()
            if executable not in {"msedge.exe", "chrome.exe"}:
                return False
            command = self.browser_command_line(process)
        finally:
            self.kernel32.CloseHandle(process)
        if not command:
            return False
        expected = f"--user-data-dir={self.profile(executable)}".casefold()
        return any(arg.casefold() == expected for arg in self.argv(command)[1:])

    def browser_command_line(self, process) -> str:
        class UnicodeString(ctypes.Structure):
            _fields_ = [("length", wintypes.USHORT), ("maximum_length", wintypes.USHORT),
                        ("buffer", ctypes.c_void_p)]

        # ProcessCommandLineInformation copies the string into our own buffer.
        # A failed query leaves the window unverified.
        info_class = 60
        query = self.ntdll.NtQueryInformationProcess
        size = wintypes.ULONG()
        query(process, info_class, None, 0, ctypes.byref(size))
        if not ctypes.sizeof(UnicodeString) < size.value <= 131072:
            return ""
        data = ctypes.create_string_buffer(size.value)
        if query(process, info_class, data, size.value, ctypes.byref(size)) != 0:
            return ""
        value = UnicodeString.from_buffer(data)
        base = ctypes.addressof(data)
        if not value.buffer or not base <= value.buffer <= base + len(data) - value.length:
            return ""
        return ctypes.wstring_at(value.buffer, value.length // ctypes.sizeof(ctypes.c_wchar))

    def window_title(self, window: int) -> str:
        text = ctypes.create_unicode_buffer(512)
        self.user32.GetWindowTextW(window, text, len(text))
        return text.value

    def find_window(self) -> tuple[int, int, bool] | None:
        candidates = []

        @self.window_callback
        def collect(window, _):
            if not self.user32.IsWindowVisible(window):
                return True
            text = ctypes.create_unicode_buffer(512)
            self.user32.GetClassNameW(window, text, len(text))
            if text.value != "Chrome_WidgetWin_1":
                return True
            title = self.window_title(window)
            loaded = title.startswith(APP_TITLE)
            if loaded or title.startswith("127.0.0.1"):
                pid = wintypes.DWORD()
                self.user32.GetWindowThreadProcessId(window, ctypes.byref(pid))
                if pid.value:
                    candidates.append((window, pid.value, loaded))
            return True

        if not self.user32.EnumWindows(collect, 0):
            raise ctypes.WinError(ctypes.get_last_error())
        if not candidates:
            return None
        browser_pids = {pid for pid in {item[1] for item in candidates}
                        if self.owns_browser_window(pid)}
        # EnumWindows is ordered from the uppermost window. Prefer a loaded panel.
        owned = [candidate for candidate in candidates if candidate[1] in browser_pids]
        return max(owned, key=lambda candidate: candidate[2], default=None)

    def activate(self, window: int, pid: int, loaded: bool) -> None:
        actual_pid = wintypes.DWORD()
        if not self.user32.GetWindowThreadProcessId(window, ctypes.byref(actual_pid)) or actual_pid.value != pid:
            raise RuntimeError("La ventana de ICT 3.0 se cerró mientras se preparaba la aplicación.")
        if self.user32.IsIconic(window):
            self.user32.ShowWindowAsync(window, 9)  # SW_RESTORE
        self.user32.ShowWindowAsync(window, 3)  # SW_MAXIMIZE
        self.user32.BringWindowToTop(window)
        self.user32.SetForegroundWindow(window)
        if not loaded:
            self.reload(window)
        deadline = time.monotonic() + 2
        while time.monotonic() < deadline:
            if self.user32.IsZoomed(window) and self.user32.GetForegroundWindow() == window:
                return
            time.sleep(0.1)
        self.user32.FlashWindow(window, True)
        log_event(self.folder, "WINDOW_ACTIVATION_LIMITED",
                  maximized=bool(self.user32.IsZoomed(window)),
                  foreground=self.user32.GetForegroundWindow() == window)
        self.message("La aplicación está abierta. Windows no confirmó el enfoque o la maximización. "
                     "Selecciona ICT 3.0 en la barra de tareas.", 0x30)

    def reload(self, window: int) -> None:
        # WM_APPCOMMAND / APPCOMMAND_BROWSER_REFRESH is scoped to the owned window.
        self.user32.PostMessageW(window, 0x0319, window, 3 << 16)
        for _ in range(30):
            if self.window_title(window).startswith(APP_TITLE):
                return
            time.sleep(0.1)
        # Some browser builds handle F5 in app mode even when they reject app commands.
        self.user32.PostMessageW(window, 0x0100, 0x74, 0x003F0001)
        self.user32.PostMessageW(window, 0x0101, 0x74, 0xC03F0001)
        for _ in range(30):
            if self.window_title(window).startswith(APP_TITLE):
                return
            time.sleep(0.1)
        raise RuntimeError("No se pudo recargar la ventana de ICT 3.0. Usa F5 en esa ventana.")

    @staticmethod
    def browser() -> Path:
        local = Path(os.environ["LOCALAPPDATA"])
        system_roots = [Path(os.environ[key]) for key in ("ProgramFiles(x86)", "ProgramFiles")
                        if key in os.environ]
        for directory in (*system_roots, local):
            for application in ("Microsoft/Edge/Application/msedge.exe",
                                "Google/Chrome/Application/chrome.exe"):
                candidate = directory / application
                if candidate.is_file():
                    return candidate
        raise RuntimeError("Instala Microsoft Edge o Google Chrome para abrir el panel "
                           "en su perfil dedicado.")

    def start_browser(self) -> None:
        browser = self.browser()
        profile = self.profile(browser.name.lower())
        options = [f"--user-data-dir={profile}", f"--app={APP_URL}", "--no-first-run",
                   "--start-maximized", "--disable-background-mode", "--disable-extensions",
                   "--disable-sync"]
        os.startfile(str(browser), "open", subprocess.list2cmdline(options), str(self.folder), 3)

    def show(self) -> None:
        existing = self.find_window()
        if existing:
            self.activate(*existing)
            return
        self.start_browser()
        deadline = time.monotonic() + 20
        while time.monotonic() < deadline:
            window = self.find_window()
            if window:
                self.activate(*window)
                return
            time.sleep(0.25)
        raise RuntimeError("El navegador no mostró la ventana de ICT 3.0. "
                           "Comprueba si Edge o Chrome solicitó completar su configuración.")


def main() -> int:
    digest = hashlib.sha256(os.path.normcase(str(ROOT)).encode()).hexdigest()[:16]
    folder = Path(os.environ["LOCALAPPDATA"]) / "ICT3" / digest
    desktop = Desktop(folder)
    try:
        mutex = desktop.launch_mutex()
    except OSError as exc:
        log_event(folder, "LAUNCH_MUTEX_FAILED", error=str(exc))
        desktop.message(f"No se pudo reservar el lanzador.\n\n{exc}", 0x10)
        return 1
    if mutex is None:
        return 0

    try:
        folder.mkdir(parents=True, exist_ok=True)
        sys.path.insert(0, str(ROOT))
        from server_lifecycle import _do

        def start_or_reuse():
            return _do("OPEN-APP")

        while True:
            try:
                result = open_panel(start_or_reuse, require_frontend, desktop)
                log_event(folder, "APP_OPENED", weekly_state=result.get("weekly_state"))
                health = result.get("health") or {}
                if health.get("mt5_connected") is False:
                    log_event(folder, "MT5_DISCONNECTED")
                    desktop.message("El panel está abierto. MT5 está desconectado y algunos datos "
                                    "pueden estar desactualizados.", 0x30)
                return 0
            except Exception as exc:
                # A retry calls the authenticated idempotent entry point again.
                detail = str(exc).splitlines()[0][:600] if str(exc) else type(exc).__name__
                log_event(folder, "APP_OPEN_FAILED", error=detail, error_type=type(exc).__name__)
                if desktop.message(f"{detail}\n\nComprueba el diagnóstico y elige Reintentar "
                                   f"para volver a verificar el servicio.\n\nRegistro: "
                                   f"{folder / 'launcher.log'}", 0x15) != 4:  # IDRETRY
                    return 1
    except Exception as exc:
        log_event(folder, "LAUNCH_SETUP_FAILED", error=str(exc))
        desktop.message(f"No se pudo preparar ICT 3.0.\n\n{exc}", 0x10)
        return 1
    finally:
        desktop.release_mutex(mutex)


if __name__ == "__main__":
    raise SystemExit(main())
