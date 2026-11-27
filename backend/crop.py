import sys
try:
    from PIL import Image, ImageChops
except ImportError:
    import subprocess
    subprocess.check_call([sys.executable, "-m", "pip", "install", "Pillow"])
    from PIL import Image, ImageChops

def trim(im):
    bg = Image.new(im.mode, im.size, im.getpixel((0,0)))
    diff = ImageChops.difference(im, bg)
    diff = ImageChops.add(diff, diff, 2.0, -100)
    bbox = diff.getbbox()
    if bbox:
        return im.crop(bbox)
    return im

img_path = r"c:\Users\punee\OneDrive\Desktop\MAJOR\frontend\public\marketing-assets\01_description_priority\03_9_agent_architecture.png"
print("Opening image...")
img = Image.open(img_path).convert("RGB")

print(f"Original size: {img.size}")

# Find the bounding box of the non-white content
# White is (255,255,255). Let's use an off-white tolerance or just trim based on the top-left pixel
cropped = trim(img)
print(f"Cropped to: {cropped.size}")

# If the bounding box trim didn't work (e.g. because of gradient background or noise), we'll do a manual center crop
if cropped.size == img.size:
    print("Auto-trim failed, applying manual center crop (650x800).")
    width, height = img.size
    new_width = 650
    left = (width - new_width) // 2
    right = left + new_width
    cropped = img.crop((left, 0, right, height))

cropped.save(img_path)
print("Saved cropped image successfully.")
