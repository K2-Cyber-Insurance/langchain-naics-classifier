import os
import json
import re
from typing import List, Dict
import pdfplumber
from dotenv import load_dotenv
import logging
from datetime import datetime

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('chunking_test.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class ChunkingTester:
    def __init__(self):
        self.output_dir = "chunking_results"
        if not os.path.exists(self.output_dir):
            os.makedirs(self.output_dir)
        logger.info(f"Created output directory: {self.output_dir}")

    def extract_text_from_pdf(self, pdf_path: str) -> str:
        """Extract text from a PDF file using pdfplumber."""
        logger.info(f"Starting text extraction from {pdf_path}")
        text = ""
        try:
            with pdfplumber.open(pdf_path) as pdf:
                total_pages = len(pdf.pages)
                logger.info(f"PDF contains {total_pages} pages")
                
                for page_num, page in enumerate(pdf.pages, 1):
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
        
        # First, let's find all potential NAICS codes to see what we might be missing
        all_codes = re.findall(r'^\d{6}\s+', text, re.MULTILINE)
        logger.info(f"Found {len(all_codes)} potential NAICS codes in text")
        
        # More flexible pattern to match NAICS entries
        pattern = r"""
            ^(\d{6})\s+([^\n]+)  # NAICS code and title
            \n
            (.*?)  # Description (any text until next section)
            (?:
                \n
                (?:Cross-References|See also)[^\n]*\n  # Cross-references header
                (.*?)  # Cross-references content
            )?
            (?=\n\d{6}|\Z)  # Lookahead for next NAICS code or end of text
        """
        
        chunks = []
        matches = list(re.finditer(pattern, text, re.VERBOSE | re.MULTILINE | re.DOTALL))
        logger.info(f"Found {len(matches)} complete NAICS entries")
        
        # Log any codes that were found but not matched
        matched_codes = {m.group(1) for m in matches}
        unmatched_codes = [code.strip() for code in all_codes if code.strip() not in matched_codes]
        if unmatched_codes:
            logger.warning(f"Found {len(unmatched_codes)} NAICS codes that didn't match the complete pattern: {unmatched_codes[:5]}...")
            # Log the context around the first few unmatched codes
            for code in unmatched_codes[:3]:
                code_pattern = f"^{code}[^\n]*\n.*?(?=\n\d{{6}}|\Z)"
                context = re.search(code_pattern, text, re.MULTILINE | re.DOTALL)
                if context:
                    logger.warning(f"Context for unmatched code {code}:\n{context.group(0)[:200]}...")
        
        for match_num, match in enumerate(matches, 1):
            try:
                naics_code = match.group(1)
                title = match.group(2).strip()
                description = match.group(3).strip()
                cross_ref = match.group(4).strip() if match.group(4) else ""
                
                # Clean up the description and cross-references
                description = re.sub(r'\s+', ' ', description).strip()
                cross_ref = re.sub(r'\s+', ' ', cross_ref).strip()
                
                # Format the cross-references with bullet points
                if cross_ref:
                    cross_ref = re.sub(r'•\s*', '\n• ', cross_ref)
                
                chunk = {
                    'naics_code': naics_code,
                    'title': title,
                    'description': description,
                    'cross_references': cross_ref,
                    'text': f"NAICS Code: {naics_code}\nTitle: {title}\nDescription: {description}\nCross-References: {cross_ref}"
                }
                chunks.append(chunk)
                logger.debug(f"Processed match {match_num}: NAICS {naics_code} - {title}")
            except Exception as e:
                logger.error(f"Error processing match {match_num}: {str(e)}")
        
        logger.info(f"Successfully created {len(chunks)} chunks")
        return chunks

    def save_results(self, filename: str, text: str, chunks: List[Dict]) -> None:
        """Save the extracted text and chunks to files."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        base_filename = os.path.splitext(os.path.basename(filename))[0]
        
        # Save extracted text
        text_file = os.path.join(self.output_dir, f"{base_filename}_{timestamp}_text.txt")
        with open(text_file, 'w', encoding='utf-8') as f:
            f.write(text)
        logger.info(f"Saved extracted text to {text_file}")
        
        # Save chunks
        chunks_file = os.path.join(self.output_dir, f"{base_filename}_{timestamp}_chunks.json")
        with open(chunks_file, 'w', encoding='utf-8') as f:
            json.dump(chunks, f, indent=2, ensure_ascii=False)
        logger.info(f"Saved chunks to {chunks_file}")
        
        # Save summary
        summary_file = os.path.join(self.output_dir, f"{base_filename}_{timestamp}_summary.txt")
        with open(summary_file, 'w', encoding='utf-8') as f:
            f.write(f"PDF Processing Summary\n")
            f.write(f"====================\n\n")
            f.write(f"File: {filename}\n")
            f.write(f"Total characters extracted: {len(text)}\n")
            f.write(f"Total chunks created: {len(chunks)}\n\n")
            f.write("NAICS Codes Found:\n")
            for chunk in chunks:
                f.write(f"\nNAICS {chunk['naics_code']}: {chunk['title']}\n")
                f.write(f"Description: {chunk['description'][:200]}...\n")
                if chunk['cross_references']:
                    f.write(f"Cross-References: {chunk['cross_references'][:200]}...\n")
        logger.info(f"Saved summary to {summary_file}")

def main():
    tester = ChunkingTester()
    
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
    
    for filename in pdf_files:
        try:
            pdf_path = os.path.join(pdf_dir, filename)
            logger.info(f"\nProcessing {filename}...")
            
            # Extract text
            text = tester.extract_text_from_pdf(pdf_path)
            
            # Split into chunks
            chunks = tester.split_into_chunks(text)
            
            # Save results
            tester.save_results(filename, text, chunks)
            
            logger.info(f"Successfully processed {filename}")
            
        except Exception as e:
            logger.error(f"Error processing {filename}: {str(e)}")

if __name__ == "__main__":
    main() 