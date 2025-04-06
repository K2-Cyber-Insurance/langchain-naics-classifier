import os
from dotenv import load_dotenv
from pinecone import Pinecone
from openai import OpenAI
import json

def main():
    # Load environment variables
    load_dotenv()
    
    # Initialize OpenAI and Pinecone clients
    openai_client = OpenAI()
    pc = Pinecone(api_key=os.getenv("PINECONE_API_KEY"))
    
    # Connect to the index
    index = pc.Index("naics-codes")
    
    # Sample queries to test
    test_queries = [
        "A company that grows and sells corn",
        "A software development company that creates mobile apps",
        "A restaurant that serves pizza",
    ]
    
    # Function to create embedding
    def get_embedding(text):
        response = openai_client.embeddings.create(
            model="text-embedding-3-small",
            input=text
        )
        return response.data[0].embedding
    
    # Test each query
    for query in test_queries:
        print(f"\nQuery: {query}")
        print("-" * 50)
        
        # Get embedding for the query
        query_embedding = get_embedding(query)
        
        # Query Pinecone
        results = index.query(
            vector=query_embedding,
            top_k=3,
            include_metadata=True
        )
        
        # Print results
        for match in results.matches:
            print(f"\nNAICS Code: {match.metadata['naics_code']}")
            print(f"Title: {match.metadata['title']}")
            print(f"Score: {match.score:.4f}")
            print(f"Description: {match.metadata['description'][:200]}...")
            if match.metadata.get('has_cross_references'):
                print("(Has cross-references)")
            print("-" * 30)

if __name__ == "__main__":
    main() 