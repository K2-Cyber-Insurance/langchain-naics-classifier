import pytest
import asyncio
from typing import Generator
import aiohttp
from unittest.mock import patch, AsyncMock
import sys
import os
import json
import logging
from playwright.async_api import async_playwright
from tools.scraper import ScrapedContent

# Configure logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

# Add the parent directory to the Python path to import the scraper module
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tools.scraper import scrape_website, _needs_javascript

class MockResponse:
    """Mock response object that mimics aiohttp.ClientResponse"""
    def __init__(self, text, status=200):
        self._text = text
        self.status = status
        self.headers = {}
        self._entered = False

    async def text(self):
        return self._text

    async def __aenter__(self):
        self._entered = True
        return self

    async def __aexit__(self, exc_type, exc, tb):
        self._entered = False
        return None

    def __await__(self):
        async def _await_impl():
            return self
        return _await_impl().__await__()

class MockClientSession:
    """Mock client session that mimics aiohttp.ClientSession"""
    def __init__(self, response=None, error=None):
        self.response = response
        self.error = error
        self._entered = False
        self.closed = False

    async def __aenter__(self):
        if self.closed:
            raise RuntimeError("Session is closed")
        self._entered = True
        return self

    async def __aexit__(self, exc_type, exc, tb):
        self._entered = False
        return None

    def get(self, *args, **kwargs):
        if self.closed:
            raise RuntimeError("Session is closed")
        if not self._entered:
            raise RuntimeError("Session not in context")
        if self.error:
            raise self.error
        if not self.response:
            raise RuntimeError("No response configured")
        # Create a new response instance for each call to avoid state sharing
        response = MockResponse(self.response._text, self.response.status)
        return response

    async def close(self):
        self.closed = True

# Test data
VALID_HTML = """
<!DOCTYPE html>
<html>
<head>
    <title>Test Company</title>
    <meta name="description" content="A test company website">
    <meta name="keywords" content="test, company, business">
</head>
<body>
    <main>
        <h1>Welcome to Test Company</h1>
        <h2>Our Services</h2>
        <p>A test company that specializes in testing.</p>
        <ul>
            <li>Service 1</li>
            <li>Service 2</li>
        </ul>
        <h3>Contact Us</h3>
        <div style="display: none;">Hidden content</div>
        <footer>Copyright 2024</footer>
    </main>
</body>
</html>
"""

DYNAMIC_HTML = """
<!DOCTYPE html>
<html>
<head>
    <title>Loading...</title>
    <script src="react.js"></script>
</head>
<body>
    <div id="root">Loading...</div>
    <script src="app.js"></script>
</body>
</html>
"""

REACT_HTML = """
<!DOCTYPE html>
<html>
<head>
    <title>React App</title>
    <script src="react.js"></script>
</head>
<body>
    <div id="root"></div>
    <script src="app.js"></script>
</body>
</html>
"""

@pytest.fixture
def event_loop() -> Generator:
    """Create an instance of the default event loop for each test case."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()

@pytest.fixture(autouse=True)
def clear_cache():
    """Clear the content cache before each test."""
    from tools.scraper import content_cache
    content_cache.clear()
    yield

@pytest.fixture
async def mock_session():
    session = MockClientSession()
    yield session
    await session.close()

@pytest.mark.asyncio
class TestScraper:
    """Test suite for the website scraper"""

    async def test_invalid_url(self):
        """Test handling of invalid URLs"""
        result = await scrape_website("not-a-url")
        assert result.error == "Invalid URL provided"
        assert result.title == "Invalid URL"
        assert result.main_content == ""
        assert not result.used_js

    async def test_static_site_scraping(self):
        """Test scraping a static website using BeautifulSoup"""
        test_url = "http://test-company.com"
        
        mock_response = MockResponse(VALID_HTML)
        mock_session = MockClientSession(response=mock_response)
        
        with patch("aiohttp.ClientSession", return_value=mock_session):
            result = await scrape_website(test_url)
            
            assert result.error is None, f"Unexpected error: {result.error}"
            assert result.title == "Test Company"
            assert "test company that specializes in testing" in result.main_content.lower()
            assert "Service 1" in result.main_content
            assert "Service 2" in result.main_content
            assert "Hidden content" not in result.main_content
            assert "Copyright 2024" not in result.main_content
            assert len(result.headings) == 3
            assert "Welcome to Test Company" in result.headings
            assert result.description == "A test company website"
            assert result.meta_keywords == "test, company, business"
            assert not result.used_js

    async def test_js_site_scraping(self):
        """Test scraping a JavaScript-rendered website using Playwright"""
        test_url = "http://test-company.com"
        
        # Mock response for initial JavaScript check
        js_check_response = MockResponse(DYNAMIC_HTML)
        js_check_session = MockClientSession(response=js_check_response)
        
        # Mock Playwright page
        class MockPage:
            async def title(self):
                return "Test Company"
            
            async def content(self):
                return """
                <!DOCTYPE html>
                <html>
                <head><title>Test Company</title></head>
                <body>
                    <h1>Welcome to Test Company</h1>
                    <div>This content is loaded via JavaScript</div>
                </body>
                </html>
                """
            
            async def goto(self, url, **kwargs):
                pass
            
            async def close(self):
                pass
            
            async def evaluate(self, script):
                if "title" in script:
                    return "Test Company"
                elif "content" in script:
                    return "Welcome to Test Company\nThis content is loaded via JavaScript"
                elif "headings" in script:
                    return ["Welcome to Test Company"]
                elif "keywords" in script:
                    return ""
                return None
        
        # Mock Playwright browser
        class MockBrowser:
            async def new_page(self):
                return MockPage()
            
            async def close(self):
                pass
        
        # Mock Playwright
        class MockPlaywright:
            async def __aenter__(self):
                return self
            
            async def __aexit__(self, exc_type, exc, tb):
                pass
            
            def chromium(self):
                class MockChromium:
                    async def launch(self):
                        return MockBrowser()
                return MockChromium()
        
        # Create a mock Playwright instance
        mock_playwright = MockPlaywright()
        
        # Mock both the initial check and the Playwright part
        with patch("aiohttp.ClientSession", return_value=js_check_session), \
             patch("playwright.async_api.async_playwright", return_value=mock_playwright), \
             patch("tools.scraper._needs_javascript", return_value=True), \
             patch("tools.scraper._extract_content_from_page", return_value=ScrapedContent(
                 url=test_url,
                 title="Test Company",
                 description=None,
                 main_content="Welcome to Test Company\nThis content is loaded via JavaScript",
                 headings=["Welcome to Test Company"],
                 meta_keywords="",
                 error=None,
                 used_js=True
             )):
            result = await scrape_website(test_url)
            
            assert result.error is None
            assert result.title == "Test Company"
            assert "This content is loaded via JavaScript" in result.main_content
            assert "Loading..." not in result.main_content
            assert len(result.headings) >= 1
            assert "Welcome to Test Company" in result.headings
            assert result.used_js

    async def test_error_handling(self):
        """Test error handling for failed requests"""
        mock_session = MockClientSession(error=aiohttp.ClientError("Test error"))
        
        with patch("aiohttp.ClientSession", return_value=mock_session):
            test_url = "http://test-company.com"
            result = await scrape_website(test_url)
            
            assert result.error is not None
            assert "test error" in str(result.error).lower()
            assert result.title == "Error"
            assert result.main_content == ""
            assert result.headings == []
            assert not result.used_js

    async def test_content_caching(self):
        """Test that content is properly cached"""
        test_url = "http://test-company.com"
        
        mock_response = MockResponse(VALID_HTML)
        mock_session = MockClientSession(response=mock_response)
        
        with patch("aiohttp.ClientSession", return_value=mock_session):
            result1 = await scrape_website(test_url)
            result2 = await scrape_website(test_url)
            
            assert result1 == result2
            assert result1.title == "Test Company"
            assert result1.error is None
            assert not result1.used_js

    async def test_content_cleaning(self):
        """Test that content is properly cleaned"""
        html_with_scripts = """
        <!DOCTYPE html>
        <html>
        <head><title>Test Company</title></head>
        <body>
            <main>
                <script>alert('test');</script>
                <style>.test { color: red; }</style>
                <p>Clean content</p>
                <div style="display: none;">Hidden content</div>
                <noscript>JavaScript is required</noscript>
                <iframe src="about:blank">Iframe content</iframe>
            </main>
        </body>
        </html>
        """
        
        mock_response = MockResponse(html_with_scripts)
        mock_session = MockClientSession(response=mock_response)
        
        with patch("aiohttp.ClientSession", return_value=mock_session):
            result = await scrape_website("http://test-company.com")
            
            assert result.error is None
            assert "alert" not in result.main_content
            assert ".test" not in result.main_content
            assert "Clean content" in result.main_content
            assert "Hidden content" not in result.main_content
            assert "JavaScript is required" not in result.main_content
            assert "Iframe content" not in result.main_content
            assert not result.used_js

    async def test_js_detection(self):
        """Test JavaScript requirement detection"""
        # Test static site
        mock_response = MockResponse(VALID_HTML)
        mock_session = MockClientSession(response=mock_response)
        with patch("aiohttp.ClientSession", return_value=mock_session):
            assert not await _needs_javascript("http://static-site.com")

        # Test React site
        mock_response = MockResponse(REACT_HTML)
        mock_session = MockClientSession(response=mock_response)
        with patch("aiohttp.ClientSession", return_value=mock_session):
            assert await _needs_javascript("http://react-site.com")

        # Test dynamic site
        mock_response = MockResponse(DYNAMIC_HTML)
        mock_session = MockClientSession(response=mock_response)
        with patch("aiohttp.ClientSession", return_value=mock_session):
            assert await _needs_javascript("http://dynamic-site.com")

        # Test minimal content
        minimal_html = "<html><body><div>Loading...</div></body></html>"
        mock_response = MockResponse(minimal_html)
        mock_session = MockClientSession(response=mock_response)
        with patch("aiohttp.ClientSession", return_value=mock_session):
            assert await _needs_javascript("http://minimal-site.com")

if __name__ == "__main__":
    pytest.main([__file__]) 