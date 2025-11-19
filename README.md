# NAICS Classifier Application

This project provides a tool to classify businesses based on their website content or description using the NAICS (North American Industry Classification System). It includes a web scraper, a classification engine using OpenAI and Pinecone, a FastAPI backend API, and a Next.js frontend.

## Project Structure

```
.
├── README.md             # This file
├── .env                  # Backend environment variables (needs to be created)
├── app.py                # FastAPI application entry point
├── requirements.txt      # Python backend dependencies
├── chains/               # LangChain implementation details
├── tools/                # Helper scripts (scraper, data processing)
├── tests/                # Python tests for the backend
├── frontend-next/        # Next.js frontend application
│   ├── README.md         # Frontend specific README
│   ├── package.json      # Frontend dependencies
│   ├── .env.local        # Frontend environment variables (optional)
│   └── ... (other Next.js files)
├── reference-docs/       # Folder for NAICS reference documents (e.g., PDF)
└── ... (other config files like .gitignore, pytest.ini)
```

## Backend Setup (FastAPI)

1.  **Clone the repository:**
    ```bash
    git clone https://github.com/K2-Insurance/naics-classifier-scrapper.git
    cd naics-classifier-scrapper
    ```

2.  **Create and activate a Python virtual environment:**
    ```bash
    python -m venv .venv
    source .venv/bin/activate  # On Windows use: .venv\Scripts\activate
    ```

3.  **Install Python dependencies:**
    ```bash
    pip install -r requirements.txt
    ```

4.  **Install Playwright browsers:**
    (Required for the web scraper if scraping JS-heavy sites)
    ```bash
    playwright install
    ```

5.  **Set up environment variables:**
    Create a `.env` file in the project root directory and add the necessary keys:
    ```env
    OPENAI_API_KEY=your_openai_api_key
    PINECONE_API_KEY=your_pinecone_api_key
    # Add any other required backend variables here
    ```

6.  **Run the FastAPI server:**
    ```bash
    uvicorn app:app --reload --port 8000
    ```
    The API will be available at `http://localhost:8000`.

## Frontend Setup (Next.js)

1.  **Navigate to the frontend directory:**
    ```bash
    cd frontend-next
    ```

2.  **Install Node.js dependencies:**
    ```bash
    npm install
    ```

3.  **Set up environment variables (Optional):**
    If the frontend needs to know the backend API URL explicitly (though it's often handled via proxy or relative paths), you can create a `.env.local` file in the `frontend-next` directory:
    ```env
    NEXT_PUBLIC_API_URL=http://localhost:8000
    ```
    *Note: The current setup uses a relative path `/api/classify` which Next.js proxies to the backend during development.*

4.  **Run the Next.js development server:**
    ```bash
    npm run dev
    ```
    The frontend will be available at `http://localhost:3000`.

## Running Tests (Backend)

1.  **Ensure you are in the project root directory** with the virtual environment activated.
2.  **Run pytest:**
    ```bash
    pytest tests/ -v
    ```

## Data Processing (Optional Initial Setup)

If you need to process the NAICS manual PDF to populate the Pinecone index:

1.  Place your NAICS manual PDF in the `reference-docs/` directory.
2.  Run the chunking script (verify the script name in `tools/`):
    ```bash
    # Example: python tools/process_naics_pdf.py
    ```
3.  Run the embedding creation script (verify the script name in `tools/`):
    ```bash
    # Example: python tools/create_embeddings.py
    ```

## Contributing

1.  Fork the repository.
2.  Create a feature branch (`git checkout -b feature/your-feature`).
3.  Commit your changes (`git commit -m 'Add some feature'`).
4.  Push to the branch (`git push origin feature/your-feature`).
5.  Open a Pull Request.

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

