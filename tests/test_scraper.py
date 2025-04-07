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

# Configure logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

# Add the parent directory to the Python path to import the scraper module
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tools.scraper import scrape_website, _needs_javascript

class MockResponse:
    def __init__(self, text, status=200):
        self._text = text
        self.status = status
        self.headers = {}

    async def text(self):
        return self._text

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        pass

class MockClientSession:
    def __init__(self, html_response):
        self.html_response = html_response

    def get(self, *args, **kwargs):
        return MockResponse(self.html_response)

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        pass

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
        <h2>About Us</h2>
        <p>We are a test company that specializes in testing.</p>
        <h2>Our Services</h2>
        <ul>
            <li>Service 1</li>
            <li>Service 2</li>
        </ul>
    </main>
    <div style="display: none;">Hidden content</div>
    <footer>
        <p>Copyright 2024</p>
    </footer>
</body>
</html>
"""

DYNAMIC_HTML = """
<!DOCTYPE html>
<html>
<head>
    <title>Loading...</title>
</head>
<body>
    <div id="app">Loading...</div>
    <script>
        setTimeout(() => {
            document.title = 'Test Company';
            document.getElementById('app').innerHTML = `
                <h1>Welcome to Test Company</h1>
                <div>This content is loaded via JavaScript</div>
            `;
        }, 100);
    </script>
</body>
</html>
"""

REACT_HTML = """
<!DOCTYPE html>
<html>
<head>
    <title>React App</title>
</head>
<body>
    <div id="root" data-reactroot="">
        <div>Loading...</div>
    </div>
    <script>
        window.__NEXT_DATA__ = {};
    </script>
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

class TestScraper:
    """Test suite for the website scraper"""

    @pytest.mark.asyncio
    async def test_invalid_url(self):
        """Test scraping with an invalid URL"""
        result = await scrape_website("not-a-valid-url")
        assert result.error == "Invalid URL provided"
        assert result.title == "Invalid URL"
        assert result.main_content == ""
        assert result.headings == []
        assert not result.used_js

    @pytest.mark.asyncio
    @patch("aiohttp.ClientSession", side_effect=lambda: MockClientSession(VALID_HTML))
    async def test_static_site_scraping(self, mock_client_session):
        """Test scraping a static website using BeautifulSoup"""
        test_url = "http://test-company.com"
        
        result = await scrape_website(test_url)
        logger.debug(f"Scraping result: {result}")
        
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

    @pytest.mark.asyncio
    async def test_js_site_scraping(self):
        """Test scraping a JavaScript-rendered website using Playwright"""
        test_url = "http://test-company.com"
        
        # Create a mock response for the initial page load
        async with async_playwright() as p:
            browser = await p.chromium.launch()
            page = await browser.new_page()

            await page.set_content(DYNAMIC_HTML)
            await page.wait_for_timeout(100)
            # Mock the Playwright page
            async with asyncio.create_task(async_playwright().start()) as p:
                browser = await p.chromium.launch()
                page = await browser.new_page()
                
                # Set up the mock content
                await page.set_content(DYNAMIC_HTML)
                
                # Wait for the JavaScript to execute
                await page.wait_for_timeout(100)
                
                # Simulate JavaScript execution by updating the content
                await page.evaluate("""
                    () => {
                        document.title = 'Test Company';
                        const app = document.getElementById('app');
                        app.innerHTML = `
                            <h1>Welcome to Test Company</h1>
                            <div>This content is loaded via JavaScript</div>
                        `;
                    }
                """)
                
                # Wait for the title to update
                await page.wait_for_function('document.title === "Test Company"')
                
                # Now run the scraper with our mocked page
                result = await scrape_website(test_url, page=page)
                
                await browser.close()
            
            assert result.error is None
            assert result.title == "Test Company"
            assert "This content is loaded via JavaScript" in result.main_content
            assert "Loading..." not in result.main_content
            assert len(result.headings) >= 1
            assert "Welcome to Test Company" in result.headings
            assert result.used_js

    @pytest.mark.asyncio
    async def test_error_handling(self, mock_client_session):
        """Test error handling for failed requests"""
        mock_session = AsyncMock()
        mock_response = AsyncMock()
        mock_response.__aenter__.side_effect = ClientError("Test error")
        mock_session.get.return_value = mock_response
        mock_client_session.return_value.__aenter__.return_value = mock_session

        test_url = "http://test-company.com"
        result = await scrape_website(test_url)
        
        assert result.error is not None
        assert "test error" in str(result.error).lower()
        assert result.title == "Error"
        assert result.main_content == ""
        assert result.headings == []
        assert not result.used_js

    @pytest.mark.asyncio
    @patch("aiohttp.ClientSession", side_effect=lambda: MockClientSession(VALID_HTML))
    async def test_content_caching(self, mock_client_session):
        """Test that content is properly cached"""
        test_url = "http://test-company.com"
        
        # First request
        result1 = await scrape_website(test_url)
        logger.debug(f"First scraping result: {result1}")
        
        # Second request (should use cache)
        result2 = await scrape_website(test_url)
        logger.debug(f"Second scraping result: {result2}")
        
        assert result1 == result2, "Cached result differs from original"
        assert result1.title == "Test Company"
        assert result1.error is None
        assert not result1.used_js

    @pytest.mark.asyncio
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
        
        with patch("aiohttp.ClientSession", side_effect=lambda: MockClientSession(html_with_scripts)):
            result = await scrape_website("http://test-company.com")
            logger.debug(f"Scraping result: {result}")
            
            assert result.error is None, f"Unexpected error: {result.error}"
            assert "alert" not in result.main_content
            assert ".test" not in result.main_content
            assert "Clean content" in result.main_content
            assert "Hidden content" not in result.main_content
            assert "JavaScript is required" not in result.main_content
            assert "Iframe content" not in result.main_content
            assert not result.used_js

    @pytest.mark.asyncio
    async def test_js_detection(self):
        """Test JavaScript requirement detection"""
        # Test static site
        with patch("aiohttp.ClientSession", side_effect=lambda: MockClientSession(VALID_HTML)):
            assert not await _needs_javascript("http://static-site.com")

        # Test React site
        react_html = """
        <!DOCTYPE html>
        <html>
        <head><title>React App</title></head>
        <body>
            <div id="root" data-reactroot="">
                <div>Loading...</div>
            </div>
            <script>window.__NEXT_DATA__ = {}</script>
        </body>
        </html>
        """
        with patch("aiohttp.ClientSession", side_effect=lambda: MockClientSession(react_html)):
            assert await _needs_javascript("http://react-site.com")

        # Test dynamic site
        dynamic_url = "http://dynamic-site.com"
        with patch('aiohttp.ClientSession', side_effect=lambda: MockClientSession(DYNAMIC_HTML)):
            assert await _needs_javascript(dynamic_url)

        # Test minimal content
        minimal_html = "<html><body><div>Loading...</div></body></html>"
        minimal_url = "http://minimal-site.com"
        with patch('aiohttp.ClientSession', side_effect=lambda: MockClientSession(minimal_html)):
            assert await _needs_javascript(minimal_url)

if __name__ == "__main__":
    pytest.main([__file__]) 