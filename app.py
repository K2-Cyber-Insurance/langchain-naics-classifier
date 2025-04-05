from tools.scraper import scrape_website_text
from chains.pipeline import run_pipeline

# Example usage
if __name__ == "__main__":
    url = input("Enter a business website URL: ")
    site_text = scrape_website_text(url)
    result = run_pipeline(site_text)
    print("\n=== Classification Result ===")
    print(result)