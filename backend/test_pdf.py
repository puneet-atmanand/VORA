import asyncio
from database.mongodb_client import connect_db, reports_col
from services.pdf_generator import generate_pdf_report
async def main():
    await connect_db()
    row = await reports_col().find_one({'startup_name': 'ChargeGo'})
    if row:
        pdf_bytes = generate_pdf_report(row)
        print('Generated PDF size:', len(pdf_bytes))
    else:
        print('Report not found')
asyncio.run(main())