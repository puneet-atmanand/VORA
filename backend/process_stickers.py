import numpy as np
from PIL import Image
from scipy.ndimage import binary_closing, binary_fill_holes

def make_transparent_sticker(src_path, is_light=False):
    im = Image.open(src_path).convert('RGB')
    arr = np.array(im, dtype=np.float32)
    h, w, _ = arr.shape
    
    # Compute max channel brightness for each pixel
    max_c = np.max(arr, axis=2)
    
    # Base alpha for additive glow
    noise_thresh = 5.0
    alpha = np.clip((max_c - noise_thresh) / (255.0 - noise_thresh), 0.0, 1.0)
    
    if is_light:
        # In the light image, the card stack in the center has dark text on light cards.
        # We want the card stack to be 100% solid opaque (alpha = 1.0) so text is never washed out.
        # Card stack is roughly x: [300, 850], y: [100, 930].
        # Detect card interior: bright pixels with morphological closing.
        card_pixels = (arr[:, :, 0] > 115) & (arr[:, :, 1] > 115) & (arr[:, :, 2] > 130)
        # Only in the central region:
        central_region = np.zeros((h, w), dtype=bool)
        central_region[100:940, 240:870] = True
        card_pixels = card_pixels & central_region
        
        # Fill holes so dark text, icons, and lines inside cards become solid 1.0
        closed = binary_closing(card_pixels, structure=np.ones((20, 20)))
        card_solid = binary_fill_holes(closed)
        
        # Smooth the card edge with slight feathering into the glow
        alpha = np.maximum(alpha, card_solid.astype(np.float32))
    
    # Calculate straight RGB (un-premultiplied color for PNG alpha compositing)
    safe_alpha = np.maximum(alpha, 1e-4)[:, :, np.newaxis]
    straight_rgb = np.clip(arr / safe_alpha, 0.0, 255.0)
    
    # Final RGBA image
    rgba = np.dstack([straight_rgb, alpha * 255.0]).astype(np.uint8)
    return Image.fromarray(rgba, 'RGBA')

src_dark = r'C:\Users\punee\.gemini\antigravity-ide\brain\c8e2e320-e7b8-4314-8afb-3ce4bc4ac4e1\.user_uploaded\media_1792741704867.jpg'
src_light = r'C:\Users\punee\.gemini\antigravity-ide\brain\c8e2e320-e7b8-4314-8afb-3ce4bc4ac4e1\.user_uploaded\media_1792741853039.jpg'

out_dark = r'frontend/public/marketing-assets/vora_agent_network_dark.png'
out_light = r'frontend/public/marketing-assets/vora_agent_network_light.png'

print('Processing dark sticker...')
rgba_dark = make_transparent_sticker(src_dark, is_light=False)
rgba_dark.save(out_dark, format='PNG')
print(f'Saved {out_dark} ({rgba_dark.size}, {rgba_dark.mode})')

print('Processing light sticker...')
rgba_light = make_transparent_sticker(src_light, is_light=True)
rgba_light.save(out_light, format='PNG')
print(f'Saved {out_light} ({rgba_light.size}, {rgba_light.mode})')

# Verify compositing on backgrounds
bg_dark = Image.new('RGBA', rgba_dark.size, (7, 5, 17, 255))
comp_dark = Image.alpha_composite(bg_dark, rgba_dark)

bg_light = Image.new('RGBA', rgba_light.size, (247, 242, 253, 255))
comp_light = Image.alpha_composite(bg_light, rgba_light)

print('Dark composite corners:', [comp_dark.getpixel((0,0)), comp_dark.getpixel((rgba_dark.width-1, 0))])
print('Light composite corners:', [comp_light.getpixel((0,0)), comp_light.getpixel((rgba_light.width-1, 0))])
print('SUCCESS!')
