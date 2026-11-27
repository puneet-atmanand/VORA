import asyncio
import sys
import traceback
from agents.agents import run_validation_pipeline
from models.state import AgentState
from config import settings

async def main():
    state = AgentState(company_name="TestCo", description="AI analytics", industry="Tech")
    try:
        res = await run_validation_pipeline(state)
        print("Final Viability Score:", res.viability_score)
        print("PIPELINE RAN SUCCESSFULLY!")
    except Exception as e:
        print("PIPELINE FAILED")
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(main())
