from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, validator
from typing import Optional, Dict, Any, List

from tools.scraper import scrape_website, ScrapedContent
from chains.pipeline import run_classification_pipeline

app = FastAPI(
    title="NAICS Code Finder API",
    description="API to classify businesses based on website URL or description.",
    version="1.0.0"
)

class ClassifyRequest(BaseModel):
    url: Optional[str] = None
    description: Optional[str] = None

    # Temporarily remove the validator to isolate the issue
    # @validator('url', always=True)
    # def check_url_or_description(cls, v, values):
    #     if not v and not values.get('description'):
    #         raise ValueError('Either url or description must be provided')
    #     if v and values.get('description'):
    #         raise ValueError('Provide either url or description, not both')
    #     return v

# Model for a single NAICS match (used in both best and others)
class NAICSMatchOutput(BaseModel):
    naics_code: str
    title: str
    description: str
    # Include score for other matches, confidence/explanation for best
    similarity_score: Optional[float] = None 
    confidence: Optional[str] = None
    explanation: Optional[str] = None

# Updated response model for the API endpoint
class ApiClassificationResponse(BaseModel):
    best_match: NAICSMatchOutput
    other_matches: List[NAICSMatchOutput]

@app.post("/api/classify")
async def classify_business(request: ClassifyRequest) -> Dict[str, Any]:
    """Receives a URL or business description and returns the NAICS classification."""
    
    # Re-implement validation logic inside the endpoint
    if not request.url and not request.description:
        raise HTTPException(status_code=400, detail='Either url or description must be provided')
    if request.url and request.description:
        raise HTTPException(status_code=400, detail='Provide either url or description, not both')
        
    input_text = ""
    is_input_description = False
    try:
        # Now proceed with the logic, knowing one field is valid
        if request.url:
            if not request.url.startswith(("http://", "https://")):
                raise HTTPException(status_code=400, detail="Invalid URL format. Must start with http:// or https://")
            
            print(f"Scraping URL: {request.url}") 
            scraped_data: ScrapedContent = await scrape_website(request.url) 
            if scraped_data.error:
                raise HTTPException(status_code=404, detail=f"Scraping failed: {scraped_data.error}")
            input_text = scraped_data.main_content
            if not input_text:
                 raise HTTPException(status_code=404, detail="Could not scrape any main text content from the provided URL.")
        elif request.description:
            input_text = request.description
            is_input_description = True # Set flag for description input

        print(f"Running classification pipeline (is_description={is_input_description}) with text (length: {len(input_text)})...")
        pipeline_result = run_classification_pipeline(input_text, is_description=is_input_description)
        print(f"Raw pipeline result received in endpoint: Type={type(pipeline_result)}, Value={pipeline_result}")
        
        if isinstance(pipeline_result, dict) and 'error' in pipeline_result:
             raise HTTPException(status_code=500, detail=pipeline_result['error']) 

        # Check if the expected structure is returned
        if isinstance(pipeline_result, dict) and "best_match" in pipeline_result and "other_matches" in pipeline_result:
            print("Pipeline returned structured dict, attempting to return it.")
            # FastAPI will implicitly validate against ApiClassificationResponse if type hint is updated
            # Or we can just return the dict as is
            return pipeline_result 
        else:
             print(f"Unexpected result format from pipeline: {pipeline_result}")
             raise HTTPException(status_code=500, detail="Pipeline returned an unexpected result format.")

    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        print(f"Error during classification: {e}")
        raise HTTPException(status_code=500, detail=f"An unexpected error occurred: {e}")

if __name__ == "__main__":
    import uvicorn
    print("Starting Uvicorn server for local testing...")
    uvicorn.run(app, host="127.0.0.1", port=8000)