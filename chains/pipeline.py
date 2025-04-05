from langchain.chat_models import ChatOpenAI
from langchain.prompts import PromptTemplate
from langchain.chains import LLMChain, SimpleSequentialChain
from langchain.schema.output_parser import StrOutputParser

llm = ChatOpenAI(model="gpt-4-turbo", temperature=0.2)

# Chain 1: Summarize business from website text
summary_prompt = PromptTemplate(
    input_variables=["website_text"],
    template="""Summarize the type of business based on this website content:

{website_text}

Summary (1–2 sentences):
"""
)
summary_chain = LLMChain(llm=llm, prompt=summary_prompt, output_parser=StrOutputParser())

# Chain 2: Recommend NAICS code
naics_prompt = PromptTemplate(
    input_variables=["business_summary"],
    template="""You are an expert in NAICS classification. Based on the following business description, recommend the most appropriate NAICS code.

Business:
{business_summary}

Respond with:
- NAICS Code
- Industry Title
- Explanation
- Confidence (High / Medium / Low)
"""
)
naics_chain = LLMChain(llm=llm, prompt=naics_prompt, output_parser=StrOutputParser())

# Pipeline
pipeline = SimpleSequentialChain(
    chains=[summary_chain, naics_chain],
    verbose=True
)

def run_pipeline(website_text: str) -> str:
    return pipeline.run(website_text)