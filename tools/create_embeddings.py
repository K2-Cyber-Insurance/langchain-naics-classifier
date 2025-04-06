import os
import json
import logging
from typing import List, Dict
from datetime import datetime
from dotenv import load_dotenv
from pinecone import Pinecone, ServerlessSpec
from openai import OpenAI
import tqdm

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('embedding_creation.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class EmbeddingCreator:
    def __init__(self):
        load_dotenv()
        
        # Initialize OpenAI client
        self.openai_client = OpenAI()
        
        # Initialize Pinecone
        self.pc = Pinecone(api_key=os.getenv("PINECONE_API_KEY"))
        
        # Get or create index
        self.index_name = "naics-codes"
        if self.index_name not in self.pc.list_indexes().names():
            self.pc.create_index(
                name=self.index_name,
                dimension=1536,  # OpenAI embedding dimension
                metric="cosine",
                spec=ServerlessSpec(
                    cloud="aws",
                    region="us-east-1"
                )
            )
            logger.info(f"Created new Pinecone index: {self.index_name}")
        
        self.index = self.pc.Index(self.index_name)
        logger.info(f"Connected to Pinecone index: {self.index_name}")

    def create_embedding(self, text: str) -> List[float]:
        """Create an embedding for the given text using OpenAI."""
        try:
            response = self.openai_client.embeddings.create(
                model="text-embedding-3-small",
                input=text
            )
            return response.data[0].embedding
        except Exception as e:
            logger.error(f"Error creating embedding: {str(e)}")
            raise

    def process_chunks(self, chunks: List[Dict]) -> None:
        """Process chunks and store them in Pinecone."""
        logger.info(f"Processing {len(chunks)} chunks")
        
        # Prepare vectors for batch upload
        vectors = []
        successful = 0
        failed = 0
        
        for chunk in tqdm.tqdm(chunks, desc="Creating embeddings"):
            try:
                # Create embedding for the full text
                embedding = self.create_embedding(chunk['text'])
                
                # Prepare metadata
                metadata = {
                    'naics_code': chunk['naics_code'],
                    'title': chunk['title'],
                    'description': chunk['description'],
                    'has_cross_references': bool(chunk['cross_references'])
                }
                
                # Add to batch
                vectors.append({
                    'id': f"naics_{chunk['naics_code']}",
                    'values': embedding,
                    'metadata': metadata
                })
                successful += 1
                
            except Exception as e:
                logger.error(f"Error processing chunk {chunk['naics_code']}: {str(e)}")
                failed += 1
        
        # Upload to Pinecone in batches
        if vectors:
            try:
                # Pinecone has a limit of 100 vectors per upsert
                batch_size = 100
                for i in range(0, len(vectors), batch_size):
                    batch = vectors[i:i + batch_size]
                    self.index.upsert(vectors=batch)
                    logger.info(f"Uploaded batch {i//batch_size + 1} of {len(vectors)//batch_size + 1}")
                
                logger.info(f"Successfully uploaded {successful} vectors to Pinecone")
                if failed > 0:
                    logger.warning(f"Failed to process {failed} chunks")
            except Exception as e:
                logger.error(f"Error uploading to Pinecone: {str(e)}")
        else:
            logger.warning("No vectors to upload")

def main():
    creator = EmbeddingCreator()
    
    # Process all JSON files in the chunking_results directory
    results_dir = "chunking_results"
    if not os.path.exists(results_dir):
        logger.error(f"Directory {results_dir} does not exist")
        return
    
    # Find the most recent chunks file
    json_files = [f for f in os.listdir(results_dir) if f.endswith('_chunks.json')]
    if not json_files:
        logger.warning(f"No JSON files found in {results_dir}")
        return
    
    # Sort files by modification time and get the most recent one
    json_files.sort(key=lambda x: os.path.getmtime(os.path.join(results_dir, x)), reverse=True)
    most_recent_file = json_files[0]
    logger.info(f"Processing most recent file: {most_recent_file}")
    
    try:
        file_path = os.path.join(results_dir, most_recent_file)
        logger.info(f"Loading chunks from {file_path}")
        
        # Load chunks
        with open(file_path, 'r', encoding='utf-8') as f:
            try:
                chunks = json.load(f)
                if not isinstance(chunks, list):
                    logger.error("Invalid JSON format: expected a list of chunks")
                    return
                logger.info(f"Successfully loaded {len(chunks)} chunks")
            except json.JSONDecodeError as e:
                logger.error(f"Error decoding JSON: {str(e)}")
                return
        
        # Process chunks
        creator.process_chunks(chunks)
        
        logger.info(f"Successfully processed {most_recent_file}")
        
    except Exception as e:
        logger.error(f"Error processing {most_recent_file}: {str(e)}")

if __name__ == "__main__":
    main() 