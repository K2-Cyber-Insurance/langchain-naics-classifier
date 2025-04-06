from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Dict
import os
from dotenv import load_dotenv
from pinecone import Pinecone
from openai import OpenAI
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('naics_finder.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv()

# Initialize FastAPI app
app = FastAPI(
    title="NAICS Finder API",
    description="API for finding NAICS codes based on business descriptions",
    version="1.0.0"
)

# Initialize clients
openai_client = OpenAI()
pc = Pinecone(api_key=os.getenv("PINECONE_API_KEY"))
index = pc.Index("naics-codes")

class QueryRequest(BaseModel):
    description: str
    top_k: int = 10

class NAICSMatch(BaseModel):
    naics_code: str
    title: str
    description: str
    similarity_score: float
    has_cross_references: bool

class QueryResponse(BaseModel):
    matches: List[NAICSMatch]
    query: str

def create_embedding(text: str) -> List[float]:
    """Create an embedding for the given text using OpenAI."""
    try:
        response = openai_client.embeddings.create(
            model="text-embedding-3-small",
            input=text
        )
        return response.data[0].embedding
    except Exception as e:
        logger.error(f"Error creating embedding: {str(e)}")
        raise HTTPException(status_code=500, detail="Error creating embedding")

@app.post("/find_naics", response_model=QueryResponse)
async def find_naics(request: QueryRequest) -> QueryResponse:
    """
    Find the most similar NAICS codes for a given business description.
    
    Parameters:
    - description: Business description to classify
    - top_k: Number of results to return (default: 10)
    
    Returns:
    - List of matching NAICS codes with similarity scores
    """
    try:
        # Create embedding for the query
        query_embedding = create_embedding(request.description)
        
        # Query Pinecone
        results = index.query(
            vector=query_embedding,
            top_k=request.top_k,
            include_metadata=True
        )
        
        # Format results
        matches = []
        for match in results.matches:
            naics_match = NAICSMatch(
                naics_code=match.metadata['naics_code'],
                title=match.metadata['title'],
                description=match.metadata['description'],
                similarity_score=float(match.score),
                has_cross_references=match.metadata.get('has_cross_references', False)
            )
            matches.append(naics_match)
        
        return QueryResponse(
            matches=matches,
            query=request.description
        )
        
    except Exception as e:
        logger.error(f"Error processing request: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000) 