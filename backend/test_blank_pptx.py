from pptx import Presentation
prs = Presentation()
title_slide_layout = prs.slide_layouts[0]
slide = prs.slides.add_slide(title_slide_layout)
title = slide.shapes.title
title.text = "Hello, World!"
import os
pptx_path = os.path.abspath("blank.pptx")
prs.save(pptx_path)

import win32com.client
powerpoint = win32com.client.Dispatch("PowerPoint.Application")
try:
    presentation = powerpoint.Presentations.Open(FileName=pptx_path, ReadOnly=1, Untitled=0, WithWindow=0)
    print("Successfully opened blank PPTX!")
    presentation.Close()
except Exception as e:
    print(f"Failed to open with COM: {e}")
powerpoint.Quit()
