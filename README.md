# Web Scraper with JavaScript Support

A robust web scraper that supports both static and JavaScript-rendered websites, built with Python, BeautifulSoup, and Playwright.

## Features

- Scrape static websites using BeautifulSoup
- Scrape JavaScript-rendered websites using Playwright
- Extract titles, main content, headings, and meta keywords
- Handle invalid URLs and errors gracefully
- Content caching to reduce redundant requests
- Comprehensive test suite

## Installation

1. Clone the repository:
```bash
git clone https://github.com/yourusername/web-scraper.git
cd web-scraper
```

2. Create and activate a virtual environment:
```bash
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Install Playwright browsers:
```bash
playwright install
```

## Usage

### Basic Usage

```python
import asyncio
from tools.scraper import scrape_website

async def main():
    # Scrape a static website
    result = await scrape_website("https://example.com", use_js=False)
    print(f"Title: {result.title}")
    print(f"Main content: {result.main_content}")

    # Scrape a JavaScript-rendered website
    result = await scrape_website("https://example.com", use_js=True)
    print(f"Title: {result.title}")
    print(f"Main content: {result.main_content}")

if __name__ == "__main__":
    asyncio.run(main())
```

### Testing

Run the test suite:
```bash
python -m pytest tests/test_scraper.py -v
```

Test on real websites:
```bash
python test_real_sites.py
```

## Project Structure

```
.
├── README.md
├── requirements.txt
├── test_real_sites.py
├── tests/
│   └── test_scraper.py
└── tools/
    └── scraper.py
```

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add some amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Acknowledgments

- [BeautifulSoup](https://www.crummy.com/software/BeautifulSoup/) for HTML parsing
- [Playwright](https://playwright.dev/) for JavaScript rendering
- [aiohttp](https://docs.aiohttp.org/) for async HTTP requests

# LangChain NAICS Classifier Starter

This is a beginner-friendly LangChain project to classify businesses based on website content using OpenAI and LangChain.

## Features

- Scrape business websites
- Summarize business activity
- Recommend NAICS codes using GPT-4 Turbo
- Built for fast iteration with Cursor

## Setup

1. Install dependencies:

```bash
pip install -r requirements.txt
```

2. Copy `.env.example` to `.env` and add your OpenAI key:

```env
OPENAI_API_KEY=your-key-here
```

3. Run the classifier:

```bash
python app.py
```

## File Structure

- `app.py` — main entry point
- `chains/` — LangChain LLM chains
- `tools/` — helper functions (e.g. scraper)

Great question — and yes, you can absolutely use OpenAI tools to **analyze a business's website** for classification purposes. While OpenAI doesn't offer a *turnkey solution*, you can build a strong pipeline using its APIs to **scrape + summarize + classify** a business site.

Here's how to do it:

---

## **How to Classify a Business Based on Its Website Using OpenAI**

### **1. Scrape or fetch website content**
You'll need the HTML or text content from:
- Homepage
- About Us
- Services or Products pages

Use tools like:
- `requests + BeautifulSoup` (Python) — for simple HTML scraping
- `playwright` or `puppeteer` — for rendering JS-heavy sites
- Commercial APIs (e.g., Diffbot, ScrapingBee, SerpAPI) — for scale or automation

---

### **2. Clean and structure the content**
Extract:
- Headings
- Paragraphs
- Lists of services
- Meta descriptions or schema if available

Then **summarize into a short business profile**, e.g.:
> "This company sells hydroponic gardening equipment and provides consulting to small commercial greenhouses."

---

### **3. Use GPT-4 Turbo to classify**
Send that business profile into GPT with a prompt like:

```python
openai.ChatCompletion.create(
  model="gpt-4-turbo",
  messages=[
    {"role": "system", "content": "You are an expert in industry classification. Based on the business description, recommend the most appropriate NAICS code."},
    {"role": "user", "content": "Business description: [insert summary from website]"}
  ]
)
```

You can also use the **function-calling reranker** we discussed earlier with NAICS candidates pulled from Pinecone.

---

### **4. (Optional): Add fallback for ambiguous sites**
If the site doesn't give clear info:
- Ask GPT to return "confidence: low"
- Prompt user for more info ("Please describe what your business primarily does.")

---

## Example Tool Flow:

1. User enters URL  
2. Tool scrapes site and extracts content  
3. Content is summarized into a business profile  
4. GPT matches that profile to a NAICS code  
5. Results shown with confidence + explanation

---

### Do any tools do this *out of the box*?
Not yet — but you can combine:
- **OpenAI GPT-4 Turbo** (for summarization + classification)
- **LangChain or LlamaIndex** (if you want structured orchestration)
- **Playwright or SerpAPI** (for site scraping)

to build a reliable, scalable solution for this use case — which is super useful in insurance, underwriting, or risk modeling.

---

