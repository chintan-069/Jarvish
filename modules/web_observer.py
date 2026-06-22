"""
Web Observer module for JARVIS.
Inspects pages, summarizes content, and detects layout/forms/login screens using Playwright.
"""
from typing import Dict, Any, List, Optional
from modules.browser_automation import browser
from core.logger import logger


class WebObserver:
    """WebObserver - performs layout analysis, form extraction, and login state identification."""

    def __init__(self):
        pass

    def _get_page(self, page=None):
        """Get the active page from parameter or global browser instance."""
        if page is not None:
            return page
        return browser._page

    def inspect_current_page(self, page=None) -> Dict[str, Any]:
        """Inspect the current page structure."""
        active_page = self._get_page(page)
        if not active_page:
            return {"error": "No active page"}
            
        try:
            return {
                "url": active_page.url,
                "title": active_page.title(),
                "text_summary": self.summarize_page(active_page),
                "forms": self.detect_forms(active_page),
                "buttons": self.detect_buttons(active_page),
                "navigation": self.detect_navigation_elements(active_page),
                "is_login_screen": self.identify_login_screens(active_page)
            }
        except Exception as e:
            logger.error(f"Inspect page failed: {e}")
            return {"error": str(e)}

    def summarize_page(self, page=None) -> str:
        """Summarize the active page content."""
        active_page = self._get_page(page)
        if not active_page:
            return "No active page loaded."
        try:
            js_script = """
            () => {
                const title = document.title;
                const h1s = Array.from(document.querySelectorAll('h1')).map(el => el.innerText.trim()).filter(Boolean);
                const h2s = Array.from(document.querySelectorAll('h2')).map(el => el.innerText.trim()).filter(Boolean);
                const bodyText = document.body.innerText || '';
                const snippet = bodyText.substring(0, 1000).replace(/\\s+/g, ' ');
                return { title, h1s, h2s, snippet };
            }
            """
            data = active_page.evaluate(js_script)
            summary = (
                f"Page Title: {data['title']}\n"
                f"URL: {active_page.url}\n"
                f"Headings (H1): {', '.join(data['h1s'][:5]) if data['h1s'] else 'None'}\n"
                f"Headings (H2): {', '.join(data['h2s'][:8]) if data['h2s'] else 'None'}\n"
                f"Text Content Snippet: {data['snippet']}..."
            )
            return summary
        except Exception as e:
            logger.error(f"Summarize page failed: {e}")
            return "Error generating page summary."

    def detect_forms(self, page=None) -> List[Dict[str, Any]]:
        """Detect form elements and fields."""
        active_page = self._get_page(page)
        if not active_page:
            return []
        try:
            js_script = """
            () => {
                const forms = [];
                const formElements = document.querySelectorAll('form');
                formElements.forEach((form, fIdx) => {
                    const inputs = [];
                    const fields = form.querySelectorAll('input, textarea, select');
                    fields.forEach((field, iIdx) => {
                        const type = field.getAttribute('type') || field.tagName.toLowerCase();
                        if (['submit', 'button', 'image', 'hidden'].includes(type)) return;
                        inputs.push({
                            tagName: field.tagName.toLowerCase(),
                            type: type,
                            name: field.getAttribute('name') || '',
                            id: field.id || '',
                            placeholder: field.placeholder || '',
                            selector: field.id ? `#${field.id}` : (field.name ? `input[name="${field.name}"]` : 'input')
                        });
                    });
                    
                    forms.push({
                        formIndex: fIdx,
                        id: form.id || '',
                        name: form.getAttribute('name') || '',
                        action: form.getAttribute('action') || '',
                        method: form.getAttribute('method') || 'post',
                        fields: inputs
                    });
                });
                return forms;
            }
            """
            return active_page.evaluate(js_script)
        except Exception as e:
            logger.error(f"Detect forms failed: {e}")
            return []

    def detect_buttons(self, page=None) -> List[Dict[str, Any]]:
        """Detect clickable buttons."""
        active_page = self._get_page(page)
        if not active_page:
            return []
        try:
            return browser.get_buttons()
        except Exception as e:
            logger.error(f"Detect buttons failed: {e}")
            return []

    def detect_navigation_elements(self, page=None) -> List[Dict[str, Any]]:
        """Detect navigation items, menus, and links."""
        active_page = self._get_page(page)
        if not active_page:
            return []
        try:
            js_script = """
            () => {
                const navs = [];
                const navEls = document.querySelectorAll('nav, header, [role="navigation"], .navigation, .menu, .sidebar');
                navEls.forEach((el, index) => {
                    const links = Array.from(el.querySelectorAll('a')).map(a => ({
                        text: a.innerText.trim(),
                        href: a.href || '',
                        selector: a.id ? `#${a.id}` : ''
                    })).filter(l => l.text);
                    
                    if (links.length > 0) {
                        navs.push({
                            navigationIndex: index,
                            id: el.id || '',
                            className: el.className || '',
                            tagName: el.tagName.toLowerCase(),
                            linksCount: links.length,
                            links: links.slice(0, 10)
                        });
                    }
                });
                return navs;
            }
            """
            return active_page.evaluate(js_script)
        except Exception as e:
            logger.error(f"Detect navigation failed: {e}")
            return []

    def identify_login_screens(self, page=None) -> bool:
        """Identify if the page is a login or signup page."""
        active_page = self._get_page(page)
        if not active_page:
            return False
        try:
            # Check inputs for password fields
            inputs = browser.get_inputs()
            has_password = any(inp.get('type') == 'password' for inp in inputs)
            
            # Check page headers or URL keywords
            url = active_page.url.lower()
            title = active_page.title().lower()
            text = self.summarize_page(active_page).lower()
            
            login_words = ["login", "signin", "sign-in", "log-in", "auth", "sign in", "log in", "credentials"]
            has_keyword = any(w in url or w in title or w in text for w in login_words)
            
            return has_password or (has_keyword and len(inputs) > 0)
        except Exception as e:
            logger.error(f"Identify login screen failed: {e}")
            return False


web_observer = WebObserver()
