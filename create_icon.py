from PIL import Image, ImageDraw
import os


def create_file_manager_icon():
    """Create a proper Windows icon with all required sizes"""
    # Create resources directory if it doesn't exist
    os.makedirs("resources", exist_ok=True)

    # Create the base 256x256 image with transparent background
    base_img = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    draw = ImageDraw.Draw(base_img)

    # Draw two folders side by side (dual pane concept) - make them larger and more visible
    # Left folder (blue)
    draw.rounded_rectangle(
        [20, 60, 120, 200], radius=10, fill="#4A90E2", outline="#2E5C8A", width=5
    )
    draw.rounded_rectangle(
        [20, 48, 75, 72], radius=6, fill="#6BA3E8", outline="#2E5C8A", width=3
    )

    # Right folder (orange)
    draw.rounded_rectangle(
        [136, 60, 236, 200], radius=10, fill="#E67E22", outline="#A0522D", width=5
    )
    draw.rounded_rectangle(
        [136, 48, 191, 72], radius=6, fill="#F39C12", outline="#A0522D", width=3
    )

    # Save as multi-resolution ICO file with ALL Windows standard sizes
    base_img.save(
        "resources/icon.ico",
        format="ICO",
        sizes=[
            (256, 256),
            (128, 128),
            (64, 64),
            (48, 48),
            (32, 32),
            (24, 24),
            (16, 16),
        ],
    )
    print("✓ Icon created successfully: resources/icon.ico")
    print("  Multi-resolution ICO with sizes: 256, 128, 64, 48, 32, 24, 16")
    print(f"  Total icon file size: {os.path.getsize('resources/icon.ico')} bytes")


if __name__ == "__main__":
    create_file_manager_icon()
