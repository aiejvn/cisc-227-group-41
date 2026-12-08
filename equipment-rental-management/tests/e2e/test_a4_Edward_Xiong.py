"""
    End to End tests (Playwright) for Edward Xiong's selected workflows.
"""

import re
from playwright.sync_api import Locator, Page, expect
BASE_URL = "http://127.0.0.1:5000"