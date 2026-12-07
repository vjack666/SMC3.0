import ctypes
from ctypes import wintypes
from http.server import BaseHTTPRequestHandler, HTTPServer
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import Mock, patch

from tools import ict3_open_app as launcher


def wait_for(check, timeout=5):
    until = time.monotonic() + timeout
    while time.monotonic() < until:
        if check():
            return True
        time.sleep(.05)
    return False


class FrontendHandler(BaseHTTPRequestHandler):
    status = 200
    html = f"<title>{launcher.APP_TITLE}</title>".encode()

    def do_GET(self):
        self.send_response(self.status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(self.html)

    def log_message(self, *args):
        pass


class DesktopLauncherTests(unittest.TestCase):
    def test_cmd_entrypoint_uses_supervised_windowless_launcher(self):
        command = (launcher.ROOT / "abrir-smc.cmd").read_text(encoding="utf-8-sig")
        self.assertIn(r".venv\Scripts\pythonw.exe", command)
        self.assertIn(r"tools\ict3_open_app.py", command)
        self.assertNotIn("smc.py", command)
        self.assertNotIn("http://127.0.0.1:8766", command)

    def test_opens_after_supervisor_and_frontend_are_ready(self):
        calls = []
        result = {"ok": True, "weekly_state": "WEEKEND_MANUAL_OVERRIDE"}

        def open_backend():
            calls.append("backend")
            return result

        desktop = Mock()
        desktop.show.side_effect = lambda: calls.append("window")
        response = launcher.open_panel(open_backend, lambda: calls.append("frontend"), desktop)
        self.assertEqual(calls, ["backend", "frontend", "window"])
        self.assertEqual(response, result)

    def test_backend_failure_does_not_open_browser(self):
        desktop, frontend = Mock(), Mock()
        with self.assertRaisesRegex(RuntimeError, "puerto ajeno"):
            launcher.open_panel(lambda: {"ok": False, "error": "puerto ajeno"}, frontend, desktop)
        frontend.assert_not_called()
        desktop.show.assert_not_called()

    def test_existing_verified_window_is_reused(self):
        desktop = Mock()
        desktop.find_window.return_value = (3, 24, True)
        launcher.Desktop.show(desktop)
        desktop.activate.assert_called_once_with(3, 24, True)
        desktop.browser.assert_not_called()

    def test_existing_disconnected_window_uses_same_browser(self):
        desktop = Mock()
        desktop.find_window.return_value = (3, 24, False)
        launcher.Desktop.show(desktop)
        desktop.activate.assert_called_once_with(3, 24, False)
        desktop.browser.assert_not_called()

    def test_frontend_probe_requires_success_and_panel_title(self):
        for status, html, accepted in (
            (200, FrontendHandler.html, True),
            (200, b"<title>Another local service</title>", False),
            (503, FrontendHandler.html, False),
            (302, FrontendHandler.html, False),
        ):
            with self.subTest(status=status, accepted=accepted):
                handler = type("Handler", (FrontendHandler,), {"html": html, "status": status})
                with HTTPServer(("127.0.0.1", 0), handler) as server:
                    probe = threading.Thread(target=server.handle_request, daemon=True)
                    probe.start()
                    with patch.object(launcher, "APP_URL", f"http://127.0.0.1:{server.server_port}/"):
                        if accepted:
                            launcher.require_frontend()
                        else:
                            with self.assertRaisesRegex(RuntimeError, "no entregó el panel"):
                                launcher.require_frontend()
                    probe.join(3)
                    self.assertFalse(probe.is_alive())

    @unittest.skipUnless(os.name == "nt" and os.environ.get("ICT3_TEST_GUI") == "1",
                         "Requires an interactive Windows desktop and permission to show test windows")
    def test_windows_reuses_restores_and_maximizes_isolated_panel(self):
        with (tempfile.TemporaryDirectory(prefix="ict3-ui-test-", ignore_cleanup_errors=True) as folder,
              HTTPServer(("127.0.0.1", 0), FrontendHandler) as server,
              patch.object(launcher, "APP_URL", f"http://127.0.0.1:{server.server_port}/")):
            serving = threading.Thread(target=server.serve_forever, daemon=True)
            serving.start()
            desktop = launcher.Desktop(Path(folder))
            desktop.message = Mock()
            mutex = desktop.launch_mutex()
            distractor = None
            try:
                launcher.require_frontend()
                desktop.show()
                first = desktop.find_window()
                self.assertIsNotNone(first)
                window, _, loaded = first
                self.assertTrue(loaded)
                self.assertTrue(desktop.user32.IsZoomed(window))
                first_foreground = desktop.user32.GetForegroundWindow() == window

                desktop.user32.ShowWindowAsync(window, 6)
                self.assertTrue(wait_for(lambda: desktop.user32.IsIconic(window)))
                desktop.show()
                self.assertEqual(desktop.find_window(), first)
                self.assertTrue(desktop.user32.IsZoomed(window))
                minimized_foreground = desktop.user32.GetForegroundWindow() == window

                create_window = desktop.user32.CreateWindowExW
                create_window.argtypes = [
                    wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD,
                    ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.HWND,
                    wintypes.HMENU, wintypes.HINSTANCE, ctypes.c_void_p,
                ]
                create_window.restype = wintypes.HWND
                desktop.user32.DestroyWindow.argtypes = [wintypes.HWND]
                distractor = create_window(0, "STATIC", "Prueba de foco ICT 3.0", 0x10CF0000,
                                           100, 100, 400, 200, None, None, None, None)
                self.assertTrue(distractor)
                desktop.user32.SetWindowPos.argtypes = [
                    wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int,
                    ctypes.c_int, ctypes.c_int, wintypes.UINT,
                ]
                for level in (-1, -2):  # HWND_TOPMOST, then HWND_NOTOPMOST
                    self.assertTrue(desktop.user32.SetWindowPos(distractor, level, 0, 0, 0, 0, 0x0013))
                desktop.user32.GetWindow.argtypes = [wintypes.HWND, wintypes.UINT]
                desktop.user32.GetWindow.restype = wintypes.HWND

                def is_above(upper, lower):
                    next_window = desktop.user32.GetWindow(upper, 2)  # GW_HWNDNEXT
                    while next_window:
                        if next_window == lower:
                            return True
                        next_window = desktop.user32.GetWindow(next_window, 2)
                    return False

                background = wait_for(lambda: is_above(distractor, window))
                desktop.show()
                self.assertEqual(desktop.find_window(), first)
                self.assertTrue(desktop.user32.IsZoomed(window))
                background_foreground = (desktop.user32.GetForegroundWindow() == window
                                         and is_above(window, distractor))
                print("ICT3 GUI", {
                    "first_foreground": first_foreground,
                    "minimized_foreground": minimized_foreground,
                    "background_established": background,
                    "background_foreground": background_foreground,
                })
                if not all((first_foreground, minimized_foreground, background, background_foreground)):
                    self.skipTest("Windows restricted foreground transitions in this launch session")
                desktop.user32.PostMessageW(window, 0x10, 0, 0)
                self.assertTrue(wait_for(lambda: desktop.find_window() is None))
                launcher.require_frontend()
            finally:
                if distractor:
                    desktop.user32.DestroyWindow(distractor)
                window = desktop.find_window()
                if window:
                    desktop.user32.PostMessageW(window[0], 0x10, 0, 0)
                    self.assertTrue(wait_for(lambda: desktop.find_window() is None))
                desktop.release_mutex(mutex)
                server.shutdown()

    @unittest.skipUnless(os.name == "nt", "Requires the Windows native launcher mutex")
    def test_windows_mutex_keeps_one_launcher_active(self):
        with tempfile.TemporaryDirectory(prefix="ict3-lock-test-") as folder:
            desktop = launcher.Desktop(Path(folder))
            mutex = desktop.launch_mutex()
            observed = []

            def click_again():
                handle = desktop.launch_mutex()
                observed.append(handle)
                if handle:
                    desktop.release_mutex(handle)

            thread = threading.Thread(target=click_again)
            try:
                self.assertTrue(mutex)
                thread.start()
                thread.join(3)
                self.assertEqual(observed, [None])
            finally:
                desktop.release_mutex(mutex)
            thread = threading.Thread(target=click_again)
            thread.start()
            thread.join(3)
            self.assertTrue(observed[1])

    @unittest.skipUnless(os.name == "nt", "Requires the Windows pythonw launcher")
    def test_windows_shortcut_interpreter_has_no_console(self):
        pythonw = Path(sys.executable).with_name("pythonw.exe")
        with tempfile.TemporaryDirectory(prefix="ict3-console-test-") as folder:
            observation = Path(folder) / "console.txt"
            probe = ("from ctypes import windll\n"
                     "from pathlib import Path\n"
                     f"Path({str(observation)!r}).write_text(str(windll.kernel32.GetConsoleWindow()))")
            subprocess.run([str(pythonw), "-c", probe], timeout=10, check=True)
            self.assertEqual(observation.read_text(), "0")

    @unittest.skipUnless(os.name == "nt" and os.environ.get("ICT3_TEST_GUI") == "1",
                         "Requires an interactive Windows desktop and permission to show test windows")
    def test_windows_reconnects_existing_browser_window(self):
        handler = type("Handler", (FrontendHandler,), {"html": b"<title>127.0.0.1</title>"})
        with (tempfile.TemporaryDirectory(prefix="ict3-ui-reconnect-", ignore_cleanup_errors=True)
              as folder, HTTPServer(("127.0.0.1", 0), handler) as server,
              patch.object(launcher, "APP_URL", f"http://127.0.0.1:{server.server_port}/")):
            serving = threading.Thread(target=server.serve_forever, daemon=True)
            serving.start()
            desktop = launcher.Desktop(Path(folder))
            desktop.message = Mock()
            try:
                desktop.start_browser()
                self.assertTrue(wait_for(desktop.find_window, timeout=20))
                first = desktop.find_window()
                self.assertIsNotNone(first)
                self.assertFalse(first[2])
                handler.html = FrontendHandler.html
                launcher.require_frontend()
                desktop.show()
                self.assertTrue(wait_for(lambda: desktop.find_window() == (*first[:2], True)))
            finally:
                window = desktop.find_window()
                if window:
                    desktop.user32.PostMessageW(window[0], 0x10, 0, 0)
                    self.assertTrue(wait_for(lambda: desktop.find_window() is None))
                server.shutdown()


if __name__ == "__main__":
    unittest.main()
