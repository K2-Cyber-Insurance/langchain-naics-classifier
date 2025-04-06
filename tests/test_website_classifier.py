import pytest
from unittest.mock import AsyncMock, patch
from chains.website_classifier import WebsiteClassifier

pytest_plugins = "pytest_asyncio"
pytestmark = pytest.mark.asyncio(scope="function")

# Sample data for testing
SAMPLE_SUMMARY_RESULT = {
    "url": "https://example.com",
    "scraped_content": {
        "title": "Test Company",
        "content": "A software company",
        "headings": ["About Us"],
        "meta_keywords": ["software"]
    },
    "business_summary": "Test Company is a software development company."
}

SAMPLE_NAICS_RESULT = {
    "matches": [
        {
            "naics_code": "511210",
            "title": "Software Publishers",
            "description": "This industry comprises establishments...",
            "similarity_score": 0.95,
            "has_cross_references": True
        }
    ],
    "query": "Test Company is a software development company."
}

class MockClientSession:
    def __init__(self, response_data):
        self.response_data = response_data

    def post(self, url, json):
        mock_response = AsyncMock()
        mock_response.__aenter__.return_value.json = AsyncMock(return_value=self.response_data)
        return mock_response

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        pass

@pytest.fixture
def mock_summarizer():
    """Mock the business summarizer"""
    with patch('chains.website_classifier.BusinessSummarizer') as mock:
        instance = AsyncMock()
        instance.process_url = AsyncMock(return_value=SAMPLE_SUMMARY_RESULT)
        mock.return_value = instance
        yield mock

@pytest.fixture
def mock_aiohttp_client():
    """Create a properly mocked aiohttp.ClientSession with nested async context managers"""
    return MockClientSession(SAMPLE_NAICS_RESULT)

async def test_classify_website_success(mock_summarizer, mock_aiohttp_client):
    """Test successful website classification"""
    with patch("aiohttp.ClientSession", return_value=mock_aiohttp_client):
        classifier = WebsiteClassifier()
        result = await classifier.classify_website("https://example.com")
    
    # Verify the summarizer was called correctly
    mock_summarizer.return_value.process_url.assert_awaited_once_with("https://example.com", use_js=False)
    
    # Verify the result
    assert result["url"] == "https://example.com"
    assert result["business_summary"] == SAMPLE_SUMMARY_RESULT["business_summary"]
    assert result["naics_matches"] == SAMPLE_NAICS_RESULT["matches"]

async def test_classify_website_with_js(mock_summarizer, mock_aiohttp_client):
    """Test classification with JavaScript enabled"""
    with patch("aiohttp.ClientSession", return_value=mock_aiohttp_client):
        classifier = WebsiteClassifier()
        result = await classifier.classify_website("https://example.com", use_js=True)
    
    mock_summarizer.return_value.process_url.assert_awaited_once_with(
        "https://example.com", 
        use_js=True
    )
    assert result["naics_matches"] == SAMPLE_NAICS_RESULT["matches"]

async def test_classify_website_summarizer_error(mock_summarizer):
    """Test handling of summarizer errors"""
    mock_summarizer.return_value.process_url.side_effect = Exception("Failed to summarize")
    
    # Create mock session (shouldn't be called)
    mock_session = MockClientSession(SAMPLE_NAICS_RESULT)

    with patch("aiohttp.ClientSession", return_value=mock_session):
        classifier = WebsiteClassifier()
        with pytest.raises(Exception) as exc_info:
            await classifier.classify_website("https://example.com")
    
    assert "Failed to summarize" in str(exc_info.value)

async def test_custom_naics_finder_url(mock_summarizer, mock_aiohttp_client):
    """Test using a custom NAICS finder URL"""
    custom_url = "http://custom-server:8000"
    
    with patch("aiohttp.ClientSession", return_value=mock_aiohttp_client):
        classifier = WebsiteClassifier(naics_finder_url=custom_url)
        result = await classifier.classify_website("https://example.com")

    # Verify the summarizer was called
    mock_summarizer.return_value.process_url.assert_awaited_once()
    assert result["naics_matches"] == SAMPLE_NAICS_RESULT["matches"]

if __name__ == "__main__":
    pytest.main(["-v", __file__]) 