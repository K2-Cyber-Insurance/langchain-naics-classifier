from typing import List, Dict
import aiohttp
import logging
from .business_summarizer import BusinessSummarizer

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class WebsiteClassifier:
    def __init__(self, naics_finder_url: str = "http://localhost:8000"):
        self.summarizer = BusinessSummarizer()
        self.naics_finder_url = naics_finder_url.rstrip('/')
    
    async def classify_website(self, url: str, use_js: bool = False) -> Dict:
        """
        Process a website URL to generate a business description and find matching NAICS codes.
        
        Args:
            url (str): The website URL to process
            use_js (bool): Whether to use JavaScript rendering
            
        Returns:
            dict: Contains the original content, summary, and NAICS matches
        """
        try:
            # First, get the website summary
            logger.info(f"Processing website: {url}")
            summary_result = await self.summarizer.process_url(url, use_js=use_js)
            
            # Use the summary to find NAICS codes
            logger.info("Finding NAICS codes for business summary")
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"{self.naics_finder_url}/find_naics",
                    json={
                        "description": summary_result["business_summary"],
                        "top_k": 5  # Limit to top 5 matches
                    }
                ) as response:
                    naics_result = await response.json()
            
            # Combine results
            return {
                "url": url,
                "scraped_content": summary_result["scraped_content"],
                "business_summary": summary_result["business_summary"],
                "naics_matches": naics_result["matches"]
            }
            
        except Exception as e:
            logger.error(f"Error classifying website {url}: {str(e)}")
            raise

async def test_classifier():
    """Test function to demonstrate usage"""
    classifier = WebsiteClassifier()
    test_url = "https://example.com"  # Replace with a real URL
    
    try:
        result = await classifier.classify_website(test_url)
        print("\nBusiness Summary:")
        print(result["business_summary"])
        print("\nNAICS Matches:")
        for match in result["naics_matches"]:
            print(f"\nNAICS Code: {match['naics_code']}")
            print(f"Title: {match['title']}")
            print(f"Similarity Score: {match['similarity_score']:.3f}")
    except Exception as e:
        print(f"Error: {str(e)}")

if __name__ == "__main__":
    import asyncio
    asyncio.run(test_classifier()) 