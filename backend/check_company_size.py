import asyncio
import sys
sys.path.insert(0, '.')

from database.mongodb_client import connect_db, reports_col

async def main():
    await connect_db()
    report = await reports_col().find_one({"id": "ce3f5629-b934-4c4f-a40c-046c8313ac26"})
    
    if not report:
        print("Report not found")
        return
        
    with open("company_size_output_utf8.txt", "w", encoding="utf-8") as f:
        f.write("--- MARKET DATA ---\n")
        f.write(str(report.get("market_data", {})) + "\n\n")
        f.write("--- COMPETITOR DATA ---\n")
        f.write(str(report.get("competitor_data", {})) + "\n\n")
        f.write("--- PERSONAS ---\n")
        f.write(str(report.get("personas", [])) + "\n\n")
        f.write("--- ACTION PLAN ---\n")
        f.write(str(report.get("action_plan", [])) + "\n")

asyncio.run(main())
