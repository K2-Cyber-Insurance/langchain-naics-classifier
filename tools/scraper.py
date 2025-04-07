from typing import Dict, Optional, List, Any
import asyncio
from urllib.parse import urlparse
import validators
from bs4 import BeautifulSoup
from playwright.async_api import async_playwright
from pydantic import BaseModel, AnyHttpUrl
from cachetools import TTLCache
import logging
from datetime import timedelta
import aiohttp
from dataclasses import dataclass
import re
import json

# Configure logging to track scraping operations and debugging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Cache for storing scraped content
content_cache: Dict[str, Any] = {}

@dataclass
class ScrapedContent:
    """
    Pydantic model for structured website content storage and validation.
    
    Attributes:
        url (str): The source URL
        title (str): Page title from <title> tag or main heading
        description (Optional[str]): Meta description if available
        main_content (str): Primary text content from the page
        headings (List[str]): All h1, h2, and h3 headings found
        meta_keywords (str): Meta keywords if available
        error (Optional[str]): Error message if scraping failed
        used_js (bool): Whether JavaScript rendering was used
    """
    url: str
    title: str
    description: Optional[str]
    main_content: str
    headings: List[str]
    meta_keywords: str
    error: Optional[str]
    used_js: bool

    def __eq__(self, other):
        if not isinstance(other, ScrapedContent):
            return False
        return (
            self.url == other.url and
            self.title == other.title and
            self.main_content == other.main_content and
            self.headings == other.headings and
            self.meta_keywords == other.meta_keywords and
            self.error == other.error and
            self.used_js == other.used_js
        )

async def _needs_javascript(url: str) -> bool:
    """Check if a website requires JavaScript to render its content"""
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url, headers={'User-Agent': 'Mozilla/5.0'}, timeout=30) as response:
                if response.status != 200:
                    return False
                
                html = await response.text()
                soup = BeautifulSoup(html, 'html.parser')
                
                # Check for common JavaScript framework indicators
                indicators = [
                    # React
                    'data-reactroot',
                    'data-reactid',
                    'data-react-checksum',
                    # Next.js
                    '__NEXT_DATA__',
                    # Vue
                    'data-v-',
                    # Angular
                    'ng-version',
                    # SPA indicators
                    '<div id="app">',
                    '<div id="root">',
                    # Loading states
                    'Loading...',
                    'Loading data...',
                    # Minimal content
                    lambda tag: tag.name == 'body' and len(tag.get_text(strip=True)) < 50
                ]
                
                for indicator in indicators:
                    if callable(indicator):
                        if soup.find(indicator):
                            return True
                    else:
                        if soup.find(attrs={indicator: True}) or indicator in html:
                            return True
                
                return False
    except Exception as e:
        logger.error(f"Error checking JavaScript requirement for {url}: {str(e)}")
        raise  # Re-raise the exception to be handled by the caller

async def scrape_website(url: str) -> ScrapedContent:
    """Scrape a website and return its content"""
    # Validate URL
    try:
        parsed = urlparse(url)
        if not all([parsed.scheme, parsed.netloc]):
            return ScrapedContent(
                url=url,
                title="Invalid URL",
                description=None,
                main_content="",
                headings=[],
                meta_keywords="",
                error="Invalid URL provided",
                used_js=False
            )
    except Exception as e:
        return ScrapedContent(
            url=url,
            title="Invalid URL",
            description=None,
            main_content="",
            headings=[],
            meta_keywords="",
            error=str(e),
            used_js=False
        )

    # Check cache first
    if url in content_cache:
        return content_cache[url]

    try:
        # Check if JavaScript is required
        needs_js = await _needs_javascript(url)
        
        if needs_js:
            # Use Playwright for JavaScript-heavy sites
            result = await _scrape_with_playwright(url)
            result.used_js = True
            content_cache[url] = result
            return result
        else:
            # Use aiohttp for static sites
            async with aiohttp.ClientSession() as session:
                async with session.get(url, headers={'User-Agent': 'Mozilla/5.0'}, timeout=30) as response:
                    if response.status != 200:
                        return ScrapedContent(
                            url=url,
                            title="Error",
                            description=None,
                            main_content="",
                            headings=[],
                            meta_keywords="",
                            error=f"HTTP {response.status}",
                            used_js=False
                        )
                    html = await response.text()
                    # Parse HTML for static sites
                    soup = BeautifulSoup(html, 'html.parser')
                    title = soup.title.string.strip() if soup.title else ""

        # Extract description
        description = None
        meta_desc = soup.find('meta', attrs={'name': 'description'})
        if meta_desc:
            description = meta_desc.get('content', '').strip()

        # Extract main content
        main = soup.find('main') or soup.find('article') or soup.find('div', class_=re.compile(r'content|main|article'))
        if not main:
            main = soup.find('body')

        # Clean content
        for element in main.find_all(['script', 'style', 'noscript', 'iframe']):
            element.decompose()

        # Remove hidden elements
        for element in main.find_all(style=re.compile(r'display:\s*none|visibility:\s*hidden')):
            element.decompose()

        # Remove copyright notices
        for element in main.find_all(string=re.compile(r'Copyright|©', re.IGNORECASE)):
            element.parent.decompose()

        # Extract headings
        headings = [h.get_text(strip=True) for h in main.find_all(['h1', 'h2', 'h3', 'h4', 'h5', 'h6'])]

        # Extract meta keywords
        meta_keywords = ""
        meta_keywords_tag = soup.find('meta', attrs={'name': 'keywords'})
        if meta_keywords_tag:
            meta_keywords = meta_keywords_tag.get('content', '').strip()

        # Get main content text
        main_content_text = main.get_text(separator='\n', strip=True)
        
        # Add the missing return statement for the aiohttp path
        result = ScrapedContent(
            url=url,
            title=title,
            description=description,
            main_content=main_content_text,
            headings=headings,
            meta_keywords=meta_keywords,
            error=None,
            used_js=False # Explicitly set used_js for this path
        )
        content_cache[url] = result
        return result

    except Exception as e:
        logger.error(f"Error scraping {url}: {str(e)}", exc_info=True)
        # Ensure description and used_js are provided in the error case too
        return ScrapedContent(
            url=url,
            title="Error",
            description=None, # Provide None for description
            main_content="",
            headings=[],
            meta_keywords="",
            error=str(e),
            used_js=False # Provide False for used_js
        )

async def _scrape_with_playwright(url: str, page=None) -> ScrapedContent:
    """Scrape a website using Playwright for JavaScript-rendered content."""
    try:
        if page is None:
            async with async_playwright() as p:
                browser = await p.chromium.launch()
                page = await browser.new_page()
                await page.goto(url)
                result = await _extract_content_from_page(page, url)
                await browser.close()
                return result
        else:
            # Use the provided page for testing
            result = await _extract_content_from_page(page, url)
            return result
    except Exception as e:
        # Ensure all fields are provided in the error case for Playwright
        return ScrapedContent(
            url=url,
            title="Error",
            description=None, # Add description=None
            main_content="",
            headings=[],
            meta_keywords="",
            error=str(e),
            used_js=True # Playwright was attempted, so set used_js=True
        )

async def _extract_content_from_page(page, url: str) -> ScrapedContent:
    """Extract content from a Playwright page."""
    title = await page.title()
    main_content = await page.evaluate("""
        () => {
            const content = document.body.innerText;
            return content.trim();
        }
    """)
    headings = await page.evaluate("""
        () => {
            const headings = Array.from(document.querySelectorAll('h1, h2, h3, h4, h5, h6'));
            return headings.map(h => h.innerText.trim()).filter(h => h);
        }
    """)
    meta_keywords = await page.evaluate("""
        () => {
            const meta = document.querySelector('meta[name="keywords"]');
            return meta ? meta.getAttribute('content') : '';
        }
    """)
    # Extract meta description using Playwright
    meta_description = await page.evaluate("""
        () => {
            const meta = document.querySelector('meta[name="description"]');
            return meta ? meta.getAttribute('content') : null;
        }
    """)

    # Instantiate ScrapedContent with all required fields
    return ScrapedContent(
        url=url,
        title=title or "",
        description=meta_description, # Add description
        main_content=main_content or "",
        headings=headings or [],
        meta_keywords=meta_keywords or "",
        error=None,
        used_js=True # Set used_js to True for Playwright path
    )

async def _scrape_with_beautifulsoup(url: str) -> ScrapedContent:
    """
    Scrape static websites using aiohttp and BeautifulSoup.
    
    This method:
    1. Fetches the raw HTML using aiohttp
    2. Parses content using BeautifulSoup
    3. Extracts relevant information without JavaScript execution
    
    Args:
        url (str): The website URL to scrape
        
    Returns:
        ScrapedContent: Structured content from the static page
    """
    from aiohttp import ClientError, ClientResponseError
    
    try:
        # Use a realistic user agent to avoid blocks
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.get(url, headers=headers, timeout=30) as response:
                if response.status >= 400:
                    raise ClientResponseError(
                        request_info=response.request_info,
                        history=response.history,
                        status=response.status,
                        message=f"HTTP {response.status}"
                    )
                
                html = await response.text()
                
                # Parse HTML with lxml for better performance
                soup = BeautifulSoup(html, 'lxml')
                
                # Clean up the HTML by removing script and style elements
                for element in soup(['script', 'style', 'noscript', 'iframe']):
                    element.decompose()
                
                # Remove hidden elements
                for hidden in soup.find_all(lambda tag: tag.get('style') and 'display: none' in tag.get('style').lower()):
                    hidden.decompose()
                
                # Extract title - try multiple sources
                title = None
                if soup.title:
                    title = soup.title.string.strip()
                if not title and soup.find('h1'):
                    title = soup.find('h1').get_text(strip=True)
                if not title:
                    title = "Untitled Page"
                
                # Extract meta tags
                meta_desc = soup.find('meta', attrs={'name': 'description'})
                description = meta_desc['content'] if meta_desc else None
                
                meta_keywords = soup.find('meta', attrs={'name': 'keywords'})
                keywords = meta_keywords['content'] if meta_keywords else None
                
                # Extract main content from common content elements, excluding navigation and footer
                content_elements = []
                main_content = soup.find('main') or soup.find(id='main') or soup.find(class_='main')
                if main_content:
                    content_elements.extend(main_content.find_all(['p', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'li']))
                else:
                    # If no main content area found, try to extract from body
                    content_elements = soup.find_all(['p', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'li'])
                
                main_content = ' '.join(
                    elem.get_text(strip=True) 
                    for elem in content_elements 
                    if elem.get_text(strip=True) and not any(
                        parent.get('style') and 'display: none' in parent.get('style').lower() 
                        for parent in elem.parents
                    )
                )
                
                # Extract heading hierarchy
                headings = [
                    h.get_text(strip=True) 
                    for h in soup.find_all(['h1', 'h2', 'h3']) 
                    if h.get_text(strip=True) and not any(
                        parent.get('style') and 'display: none' in parent.get('style').lower() 
                        for parent in h.parents
                    )
                ]
                
                return ScrapedContent(
                    url=url,
                    title=title,
                    description=description,
                    main_content=main_content,
                    headings=headings,
                    meta_keywords=keywords
                )
        
    except ClientResponseError as e:
        logger.error(f"HTTP error for {url}: {str(e)}")
        return ScrapedContent(
            url=url,
            title="Error",
            main_content="",
            headings=[],
            error=f"HTTP error {e.status}: {e.message}"
        )
    except ClientError as e:
        logger.error(f"Request failed for {url}: {str(e)}")
        return ScrapedContent(
            url=url,
            title="Error",
            main_content="",
            headings=[],
            error=f"Failed to fetch URL: {str(e)}"
        )
    except Exception as e:
        logger.error(f"Error parsing content from {url}: {str(e)}")
        return ScrapedContent(
            url=url,
            title="Error",
            main_content="",
            headings=[],
            error=f"Failed to parse content: {str(e)}"
        )

# Example usage
async def main():
    """Example usage of the scraper"""
    url = "https://example.com"
    result = await scrape_website(url)
    print(f"Title: {result.title}")
    print(f"Description: {result.description}")
    print(f"Headings: {result.headings}")
    print(f"Content length: {len(result.main_content)}")

if __name__ == "__main__":
    asyncio.run(main())