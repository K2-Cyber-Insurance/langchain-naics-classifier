import pytest
import sys
from pathlib import Path
import asyncio
from unittest.mock import Mock, patch, AsyncMock, PropertyMock

# Add project root to Python path
project_root = str(Path(__file__).parent.parent)
if project_root not in sys.path:
    sys.path.append(project_root)

from chains.business_summarizer import BusinessSummarizer

# Sample website content for testing
SAMPLE_WEBSITE_CONTENT = {
    "title": "Test Company - Software Development",
    "main_content": "We are a leading software development company specializing in AI and machine learning solutions.",
    "headings": ["About Us", "Our Services", "Contact"],
    "meta_keywords": ["software", "AI", "machine learning"]
}

# Sample business summary
SAMPLE_SUMMARY = "Test Company is a software development firm that specializes in artificial intelligence and machine learning solutions."

class MockScrapedContent:
    def __init__(self, title, main_content, headings, meta_keywords):
        self.title = title
        self.main_content = main_content
        self.headings = headings
        self.meta_keywords = meta_keywords

@pytest.fixture(autouse=True)
def mock_scraper():
    """Mock the website scraper"""
    async def mock_scrape(*args, **kwargs):
        return MockScrapedContent(
            title=SAMPLE_WEBSITE_CONTENT["title"],
            main_content=SAMPLE_WEBSITE_CONTENT["main_content"],
            headings=SAMPLE_WEBSITE_CONTENT["headings"],
            meta_keywords=SAMPLE_WEBSITE_CONTENT["meta_keywords"]
        )
    
    with patch('chains.business_summarizer.scrape_website', new=AsyncMock(side_effect=mock_scrape)) as mock:
        yield mock

@pytest.fixture(autouse=True)
def mock_chain():
    """Mock the LangChain components"""
    async def mock_ainvoke(input_dict):
        return SAMPLE_SUMMARY

    mock_chain = AsyncMock()
    mock_chain.ainvoke = AsyncMock(side_effect=mock_ainvoke)

    # Mock the chain property
    with patch.object(BusinessSummarizer, 'chain', new_callable=PropertyMock) as mock_chain_property:
        mock_chain_property.return_value = mock_chain
        yield mock_chain

@pytest.mark.asyncio
async def test_process_url_success(mock_scraper, mock_chain):
    """Test successful processing of a URL"""
    summarizer = BusinessSummarizer()
    result = await summarizer.process_url("https://example.com")
    
    assert result["url"] == "https://example.com"
    assert result["scraped_content"]["title"] == SAMPLE_WEBSITE_CONTENT["title"]
    assert result["scraped_content"]["content"] == SAMPLE_WEBSITE_CONTENT["main_content"]
    assert result["scraped_content"]["headings"] == SAMPLE_WEBSITE_CONTENT["headings"]
    assert result["scraped_content"]["meta_keywords"] == SAMPLE_WEBSITE_CONTENT["meta_keywords"]
    assert isinstance(result["business_summary"], str)
    assert len(result["business_summary"]) > 0

@pytest.mark.asyncio
async def test_process_url_with_js(mock_scraper, mock_chain):
    """Test processing with JavaScript enabled"""
    summarizer = BusinessSummarizer()
    await summarizer.process_url("https://example.com", use_js=True)
    
    # Verify scraper was called with JavaScript enabled
    mock_scraper.assert_called_once_with("https://example.com", use_js=True)

@pytest.mark.asyncio
async def test_process_url_scraper_error(mock_scraper, mock_chain):
    """Test handling of scraper errors"""
    mock_scraper.side_effect = Exception("Failed to scrape website")
    
    summarizer = BusinessSummarizer()
    with pytest.raises(Exception) as exc_info:
        await summarizer.process_url("https://example.com")
    
    assert "Failed to scrape website" in str(exc_info.value)

@pytest.mark.asyncio
async def test_process_url_empty_content(mock_scraper, mock_chain):
    """Test handling of empty website content"""
    async def mock_empty_scrape(*args, **kwargs):
        return MockScrapedContent(
            title="",
            main_content="",
            headings=[],
            meta_keywords=[]
        )
    
    mock_scraper.side_effect = mock_empty_scrape
    
    summarizer = BusinessSummarizer()
    result = await summarizer.process_url("https://example.com")
    
    assert result["scraped_content"]["title"] == ""
    assert result["scraped_content"]["content"] == ""
    assert result["scraped_content"]["headings"] == []
    assert result["scraped_content"]["meta_keywords"] == []
    assert isinstance(result["business_summary"], str)

@pytest.mark.asyncio
async def test_process_url_none_values(mock_scraper, mock_chain):
    """Test handling of None values in scraped content"""
    async def mock_none_scrape(*args, **kwargs):
        return MockScrapedContent(
            title=None,
            main_content=None,
            headings=None,
            meta_keywords=None
        )
    
    mock_scraper.side_effect = mock_none_scrape
    
    summarizer = BusinessSummarizer()
    result = await summarizer.process_url("https://example.com")
    
    # Verify that None values are handled gracefully
    assert result["scraped_content"]["title"] == ""
    assert result["scraped_content"]["content"] == ""
    assert result["scraped_content"]["headings"] == []
    assert result["scraped_content"]["meta_keywords"] == []

@pytest.mark.asyncio
async def test_summary_generation(mock_scraper, mock_chain):
    """Test the summary generation specifically"""
    summarizer = BusinessSummarizer()
    result = await summarizer.process_url("https://example.com")
    
    assert result["business_summary"] == SAMPLE_SUMMARY
    assert isinstance(result["business_summary"], str)
    assert len(result["business_summary"]) > 0

if __name__ == "__main__":
    pytest.main(["-v", __file__]) 