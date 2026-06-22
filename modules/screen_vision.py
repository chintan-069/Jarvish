"""
Screen Vision module for JARVIS.
Handles screenshot capturing, OCR, template matching, and screen structural description.
"""
import os
import time
import shutil
from pathlib import Path
from typing import List, Dict, Tuple, Optional, Any
from PIL import Image
import pytesseract
import cv2
import numpy as np
import pyautogui

from core.config import config
from core.logger import logger


class ScreenVision:
    """Screen Vision Engine - processes screenshots and extracts visual information."""

    def __init__(self):
        self._configure_tesseract()

    def _configure_tesseract(self):
        """Set up Tesseract binary path on Windows."""
        # 1. Check config first
        tess_path = config.get('vision.tesseract_path')
        if tess_path and os.path.exists(tess_path):
            pytesseract.pytesseract.tesseract_cmd = tess_path
            logger.info(f"Tesseract path configured from config: {tess_path}")
            return

        # 2. Try default paths on Windows
        username = os.environ.get('USERNAME', 'Administrator')
        default_paths = [
            r"C:\Program Files\Tesseract-OCR\tesseract.exe",
            r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
            rf"C:\Users\{username}\AppData\Local\Programs\Tesseract-OCR\tesseract.exe",
            rf"C:\Users\{username}\AppData\Local\Tesseract-OCR\tesseract.exe",
        ]
        for path in default_paths:
            if os.path.exists(path):
                pytesseract.pytesseract.tesseract_cmd = path
                logger.info(f"Tesseract auto-detected at: {path}")
                return

        # 3. Check if 'tesseract' is already in system PATH
        tess_in_path = shutil.which('tesseract')
        if tess_in_path:
            logger.info("Tesseract found on system PATH")
            return

        logger.warning(
            "Tesseract OCR executable not found. OCR capabilities will fail unless "
            "Tesseract is installed and configured."
        )

    def take_screenshot(self, path: Optional[str] = None) -> str:
        """
        Capture the entire screen and save it.
        Returns the absolute path to the saved screenshot file.
        """
        try:
            if path is None:
                screenshots_dir = Path("data/screenshots")
                screenshots_dir.mkdir(parents=True, exist_ok=True)
                path = str(screenshots_dir / f"screen_{int(time.time())}.png")

            path = str(Path(path).expanduser().resolve())
            img = pyautogui.screenshot()
            img.save(path)
            logger.info(f"Screenshot taken: {path}")
            return path
        except Exception as e:
            logger.error(f"Failed to take screenshot: {e}")
            raise

    def save_screenshot(self, img: Image.Image, path: str) -> None:
        """Save a PIL Image object to a path."""
        try:
            p = Path(path).expanduser().resolve()
            p.parent.mkdir(parents=True, exist_ok=True)
            img.save(str(p))
            logger.info(f"Image saved: {p}")
        except Exception as e:
            logger.error(f"Failed to save image to {path}: {e}")
            raise

    def extract_text(self, img_path: Optional[str] = None) -> str:
        """Run OCR on the screenshot and return the extracted text."""
        try:
            if img_path is None:
                img_path = self.take_screenshot()

            if not os.path.exists(img_path):
                raise FileNotFoundError(f"Screenshot image not found: {img_path}")

            img = Image.open(img_path)
            text = pytesseract.image_to_string(img)
            logger.info(f"OCR completed on {img_path} ({len(text)} chars extracted)")
            return text.strip()
        except pytesseract.TesseractNotFoundError:
            err_msg = (
                "Tesseract is not installed or not in PATH. Please install Tesseract OCR "
                "and set 'vision.tesseract_path' in your config/local.yaml."
            )
            logger.error(err_msg)
            return f"Error: {err_msg}"
        except Exception as e:
            logger.error(f"OCR extraction failed: {e}")
            return f"Error performing OCR: {str(e)}"

    def find_text_on_screen(self, text: str, img_path: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Find coordinates of specified text on screen.
        Returns a list of bounding boxes: [{'text': str, 'x': int, 'y': int, 'w': int, 'h': int, 'confidence': float}]
        """
        try:
            if img_path is None:
                img_path = self.take_screenshot()

            if not os.path.exists(img_path):
                raise FileNotFoundError(f"Screenshot image not found: {img_path}")

            img = Image.open(img_path)
            data = pytesseract.image_to_data(img, output_type=pytesseract.Output.DICT)

            results = []
            text_lower = text.lower().strip()
            n_boxes = len(data['text'])

            for i in range(n_boxes):
                word = data['text'][i].lower().strip()
                if not word:
                    continue
                if text_lower in word or word in text_lower:
                    conf = float(data['conf'][i])
                    if conf > 30:  # Allow low confidence for fuzzy voice commands
                        results.append({
                            'text': data['text'][i],
                            'x': data['left'][i],
                            'y': data['top'][i],
                            'w': data['width'][i],
                            'h': data['height'][i],
                            'confidence': conf
                        })

            logger.info(f"Text search for '{text}' found {len(results)} candidate matches")
            return results
        except Exception as e:
            logger.error(f"Text search failed: {e}")
            return []

    def describe_screen(self, img_path: Optional[str] = None) -> Dict[str, Any]:
        """
        Describe visual and structural layout of the screen.
        Returns metrics about DOM elements (buttons, forms) using OpenCV contour maps and text summaries.
        """
        try:
            if img_path is None:
                img_path = self.take_screenshot()

            if not os.path.exists(img_path):
                raise FileNotFoundError(f"Screenshot image not found: {img_path}")

            # OpenCV analysis
            img_cv = cv2.imread(img_path)
            if img_cv is None:
                raise ValueError(f"Could not load image {img_path} with OpenCV")

            h, w, c = img_cv.shape

            # Dominant color analysis (downscale for speed)
            resized = cv2.resize(img_cv, (50, 50))
            pixels = resized.reshape(-1, 3)
            avg_color = np.mean(pixels, axis=0)
            dominant_bgr = [int(x) for x in avg_color]

            # Structural edges to count candidate layout regions (buttons, sections)
            gray = cv2.cvtColor(img_cv, cv2.COLOR_BGR2GRAY)
            edges = cv2.Canny(gray, 50, 150)
            edge_density = np.sum(edges > 0) / (h * w)

            contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            element_count = 0
            interactive_boxes = []

            for contour in contours:
                area = cv2.contourArea(contour)
                # Filter areas typical of form buttons, inputs, labels (200px to 10% screen area)
                if 200 < area < (h * w * 0.1):
                    x, y, cw, ch = cv2.boundingRect(contour)
                    interactive_boxes.append({'x': x, 'y': y, 'w': cw, 'h': ch})
                    element_count += 1

            # OCR Text context
            extracted_text = self.extract_text(img_path)
            words = [word.strip() for word in extracted_text.split() if word.strip()]

            description = {
                'width': w,
                'height': h,
                'dominant_bgr': dominant_bgr,
                'edge_density_percent': round(edge_density * 100, 2),
                'estimated_layout_elements': element_count,
                'ocr_text_length': len(extracted_text),
                'ocr_word_count': len(words),
                'top_words': words[:20],
                'screenshot_path': img_path
            }
            logger.info(f"Screen analysis complete for {img_path}")
            return description

        except Exception as e:
            logger.error(f"Screen description failed: {e}")
            return {'error': str(e)}


# Global instance
screen_vision = ScreenVision()
