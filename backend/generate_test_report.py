import sys
sys.path.insert(0, '.')
import asyncio
import os
import io

from database.mongodb_client import connect_db, reports_col
from services.pitch_deck_generator import generate_pitch_deck_pptx

async def generate_and_export():
    await connect_db()
    report = await reports_col().find_one({"id": "ce3f5629-b934-4c4f-a40c-046c8313ac26"})
    if not report:
        print("Report not found in DB.")
        return
        
    print("Generating PPTX...")
    try:
        pptx_bytes = generate_pitch_deck_pptx(report)
    except Exception as e:
        import traceback
        traceback.print_exc()
        return
    
    pptx_path = os.path.abspath("test_deck.pptx")
    with open(pptx_path, "wb") as f:
        f.write(pptx_bytes)
    print(f"Saved PPTX to {pptx_path}")
    
    # Export to PNG via pywin32
    print("Exporting slides to PNG using PowerPoint automation...")
    import win32com.client
    
    png_dir = os.path.abspath("pptx_renders")
    if not os.path.exists(png_dir):
        os.makedirs(png_dir)
        
    powerpoint = win32com.client.Dispatch("PowerPoint.Application")
    try:
        presentation = powerpoint.Presentations.Open(FileName=pptx_path, ReadOnly=1, Untitled=0, WithWindow=0)
    except Exception as e:
        print(f"Failed to open with COM: {e}")
        powerpoint.Quit()
        return
    
    for i, slide in enumerate(presentation.Slides):
        slide_path = os.path.join(png_dir, f"slide_{i+1}.png")
        slide.Export(slide_path, "PNG")
        print(f"Saved {slide_path}")
        
    presentation.Close()
    powerpoint.Quit()
    print("Done!")

if __name__ == "__main__":
    asyncio.run(generate_and_export())
