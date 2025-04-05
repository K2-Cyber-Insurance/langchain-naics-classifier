from typing import Dict, Optional, List
import asyncio
from urllib.parse import urlparse
import validators
from bs4 import BeautifulSoup
from playwright.async_api import async_playwright
from pydantic import BaseModel, AnyHttpUrl
from cachetools import TTLCache
import logging
from datetime import timedelta

# Configure logging to track scraping operations and debugging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Cache for storing scraped content
content_cache: Dict[str, 'ScrapedContent'] = {}

class ScrapedContent(BaseModel):
    """
    Pydantic model for structured website content storage and validation.
    
    Attributes:
        url (str): The source URL
        title (str): Page title from <title> tag or main heading
        description (Optional[str]): Meta description if available
        main_content (str): Primary text content from the page
        headings (List[str]): All h1, h2, and h3 headings found
        meta_keywords (Optional[str]): Meta keywords if available
        error (Optional[str]): Error message if scraping failed
    """
    url: str
    title: str
    description: Optional[str] = None
    main_content: str
    headings: List[str]
    meta_keywords: Optional[str] = None
    error: Optional[str] = None

    def __eq__(self, other):
        if not isinstance(other, ScrapedContent):
            return False
        return (
            self.url == other.url and
            self.title == other.title and
            self.main_content == other.main_content and
            self.headings == other.headings and
            self.meta_keywords == other.meta_keywords and
            self.error == other.error
        )

async def scrape_website(url: str, use_js: bool = False, page=None) -> ScrapedContent:
    """
    Scrape a website and return its content.
    
    Args:
        url (str): The URL to scrape
        use_js (bool): Whether to use Playwright for JavaScript rendering
        page (Page, optional): A Playwright page object for testing purposes
    
    Returns:
        ScrapedContent: The scraped content
    """
    try:
        if not url or not isinstance(url, str) or not validators.url(url):
            return ScrapedContent(
                url=str(url),
                title="Invalid URL",
                main_content="",
                headings=[],
                meta_keywords="",
                error="Invalid URL provided"
            )

        # Return cached content if available
        if url in content_cache:
            logger.info(f"Returning cached content for {url}")
            return content_cache[url]

        # Scrape the content
        if use_js:
            result = await _scrape_with_playwright(url, page)
        else:
            result = await _scrape_with_beautifulsoup(url)

        # Cache successful results
        if not result.error:
            content_cache[url] = result

        return result

    except Exception as e:
        logger.error(f"Error scraping {url}: {str(e)}")
        return ScrapedContent(
            url=url,
            title="",
            main_content="",
            headings=[],
            meta_keywords="",
            error=str(e)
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
        return ScrapedContent(
            url=url,
            title="",
            main_content="",
            headings=[],
            meta_keywords="",
            error=str(e)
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
    return ScrapedContent(
        url=url,
        title=title or "",
        main_content=main_content or "",
        headings=headings or [],
        meta_keywords=meta_keywords or "",
        error=None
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
    import aiohttp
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