"""
Browser automation via Playwright — login, fill forms, click, upload files.
"""
import time
from typing import Optional, Dict, Any, List
from pathlib import Path

from core.config import config
from core.logger import logger


class BrowserAutomation:
    """Control a real browser for web tasks (login, forms, uploads)."""

    def __init__(self):
        self._playwright = None
        self._browser = None
        self._context = None
        self._page = None
        self._headless = config.get('browser.headless', False)

    def _ensure_browser(self):
        if self._page:
            return True
        try:
            from playwright.sync_api import sync_playwright
            self._playwright = sync_playwright().start()
            self._browser = self._playwright.chromium.launch(headless=self._headless)
            self._context = self._browser.new_context()
            self._page = self._context.new_page()
            logger.info("Playwright browser started")
            return True
        except ImportError:
            logger.error("Playwright not installed. Run: pip install playwright && playwright install chromium")
            return False
        except Exception as e:
            logger.error(f"Browser start failed: {e}")
            return False

    def navigate(self, url: str) -> Dict[str, Any]:
        if not self._ensure_browser():
            return {'success': False, 'error': 'Browser not available'}
        try:
            if not url.startswith('http'):
                url = 'https://' + url
            self._page.goto(url, wait_until='domcontentloaded', timeout=30000)
            time.sleep(1)
            return {'success': True, 'url': self._page.url, 'title': self._page.title()}
        except Exception as e:
            logger.error(f"Navigate failed: {e}")
            return {'success': False, 'error': str(e)}

    def login(
        self,
        url: str,
        username: str,
        password: str,
        username_selector: str = 'input[type="email"], input[type="text"], input[name="username"], input[name="email"], #username, #email',
        password_selector: str = 'input[type="password"], input[name="password"], #password',
        submit_selector: str = 'button[type="submit"], input[type="submit"], button:has-text("Log in"), button:has-text("Login"), button:has-text("Sign in")',
    ) -> Dict[str, Any]:
        """Navigate to URL and log in with credentials."""
        nav = self.navigate(url)
        if not nav.get('success'):
            return nav

        try:
            time.sleep(1.5)
            # Try each comma-separated selector
            user_filled = self._fill_first_match(username_selector, username)
            if not user_filled:
                return {'success': False, 'error': 'Could not find username field'}

            pass_filled = self._fill_first_match(password_selector, password)
            if not pass_filled:
                return {'success': False, 'error': 'Could not find password field'}

            clicked = self._click_first_match(submit_selector)
            if not clicked:
                self._page.keyboard.press('Enter')

            time.sleep(2)
            return {
                'success': True,
                'url': self._page.url,
                'title': self._page.title(),
                'logged_in': True,
            }
        except Exception as e:
            logger.error(f"Login failed: {e}")
            return {'success': False, 'error': str(e)}

    def fill(self, selector: str, text: str) -> Dict[str, Any]:
        if not self._ensure_browser():
            return {'success': False, 'error': 'Browser not available'}
        try:
            ok = self._fill_first_match(selector, text)
            return {'success': ok, 'selector': selector}
        except Exception as e:
            return {'success': False, 'error': str(e)}

    def click(self, selector: str) -> Dict[str, Any]:
        if not self._ensure_browser():
            return {'success': False, 'error': 'Browser not available'}
        try:
            ok = self._click_first_match(selector)
            return {'success': ok, 'selector': selector}
        except Exception as e:
            return {'success': False, 'error': str(e)}

    def upload_file(self, selector: str, file_path: str) -> Dict[str, Any]:
        if not self._ensure_browser():
            return {'success': False, 'error': 'Browser not available'}
        path = Path(file_path).expanduser().resolve()
        if not path.exists():
            return {'success': False, 'error': f'File not found: {path}'}
        try:
            for sel in selector.split(','):
                sel = sel.strip()
                try:
                    self._page.set_input_files(sel, str(path))
                    return {'success': True, 'file': str(path)}
                except Exception:
                    continue
            return {'success': False, 'error': 'Could not find file input'}
        except Exception as e:
            return {'success': False, 'error': str(e)}

    def _fill_first_match(self, selectors: str, text: str) -> bool:
        for sel in selectors.split(','):
            sel = sel.strip()
            try:
                el = self._page.query_selector(sel)
                if el:
                    el.fill(text)
                    return True
            except Exception:
                continue
        return False

    def _click_first_match(self, selectors: str) -> bool:
        for sel in selectors.split(','):
            sel = sel.strip()
            try:
                el = self._page.query_selector(sel)
                if el:
                    el.click()
                    return True
            except Exception:
                continue
        return False

    def get_page_text(self) -> str:
        """Get the text content of the body of the current page."""
        if not self._page:
            return "No page loaded"
        try:
            return self._page.evaluate("() => document.body.innerText")
        except Exception as e:
            logger.error(f"Failed to get page text: {e}")
            return ""

    def get_buttons(self) -> List[Dict[str, Any]]:
        """Get list of buttons visible on the page."""
        if not self._page:
            return []
        try:
            js_script = """
            () => {
                const buttons = [];
                const els = document.querySelectorAll('button, input[type="button"], input[type="submit"], [role="button"], a.btn, a.button');
                els.forEach((el, index) => {
                    const rect = el.getBoundingClientRect();
                    if (rect.width > 0 && rect.height > 0) {
                        buttons.push({
                            index: index,
                            text: el.innerText || el.value || el.ariaLabel || el.placeholder || '',
                            id: el.id || '',
                            className: el.className || '',
                            tagName: el.tagName.toLowerCase(),
                            rect: {x: rect.x, y: rect.y, width: rect.width, height: rect.height},
                            selector: el.id ? `#${el.id}` : el.tagName.toLowerCase() + (el.name ? `[name="${el.name}"]` : '')
                        });
                    }
                });
                return buttons;
            }
            """
            return self._page.evaluate(js_script)
        except Exception as e:
            logger.error(f"Failed to get buttons: {e}")
            return []

    def get_links(self) -> List[Dict[str, Any]]:
        """Get list of links on the page."""
        if not self._page:
            return []
        try:
            js_script = """
            () => {
                const links = [];
                const els = document.querySelectorAll('a[href]');
                els.forEach((el, index) => {
                    const rect = el.getBoundingClientRect();
                    if (rect.width > 0 && rect.height > 0) {
                        links.push({
                            index: index,
                            text: el.innerText || el.ariaLabel || '',
                            href: el.href || '',
                            rect: {x: rect.x, y: rect.y, width: rect.width, height: rect.height},
                            selector: el.id ? `#${el.id}` : `a[href="${el.getAttribute('href')}"]`
                        });
                    }
                });
                return links;
            }
            """
            return self._page.evaluate(js_script)
        except Exception as e:
            logger.error(f"Failed to get links: {e}")
            return []

    def get_forms(self) -> List[Dict[str, Any]]:
        """Get list of forms on the page."""
        if not self._page:
            return []
        try:
            js_script = """
            () => {
                const forms = [];
                const els = document.querySelectorAll('form');
                els.forEach((el, index) => {
                    forms.push({
                        index: index,
                        id: el.id || '',
                        name: el.getAttribute('name') || '',
                        action: el.getAttribute('action') || '',
                        method: el.getAttribute('method') || 'get'
                    });
                });
                return forms;
            }
            """
            return self._page.evaluate(js_script)
        except Exception as e:
            logger.error(f"Failed to get forms: {e}")
            return []

    def get_inputs(self) -> List[Dict[str, Any]]:
        """Get list of inputs (text fields, password fields, select boxes, textareas)."""
        if not self._page:
            return []
        try:
            js_script = """
            () => {
                const inputs = [];
                const els = document.querySelectorAll('input, textarea, select');
                els.forEach((el, index) => {
                    const rect = el.getBoundingClientRect();
                    const type = el.getAttribute('type') || el.tagName.toLowerCase();
                    if (['button', 'submit', 'image', 'hidden'].includes(type)) return;
                    
                    if (rect.width > 0 && rect.height > 0) {
                        inputs.push({
                            index: index,
                            tagName: el.tagName.toLowerCase(),
                            type: type,
                            name: el.getAttribute('name') || '',
                            id: el.id || '',
                            placeholder: el.placeholder || '',
                            value: el.value || '',
                            rect: {x: rect.x, y: rect.y, width: rect.width, height: rect.height},
                            selector: el.id ? `#${el.id}` : (el.name ? `${el.tagName.toLowerCase()}[name="${el.name}"]` : `${el.tagName.toLowerCase()}`)
                        });
                    }
                });
                return inputs;
            }
            """
            return self._page.evaluate(js_script)
        except Exception as e:
            logger.error(f"Failed to get inputs: {e}")
            return []

    def take_browser_screenshot(self, path: Optional[str] = None) -> str:
        """Capture a screenshot of the Playwright browser page."""
        if not self._ensure_browser():
            raise Exception("Browser could not be initialized")
        try:
            if path is None:
                screenshots_dir = Path("data/screenshots")
                screenshots_dir.mkdir(parents=True, exist_ok=True)
                path = str(screenshots_dir / f"browser_{int(time.time())}.png")

            path = str(Path(path).expanduser().resolve())
            self._page.screenshot(path=path)
            logger.info(f"Browser screenshot saved to {path}")
            return path
        except Exception as e:
            logger.error(f"Failed to take browser screenshot: {e}")
            raise

    def close(self):
        try:
            if self._browser:
                self._browser.close()
            if self._playwright:
                self._playwright.stop()
        except Exception:
            pass
        self._page = None
        self._browser = None
        self._playwright = None


browser = BrowserAutomation()
