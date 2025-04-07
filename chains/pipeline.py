import os
import logging
from typing import List, Dict, Any
from dotenv import load_dotenv

from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import StrOutputParser, JsonOutputParser
from pydantic import BaseModel, Field
from langchain_core.runnables import RunnablePassthrough

from pinecone import Pinecone

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# --- Initialization ---
load_dotenv()

# Check for necessary API keys
if not os.getenv("OPENAI_API_KEY"):
    raise ValueError("OPENAI_API_KEY not found in environment variables.")
if not os.getenv("PINECONE_API_KEY"):
    raise ValueError("PINECONE_API_KEY not found in environment variables.")
if not os.getenv("PINECONE_ENVIRONMENT"):
    raise ValueError("PINECONE_ENVIRONMENT not found in environment variables.")

# LLM and Embedding Models
llm = ChatOpenAI(model="gpt-4-turbo", temperature=0.1)
embedding_model = OpenAIEmbeddings(model="text-embedding-3-small")

# Pinecone Client
pc = Pinecone(api_key=os.getenv("PINECONE_API_KEY")) # Use environment directly if host not needed
pinecone_index_name = "naics-codes"

index = pc.Index(pinecone_index_name)

# Call the .names() method to get the list
list_result = pc.list_indexes()
existing_index_names = list_result.names()

# Check if names_attr is iterable before using 'in' (redundant now, but safe)
if not hasattr(existing_index_names, '__iter__'):
    raise TypeError(f"Could not retrieve an iterable list of index names. Got: {existing_index_names}")

if pinecone_index_name not in existing_index_names:
     raise ValueError(f"Pinecone index '{pinecone_index_name}' not found in list: {existing_index_names}")

logger.info("LangChain components, Embeddings, and Pinecone initialized.")

# --- Chain 1: Summarize Business (LCEL) ---
summary_prompt = PromptTemplate(
    input_variables=["website_text"],
    template="""Summarize the primary business activities described in this website content in 1-2 concise sentences:

{website_text}

Concise Summary:
"""
)
# Define summary chain using LCEL
summary_chain = summary_prompt | llm | StrOutputParser()

# --- Step 2: Embed & Search Pinecone ---
def search_pinecone(query_summary: str, top_k: int = 5) -> List[Dict[str, Any]]:
    """Embeds the summary and searches Pinecone for top_k similar NAICS codes."""
    try:
        logger.info(f"Embedding summary: {query_summary[:100]}...")
        query_embedding = embedding_model.embed_query(query_summary)
        
        logger.info(f"Querying Pinecone index '{pinecone_index_name}'...")
        results = index.query(
            vector=query_embedding,
            top_k=top_k,
            include_metadata=True
        )
        
        matches = []
        if results.matches:
            for match in results.matches:
                metadata = match.metadata or {}
                matches.append({
                    "id": match.id,
                    "score": match.score,
                    "naics_code": metadata.get('naics_code', 'N/A'),
                    "title": metadata.get('title', 'N/A'),
                    "description": metadata.get('description', 'N/A')
                    # Add other relevant metadata fields if present
                })
        logger.info(f"Found {len(matches)} matches in Pinecone.")
        return matches
    except Exception as e:
        logger.error(f"Error during Pinecone search: {e}", exc_info=True)
        # Depending on desired behavior, could return empty list or raise
        return [] 

# --- Chain 3: Re-rank and Format Output (LCEL) ---

# Define desired JSON output structure using Pydantic v2
class FinalClassification(BaseModel):
    naics_code: str = Field(description="The final selected 5- or 6-digit NAICS code.")
    title: str = Field(description="The official title for the selected NAICS code.")
    description: str = Field(description="The official description for the selected NAICS code.")
    confidence: str = Field(description="Confidence level (High, Medium, Low) based on the match quality.")
    explanation: str = Field(description="Brief explanation why this code was selected as the best fit for the business summary.")

# JsonOutputParser works with Pydantic v2 models
output_parser = JsonOutputParser(pydantic_object=FinalClassification)

rerank_prompt_template = PromptTemplate(
    template="""You are an expert NAICS classification assistant.
Review the business summary and the list of potentially relevant NAICS codes retrieved from a database search.
Your task is to select the *single best* NAICS code that most accurately represents the business summary and provide a justification.

Business Summary:
{business_summary}

Potential NAICS Codes (Code: Title - Description):
{pinecone_results_formatted}

Instructions:
1. Analyze the Business Summary carefully.
2. Compare the summary against each Potential NAICS Code's title and description.
3. Select the single most appropriate NAICS code.
4. Provide a brief explanation for your choice, referencing specifics from the summary and the chosen code's description.
5. Estimate a confidence level (High, Medium, or Low) based on how well the chosen code matches the summary.

{format_instructions}
""",
    input_variables=["business_summary", "pinecone_results_formatted"],
    partial_variables={"format_instructions": output_parser.get_format_instructions()}
)

# Define re-rank chain using LCEL
rerank_chain = rerank_prompt_template | llm | output_parser

# --- Main Pipeline Function ---
def run_classification_pipeline(input_text: str, is_description: bool) -> Dict[str, Any]:
    """Runs the full classification pipeline using LCEL."""
    try:
        print("--- Entering run_classification_pipeline ---")
        business_summary = ""
        if is_description:
            logger.info("Input is a direct description. Skipping summary step.")
            print("Pipeline: Input is direct description.")
            business_summary = input_text
        else:
            logger.info("Input is website text. Step 1: Invoking Summary Chain...")
            print("Pipeline: Invoking summary chain...")
            business_summary = summary_chain.invoke({"website_text": input_text}) 
            logger.info(f"Business Summary: {business_summary}")
            print(f"Pipeline: Summary Result: {business_summary}")

        logger.info("Step 2: Searching Pinecone (fetching more candidates)...")
        # Fetch more results initially to have alternatives
        initial_pinecone_matches = search_pinecone(business_summary, top_k=6)
        print(f"Pipeline: Initial Pinecone matches received (count: {len(initial_pinecone_matches)})")
        
        if not initial_pinecone_matches:
            logger.warning("No matches found in Pinecone. Returning error.")
            print("Pipeline: No Pinecone matches found.")
            return {"error": "Could not find relevant NAICS codes in the database for the summary."} 

        # Format only top 5 for the re-ranking prompt (as before)
        formatted_results_for_rerank = "\n".join([
            f"{match.get('naics_code', 'N/A')}: {match.get('title', 'N/A')} - {match.get('description', 'N/A')[:200]}..." 
            for match in initial_pinecone_matches[:5] # Only send top 5 to LLM
        ])
        logger.info(f"Formatted Pinecone Results for LLM:\n{formatted_results_for_rerank}")

        logger.info("Step 3: Invoking Re-rank Chain...")
        rerank_input = {
            "business_summary": business_summary,
            "pinecone_results_formatted": formatted_results_for_rerank # Use formatted top 5
        }
        best_match_result = rerank_chain.invoke(rerank_input)
        logger.info(f"Re-rank Chain Result (Best Match): {best_match_result}")
        print(f"Pipeline: Rerank result received: {best_match_result}") 

        if not isinstance(best_match_result, dict) or 'naics_code' not in best_match_result:
             logger.error(f"Re-rank chain did not return a valid dictionary. Type: {type(best_match_result)}, Value: {best_match_result}")
             return {"error": "Failed to parse the final classification result format."} 
        
        # Filter out the chosen best match from the initial list to get "other" matches
        best_naics_code = best_match_result.get('naics_code')
        other_matches = [ 
            match for match in initial_pinecone_matches 
            if match.get('naics_code') != best_naics_code 
        ][:3] # Limit to e.g., 3 other matches
        print(f"Pipeline: Other matches filtered (count: {len(other_matches)})")

        # Structure the final return value
        final_output = {
            "best_match": best_match_result,
            "other_matches": other_matches
        }
        print(f"Pipeline: Returning final structured output.")
        return final_output
        
    except Exception as e:
        logger.error(f"Critical error in classification pipeline: {e}", exc_info=True)
        print(f"Pipeline: CRITICAL ERROR: {e}")
        return {"error": f"An internal error occurred during the classification process: {e}"}