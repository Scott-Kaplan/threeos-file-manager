from PIL import Image, ImageDraw

# Create a 256x256 image
img = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
draw = ImageDraw.Draw(img)

# Draw a simple folder shape
draw.rectangle([40, 80, 216, 200], fill="#FFD700", outline="#B8860B", width=4)
draw.polygon(
    [40, 80, 80, 50, 160, 50, 200, 80], fill="#FFA500", outline="#B8860B", width=4
)

# Save as ICO
img.save(
    "filemanager.ico",
    format="ICO",
    sizes=[(256, 256), (128, 128), (64, 64), (32, 32), (16, 16)],
)
print("Icon created: filemanager.ico")
