"""
PDF Render Service

Provides headless Playwright rendering for canonical React documents.
Handles one-time render tokens to ensure secure access.
"""

import asyncio
import logging
import time
from typing import Dict, Any

import jwt
from playwright.async_api import async_playwright, Error as PlaywrightError

from app.config.app_config import AppConfig

logger = logging.getLogger(__name__)

class PDFRenderService:
    SHARE_TOKEN_EXPIRY_DAYS = 7

    def __init__(self):
        self.config = AppConfig.get_instance().settings
        self.secret = self.config.JWT_SECRET

    def create_render_token(self, document_type: str, document_id: str, company_id: str) -> str:
        """Create a short-lived (1 minute) one-time use token for rendering."""
        payload = {
            "type": "render_token",
            "doc_type": document_type,
            "doc_id": document_id,
            "company_id": company_id,
            "exp": int(time.time()) + 60,  # 60 seconds expiry
            "iat": int(time.time()),
        }
        return jwt.encode(payload, self.secret, algorithm="HS256")

    def validate_render_token(self, token: str) -> Dict[str, Any]:
        """Validate and decode a render token."""
        try:
            payload = jwt.decode(token, self.secret, algorithms=["HS256"])
            if payload.get("type") != "render_token":
                raise ValueError("Invalid token type")
            return payload
        except jwt.ExpiredSignatureError:
            raise ValueError("Render token has expired")
        except jwt.InvalidTokenError as e:
            raise ValueError(f"Invalid render token: {str(e)}")

    def create_share_token(self, document_type: str, document_id: str, company_id: str) -> str:
        """Create a long-lived share token for public document access."""
        payload = {
            "type": "share_token",
            "doc_type": document_type,
            "doc_id": document_id,
            "company_id": company_id,
            "exp": int(time.time()) + (self.SHARE_TOKEN_EXPIRY_DAYS * 86400),
            "iat": int(time.time()),
        }
        return jwt.encode(payload, self.secret, algorithm="HS256")

    def validate_share_token(self, token: str) -> Dict[str, Any]:
        """Validate and decode a share token."""
        try:
            payload = jwt.decode(token, self.secret, algorithms=["HS256"])
            if payload.get("type") != "share_token":
                raise ValueError("Invalid token type")
            return payload
        except jwt.ExpiredSignatureError:
            raise ValueError("This share link has expired")
        except jwt.InvalidTokenError:
            raise ValueError("This share link is invalid")


    async def generate_pdf(self, frontend_url: str) -> bytes:
        """
        Launches headless Chromium, navigates to the isolated print route,
        waits for the #pdf-render-ready signal, and captures the A4 PDF.
        """
        logger.info(f"Generating PDF via Playwright for URL: {frontend_url}")
        
        import os
        import sys
        if getattr(sys, 'frozen', False):
            bundled_browser_path = os.path.join(sys._MEIPASS, 'playwright_browsers')
            os.environ["PLAYWRIGHT_BROWSERS_PATH"] = bundled_browser_path
            logger.info(f"Running in frozen mode, setting PLAYWRIGHT_BROWSERS_PATH to {bundled_browser_path}")
        else:
            logger.info("Running in development mode, using default PLAYWRIGHT_BROWSERS_PATH")
            
        async with async_playwright() as p:
            browser = await p.chromium.launch(
                headless=True,
                args=["--disable-dev-shm-usage", "--no-sandbox"]
            )
            context = await browser.new_context(
                viewport={"width": 1200, "height": 800},
            )
            page = await context.new_page()

            try:
                # Navigate to the isolated print route
                await page.goto(frontend_url, wait_until="networkidle", timeout=30000)
                
                try:
                    await page.wait_for_selector("#pdf-render-ready", state="attached", timeout=15000)
                except Exception as e:
                    content = await page.content()
                    logger.error(f"Playwright timeout waiting for #pdf-render-ready. Page content: {content}")
                    raise PlaywrightError(f"Timeout waiting for #pdf-render-ready. Page content: {content}")
                
                # Small buffer to ensure browser paint is 100% complete
                await page.wait_for_timeout(500)
                
                # Generate A4 PDF natively
                pdf_bytes = await page.pdf(
                    format="A4",
                    print_background=True,
                    margin={"top": "0", "right": "0", "bottom": "0", "left": "0"}
                )
                
                return pdf_bytes

            except PlaywrightError as e:
                logger.error(f"Playwright render failed: {e}")
                raise RuntimeError(f"Failed to render PDF: {e}")
            finally:
                await browser.close()
