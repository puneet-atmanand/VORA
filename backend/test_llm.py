import asyncio
import sys
import traceback
from agents.agents import call_llm_json
from config import settings

async def main():
    try:
        print("Model configuration:", settings.gemini_model)
        res = await call_llm_json("Hello, return JSON with key 'test'")
        print("SUCCESS:", res)
    except Exception as e:
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(main())
