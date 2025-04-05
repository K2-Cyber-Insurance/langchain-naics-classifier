import asyncio
from tools.scraper import scrape_website

async def test_scraper():
    # Test static website (Wikipedia)
    print("\nTesting static website (Wikipedia):")
    result = await scrape_website("https://en.wikipedia.org/wiki/Python_(programming_language)", use_js=False)
    print(f"Title: {result.title}")
    print(f"Main content preview: {result.main_content[:200]}...")
    print(f"Headings: {result.headings[:5]}")
    print(f"Error: {result.error}")

    # Test JavaScript-rendered website (React.js)
    print("\nTesting JavaScript-rendered website (React.js):")
    result = await scrape_website("https://react.dev/", use_js=True)
    print(f"Title: {result.title}")
    print(f"Main content preview: {result.main_content[:200]}...")
    print(f"Headings: {result.headings[:5]}")
    print(f"Error: {result.error}")

    # Test invalid URL
    print("\nTesting invalid URL:")
    result = await scrape_website("not-a-valid-url")
    print(f"Title: {result.title}")
    print(f"Error: {result.error}")

if __name__ == "__main__":
    asyncio.run(test_scraper()) 