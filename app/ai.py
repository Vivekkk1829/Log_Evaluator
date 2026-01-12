from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import JsonOutputParser
from pydantic import BaseModel, Field
from typing import List
from app.config import settings

# 1. Setup the AI Model
# We use temperature=0.1 to make it very factual
llm = ChatGoogleGenerativeAI(
    model="gemini-flash-latest", # Keeping your chosen model
    google_api_key=settings.GEMINI_API_KEY,
    temperature=0.1
)

# 2. Define the Output Structure (The Contract)
# This ensures the AI always gives us valid JSON with these exact fields.
class AnalysisOutput(BaseModel):
    root_cause: str = Field(description="The technical explanation of the failure")
    suggested_actions: List[str] = Field(description="3 actionable steps to fix it")
    confidence: str = Field(description="HIGH, MEDIUM, or LOW")

# This parser automatically handles the "Return valid JSON" instruction
parser = JsonOutputParser(pydantic_object=AnalysisOutput)

# 3. Create the Prompt Template (With RAG History)
# We added a specific section for "HISTORY" that logic.py will fill in.
prompt_template = PromptTemplate(
    template="""
    Act as a Senior Site Reliability Engineer.
    
    CONTEXT - HISTORY OF SIMILAR PAST INCIDENTS:
    {history}

    CURRENT INCIDENT DETAILS:
    Project: {project}
    Service: {service}
    Error Message: "{error}"
    Occurrences: {count}

    Your goal:
    1. Identify the technical root cause.
    2. Suggest 3 specific, actionable commands or steps to fix it.
    3. Estimate your confidence level (HIGH/MEDIUM/LOW).
    
    CRITICAL INSTRUCTION:
    If the 'HISTORY' section contains a solution that worked before, you MUST reference it and prioritize that fix.

    {format_instructions}
    """,
    input_variables=["history", "project", "service", "error", "count"],
    partial_variables={"format_instructions": parser.get_format_instructions()}
)

# 4. Build the Chain (The Pipeline)
# Input -> Prompt -> Gemini -> JSON Parser -> Output
incident_chain = prompt_template | llm | parser

# 5. The Main Function
async def run_analysis_chain(data: dict, history_text: str = "No relevant history found."):
    """
    Executes the AI chain.
    - data: Dict containing project, service, error, count
    - history_text: The string of past solutions we retrieved from RAG
    """
    try:
        # We invoke the chain instead of the raw LLM
        return await incident_chain.ainvoke({
            "project": data['project'],
            "service": data['service'],
            "error": data['error'],
            "count": data['count'],
            "history": history_text
        })
    except Exception as e:
        print(f"❌ AI Chain Failed: {e}")
        return None