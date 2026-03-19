"""Connect to an existing Chrome instance via CDP (Chrome DevTools Protocol)."""

from playwright.sync_api import sync_playwright, Playwright, Browser


class BrowserConnector:
    def __init__(self, cdp_port: int = 9222):
        self.cdp_url = f"http://localhost:{cdp_port}"
        self._pw: Playwright | None = None
        self._browser: Browser | None = None

    def connect(self) -> Browser:
        self._pw = sync_playwright().start()
        try:
            self._browser = self._pw.chromium.connect_over_cdp(self.cdp_url)
        except Exception as e:
            self._pw.stop()
            port = self.cdp_url.split(":")[-1]
            raise ConnectionError(
                f"Cannot connect to Chrome at {self.cdp_url}.\n"
                f"Run start_chrome.ps1 (or manually):\n"
                f'  chrome.exe --remote-debugging-port={port} '
                f'--user-data-dir="C:\\ChromeAutomation"'
            ) from e
        return self._browser

    def new_page(self):
        if not self._browser:
            raise RuntimeError("Not connected — call connect() first.")
        context = self._browser.contexts[0]
        return context.new_page()

    def close(self):
        """Disconnect from Chrome without closing the browser window."""
        try:
            self._browser = None  # do NOT call browser.close() — that kills Chrome
            if self._pw:
                self._pw.stop()
                self._pw = None
        except Exception:
            pass
