import sys
from PIL import Image

img_path = r"c:\Users\punee\OneDrive\Desktop\MAJOR\frontend\public\marketing-assets\01_description_priority\03_9_agent_architecture_v2.png"
print("Opening image...")
img = Image.open(img_path).convert("RGB")

print(f"Original size: {img.size}")

# The user wants it "slightly big and with curved edges"
# We trimmed it too tightly. Let's add 120 pixels of padding on all sides.
padding = 120

# Get the background color from the top-left pixel
bg_color = img.getpixel((0, 0))

# Create a new image with padding
new_width = img.width + padding * 2
new_height = img.height + padding * 2
new_img = Image.new(img.mode, (new_width, new_height), bg_color)

# Paste the original image into the center
new_img.paste(img, (padding, padding))

# Save it as _v3 to bust cache again
new_img_path = r"c:\Users\punee\OneDrive\Desktop\MAJOR\frontend\public\marketing-assets\01_description_priority\03_9_agent_architecture_v3.png"
new_img.save(new_img_path)
print(f"Saved padded image to {new_img_path} with size {new_img.size}")
#kj