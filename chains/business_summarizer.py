from langchain_core.prompts import PromptTemplate
from langchain_openai import ChatOpenAI
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnablePassthrough
import sys
from pathlib import Path

# Add the project root to Python path
project_root = str(Path(__file__).parent.parent)
if project_root not in sys.path:
    sys.path.append(project_root)

from tools.scraper import scrape_website
import asyncio
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class BusinessSummarizer:
    def __init__(self):
        # Initialize the GPT-4O Mini model
        self.llm = ChatOpenAI(
            model="gpt-4o-mini-2024-07-18",
            temperature=0.2
        )
        
        # Create the prompt template for business summarization
        self.summary_prompt = PromptTemplate(
            input_variables=["title", "content", "headings"],
            template="""Based on the following website content, provide a clear and concise description of what this business does.
            Focus on their main products, services, or activities.

            Website Title: {title}
            Main Headings: {headings}
            Content: {content}

            Write a 2-3 sentence summary that clearly describes what this business does. 
            Focus on their core business activities and industry.
            Do not include marketing language or subjective claims.
            """
        )
        
        # Create the chain using the new LangChain v0.3 syntax
        self._chain = None
    
    @property
    def chain(self):
        if self._chain is None:
            self._chain = (
                RunnablePassthrough() 
                | self.summary_prompt 
                | self.llm 
                | StrOutputParser()
            )
        return self._chain
    
    async def process_url(self, url: str, use_js: bool = False) -> dict:
        """
        Process a URL to generate a business description.
        
        Args:
            url (str): The website URL to process
            use_js (bool): Whether to use JavaScript rendering
            
        Returns:
            dict: Contains the original scraped content and the generated summary
        """
        try:
            # Scrape the website
            logger.info(f"Scraping website: {url}")
            scrape_result = await scrape_website(url, use_js=use_js)
            
            # Handle None values and prepare content for summarization
            title = scrape_result.title or ""
            content = scrape_result.main_content or ""
            headings = scrape_result.headings or []
            meta_keywords = scrape_result.meta_keywords or []
            
            # Prepare the content for summarization
            content_for_summary = {
                "title": title,
                "content": content[:4000],  # Limit content length
                "headings": " | ".join(headings[:10])  # Take first 10 headings
            }
            
            # Generate the summary using the new chain syntax
            logger.info("Generating business summary")
            summary_result = await self.chain.ainvoke(content_for_summary)
            
            return {
                "url": url,
                "scraped_content": {
                    "title": title,
                    "content": content,
                    "headings": headings,
                    "meta_keywords": meta_keywords
                },
                "business_summary": summary_result.strip()
            }
            
        except Exception as e:
            logger.error(f"Error processing URL {url}: {str(e)}")
            raise

async def test_summarizer():
    """Test function to demonstrate usage"""
    summarizer = BusinessSummarizer()
    test_url = "https://humblecafeny.com/"  # Replace with a real URL
    
    try:
        result = await summarizer.process_url(test_url)
        print("\nBusiness Summary:")
        print(result["business_summary"])
        print("\nScraped Content:")
        print(f"Title: {result['scraped_content']['title']}")
        print(f"Keywords: {result['scraped_content']['meta_keywords']}")
    except Exception as e:
        print(f"Error: {str(e)}")

if __name__ == "__main__":
    asyncio.run(test_summarizer()) 