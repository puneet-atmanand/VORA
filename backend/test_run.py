import asyncio
from agents.agents import ValidationState, run_validation_pipeline
from config import settings

async def main():
    state = ValidationState(company_name='VORA', description='AI validation', industry='Tech')
    res = await run_validation_pipeline(state)
    print(res)

if __name__ == '__main__':
    asyncio.run(main())
