import sys
import os
import glob
from PIL import Image, ImageChops

def trim(im):
    bg = Image.new(im.mode, im.size, im.getpixel((0,0)))
    diff = ImageChops.difference(im, bg)
    diff = ImageChops.add(diff, diff, 2.0, -100)
    bbox = diff.getbbox()
    if bbox:
        return im.crop(bbox)
    return im

directory = r"c:\Users\punee\OneDrive\Desktop\MAJOR\frontend\public\marketing-assets\01_description_priority"
padding = 120

images = [
    "01_market_intelligence.png",
    "02_competitive_intelligence.png",
    "04_viability_engine.png",
    "05_risk_opportunity.png",
    "06_global_expansion.png"
]

for img_name in images:
    img_path = os.path.join(directory, img_name)
    if not os.path.exists(img_path):
        print(f"Skipping {img_name}, not found.")
        continue
        
    print(f"Processing {img_name}...")
    img = Image.open(img_path).convert("RGB")
    
    # 1. Trim
    cropped = trim(img)
    if cropped.size == img.size:
        # Manual fallback trim (assumes 1536x1024, cropping center)
        width, height = img.size
        new_width = 700
        left = (width - new_width) // 2
        right = left + new_width
        cropped = img.crop((left, 0, right, height))

    # 2. Pad
    bg_color = img.getpixel((0, 0))
    new_width = cropped.width + padding * 2
    new_height = cropped.height + padding * 2
    new_img = Image.new(cropped.mode, (new_width, new_height), bg_color)
    new_img.paste(cropped, (padding, padding))
    
    # 3. Save as _v3
    new_img_name = img_name.replace(".png", "_v3.png")
    new_img_path = os.path.join(directory, new_img_name)
    new_img.save(new_img_path)
    print(f"Saved {new_img_name}")

print("Done processing all images.")
