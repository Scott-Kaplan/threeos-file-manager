from PIL import Image, ImageDraw
import os


def create_large_icon(size):
    """Create larger icon (256x256, 128x128, 64x64)"""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    
    # Scale proportionally
    margin = int(size * 0.04)  # 4% margin
    top = int(size * 0.18)
    bottom = int(size * 0.9)
    folder_width = int(size * 0.42)
    gap = int(size * 0.08)
    tab_height = int(size * 0.12)
    radius = max(1, int(size * 0.05))
    outline_width = max(1, int(size * 0.023))
    
    # Left folder (blue)
    draw.rounded_rectangle(
        [margin, top, margin + folder_width, bottom],
        radius=radius, fill="#4A90E2", outline="#2E5C8A", width=outline_width
    )
    draw.rounded_rectangle(
        [margin, top - tab_height, margin + int(folder_width * 0.65), top + 5],
        radius=max(1, int(radius * 0.7)), fill="#6BA3E8", outline="#2E5C8A", width=max(1, outline_width - 1)
    )
    
    # Right folder (orange)
    right_start = margin + folder_width + gap
    draw.rounded_rectangle(
        [right_start, top, right_start + folder_width, bottom],
        radius=radius, fill="#E67E22", outline="#A0522D", width=outline_width
    )
    draw.rounded_rectangle(
        [right_start, top - tab_height, right_start + int(folder_width * 0.65), top + 5],
        radius=max(1, int(radius * 0.7)), fill="#F39C12", outline="#A0522D", width=max(1, outline_width - 1)
    )
    
    return img


def create_small_icon(size):
    """Create optimized small icon (48x48, 32x32, 24x24, 16x16) - folders fill MAXIMUM space"""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    
    # For small icons, use MINIMAL margins - go almost edge to edge!
    margin = 1 if size >= 32 else 0  # Nearly zero margin for taskbar sizes!
    top = int(size * 0.08)  # Start folders very close to top
    bottom = size - 2  # Go almost to bottom edge
    folder_width = int(size * 0.48)  # Each folder takes 48% of width
    gap = max(1, int(size * 0.02))  # Tiny gap between folders
    tab_height = int(size * 0.1)
    radius = max(1, int(size * 0.1))
    outline_width = max(2, int(size * 0.08)) if size >= 32 else 1
    
    # Left folder (blue) - fill as much as possible
    draw.rounded_rectangle(
        [margin, top, margin + folder_width, bottom],
        radius=radius, fill="#4A90E2", outline="#2E5C8A", width=outline_width
    )
    if size >= 24:  # Only show tab on 24px and above
        draw.rounded_rectangle(
            [margin, max(1, top - tab_height), margin + int(folder_width * 0.6), top + 2],
            radius=max(1, radius - 1), fill="#6BA3E8", outline="#2E5C8A", width=max(1, outline_width)
        )
    
    # Right folder (orange) - fill as much as possible
    right_start = margin + folder_width + gap
    draw.rounded_rectangle(
        [right_start, top, right_start + folder_width, bottom],
        radius=radius, fill="#E67E22", outline="#A0522D", width=outline_width
    )
    if size >= 24:  # Only show tab on 24px and above
        draw.rounded_rectangle(
            [right_start, top - tab_height, right_start + int(folder_width * 0.6), top + 2],
            radius=max(1, radius - 1), fill="#F39C12", outline="#A0522D", width=max(1, outline_width)
        )
    
    return img


def create_file_manager_icon():
    """Create a proper Windows icon with optimized versions for each size"""
    os.makedirs("resources", exist_ok=True)
    
    # Create optimized versions for each size
    sizes_to_create = {
        256: create_large_icon,
        128: create_large_icon,
        64: create_large_icon,
        48: create_small_icon,  # Critical for pinned taskbar icons!
        32: create_small_icon,  # Critical for pinned taskbar icons!
        24: create_small_icon,
        16: create_small_icon,
    }
    
    images = []
    for size, create_func in sizes_to_create.items():
        img = create_func(size)
        images.append(img)
    
    # Save the first (largest) image with all sizes embedded
    images[0].save(
        "resources/icon.ico",
        format="ICO",
        append_images=images[1:],
        sizes=[(img.width, img.height) for img in images],
    )
    
    print("✓ Icon created successfully: resources/icon.ico")
    print("  Multi-resolution ICO with hand-optimized sizes: 256, 128, 64, 48, 32, 24, 16")
    print(f"  Total icon file size: {os.path.getsize('resources/icon.ico')} bytes")
    print("  48x48 and 32x32 optimized for Windows pinned taskbar icons")


if __name__ == "__main__":
    create_file_manager_icon()
