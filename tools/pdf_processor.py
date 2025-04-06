import os
import re
import logging
from typing import List, Dict, Optional
import pdfplumber
from dotenv import load_dotenv
import openai
from pinecone import Pinecone
from tqdm import tqdm
from datetime import datetime

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('pdf_processing.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv()

class PDFProcessor:
    def __init__(self):
        self.openai_client = openai.OpenAI(api_key=os.getenv('OPENAI_API_KEY'))
        self.pinecone_client = Pinecone(api_key=os.getenv('PINCONE_API_KEY'))
        self.index = self.pinecone_client.Index(os.getenv('PINCONE_ENVIRONMENT'))
        logger.info("PDFProcessor initialized with OpenAI and Pinecone clients")

    def extract_text_from_pdf(self, pdf_path: str) -> str:
        """Extract text from a PDF file using pdfplumber."""
        logger.info(f"Starting text extraction from {pdf_path}")
        text = ""
        try:
            with pdfplumber.open(pdf_path) as pdf:
                total_pages = len(pdf.pages)
                logger.info(f"PDF contains {total_pages} pages")
                
                for page_num, page in enumerate(tqdm(pdf.pages, desc="Extracting pages", total=total_pages), 1):
                    # Extract text with layout preservation
                    page_text = page.extract_text(x_tolerance=3, y_tolerance=3)
                    if page_text:
                        text += page_text + "\n"
                        logger.debug(f"Extracted {len(page_text)} characters from page {page_num}")
                    
                    # Extract tables if present
                    tables = page.extract_tables()
                    if tables:
                        logger.info(f"Found {len(tables)} tables on page {page_num}")
                        for table_num, table in enumerate(tables, 1):
                            table_text = ""
                            for row in table:
                                table_text += " | ".join(str(cell) for cell in row if cell) + "\n"
                            text += table_text
                            logger.debug(f"Extracted table {table_num} with {len(table)} rows")
            
            logger.info(f"Successfully extracted {len(text)} characters from PDF")
            return text
        except Exception as e:
            logger.error(f"Error extracting text from PDF: {str(e)}")
            raise

    def split_into_chunks(self, text: str) -> List[Dict]:
        """Split text into logical chunks containing NAICS codes and descriptions."""
        logger.info("Starting text chunking process")
        # Pattern to match NAICS codes and their descriptions
        pattern = r'(?:NAICS\s+)?(\d{2,6})\s*[-–]?\s*([^\n]+?)(?:\n(?:Cross-References?|See also):\s*([^\n]+))?'
        
        chunks = []
        matches = list(re.finditer(pattern, text, re.IGNORECASE))
        logger.info(f"Found {len(matches)} potential NAICS code matches")
        
        for match_num, match in enumerate(tqdm(matches, desc="Processing matches"), 1):
            try:
                naics_code = match.group(1)
                description = match.group(2).strip()
                cross_ref = match.group(3).strip() if match.group(3) else ""
                
                # Clean up the description
                description = re.sub(r'\s+', ' ', description).strip()
                
                chunk = {
                    'naics_code': naics_code,
                    'description': description,
                    'cross_references': cross_ref,
                    'text': f"NAICS Code: {naics_code}\nDescription: {description}\nCross-References: {cross_ref}"
                }
                chunks.append(chunk)
                logger.debug(f"Processed match {match_num}: NAICS {naics_code}")
            except Exception as e:
                logger.error(f"Error processing match {match_num}: {str(e)}")
        
        logger.info(f"Successfully created {len(chunks)} chunks")
        return chunks

    def create_embeddings(self, chunks: List[Dict]) -> None:
        """Create embeddings for each chunk and store in Pinecone."""
        logger.info(f"Starting embedding creation for {len(chunks)} chunks")
        successful = 0
        failed = 0
        
        for chunk in tqdm(chunks, desc="Creating embeddings"):
            try:
                # Create embedding using OpenAI
                response = self.openai_client.embeddings.create(
                    model="text-embedding-3-small",
                    input=chunk['text']
                )
                
                # Store in Pinecone
                self.index.upsert(
                    vectors=[{
                        'id': f"naics_{chunk['naics_code']}",
                        'values': response.data[0].embedding,
                        'metadata': {
                            'naics_code': chunk['naics_code'],
                            'description': chunk['description'],
                            'cross_references': chunk['cross_references']
                        }
                    }]
                )
                successful += 1
                logger.debug(f"Successfully processed NAICS code: {chunk['naics_code']}")
            except Exception as e:
                failed += 1
                logger.error(f"Error processing NAICS code {chunk['naics_code']}: {str(e)}")
        
        logger.info(f"Embedding creation complete. Successful: {successful}, Failed: {failed}")

def process_pdf(pdf_path: str) -> Optional[Dict]:
    """Process a single PDF file and return statistics."""
    processor = PDFProcessor()
    stats = {
        'filename': os.path.basename(pdf_path),
        'start_time': datetime.now(),
        'chunks_created': 0,
        'embeddings_created': 0,
        'errors': []
    }
    
    try:
        logger.info(f"Starting processing of {pdf_path}")
        
        # Extract text
        text = processor.extract_text_from_pdf(pdf_path)
        
        # Split into chunks
        chunks = processor.split_into_chunks(text)
        stats['chunks_created'] = len(chunks)
        
        # Create embeddings
        processor.create_embeddings(chunks)
        stats['embeddings_created'] = len(chunks)
        
        stats['end_time'] = datetime.now()
        stats['duration'] = stats['end_time'] - stats['start_time']
        logger.info(f"Successfully completed processing of {pdf_path}")
        return stats
        
    except Exception as e:
        stats['errors'].append(str(e))
        logger.error(f"Error processing {pdf_path}: {str(e)}")
        return stats

def main():
    logger.info("Starting PDF processing batch")
    
    # Process all PDFs in the reference-docs directory
    pdf_dir = "reference-docs"
    if not os.path.exists(pdf_dir):
        logger.error(f"Directory {pdf_dir} does not exist")
        return
    
    pdf_files = [f for f in os.listdir(pdf_dir) if f.endswith('.pdf')]
    if not pdf_files:
        logger.warning(f"No PDF files found in {pdf_dir}")
        return
    
    logger.info(f"Found {len(pdf_files)} PDF files to process")
    results = []
    
    for filename in pdf_files:
        pdf_path = os.path.join(pdf_dir, filename)
        result = process_pdf(pdf_path)
        if result:
            results.append(result)
    
    # Print summary
    logger.info("\nProcessing Summary:")
    for result in results:
        logger.info(f"\nFile: {result['filename']}")
        logger.info(f"Duration: {result['duration']}")
        logger.info(f"Chunks created: {result['chunks_created']}")
        logger.info(f"Embeddings created: {result['embeddings_created']}")
        if result['errors']:
            logger.error(f"Errors: {len(result['errors'])}")
            for error in result['errors']:
                logger.error(f"- {error}")

if __name__ == "__main__":
    main() 