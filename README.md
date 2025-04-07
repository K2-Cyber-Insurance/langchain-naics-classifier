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

# LangChain NAICS Classifier

A tool for processing NAICS (North American Industry Classification System) codes and classifying businesses using OpenAI embeddings and Pinecone vector search.

## Features

- Web scraping with JavaScript support
- PDF processing of NAICS manual
- Text chunking and embedding generation
- Vector search for NAICS code classification
- FastAPI frontend for testing

## Components

### Web Scraper
- Scrape static and JavaScript-rendered websites
- Extract titles, main content, headings, and meta keywords
- Handle invalid URLs and errors gracefully
- Content caching to reduce redundant requests

### NAICS Processing
- Extract text from NAICS manual PDF
- Chunk text into individual NAICS code entries
- Process descriptions and cross-references
- Generate embeddings using OpenAI
- Store vectors in Pinecone for similarity search

## Installation

1. Clone the repository:
```bash
git clone https://github.com/K2-Insurance/naics-classifier-scrapper.git
cd naics-classifier-scrapper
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

5. Set up environment variables in `.env`:
```env
OPENAI_API_KEY=your_openai_api_key
PINECONE_API_KEY=your_pinecone_api_key
```

## Usage

### Processing NAICS Manual

1. Place your NAICS manual PDF in the `reference-docs` directory

2. Process the PDF and create chunks:
```bash
python tools/test_chunking.py
```

3. Create embeddings and store in Pinecone:
```bash
python tools/create_embeddings.py
```

4. Test the embeddings:
```bash
python tools/test_query.py
```

### Web Scraping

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
python -m pytest tests/ -v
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
├── tools/
│   ├── scraper.py
│   ├── pdf_processor.py
│   ├── test_chunking.py
│   ├── create_embeddings.py
│   └── test_query.py
├── tests/
│   ├── test_scraper.py
│   └── test_pdf_processor.py
├── frontend/
│   ├── app.py
│   ├── templates/
│   └── static/
└── reference-docs/    # Place NAICS manual PDF here
```

## Development Workflow

1. **PDF Processing**
   - Place NAICS manual in `reference-docs/`
   - Run chunking script to extract and structure content
   - Review chunks in `chunking_results/` directory

2. **Embedding Creation**
   - Run embedding script to process chunks
   - Vectors are stored in Pinecone index
   - Test queries to verify embedding quality

3. **Web Scraping**
   - Use scraper to get business descriptions
   - Process content for classification
   - Match against NAICS embeddings

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add some amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Acknowledgments

- [OpenAI](https://openai.com/) for embeddings generation
- [Pinecone](https://www.pinecone.io/) for vector search
- [BeautifulSoup](https://www.crummy.com/software/BeautifulSoup/) for HTML parsing
- [Playwright](https://playwright.dev/) for JavaScript rendering
- [PDFPlumber](https://github.com/jsvine/pdfplumber) for PDF text extraction

