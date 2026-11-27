import sys
sys.path.insert(0, '.')
import asyncio
from database.mongodb_client import connect_db, reports_col
from services.pdf_generator import generate_pdf_report

async def main():
    await connect_db()
    report = await reports_col().find_one({"id": "ce3f5629-b934-4c4f-a40c-046c8313ac26"})
    if not report:
        print("Report not found.")
        return
        
    pdf_bytes = generate_pdf_report(report)
    with open("sample_report.pdf", "wb") as f:
        f.write(pdf_bytes)
        
    print("PDF saved as sample_report.pdf")
    
asyncio.run(main())
