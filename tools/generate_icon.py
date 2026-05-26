import os
import math
import struct
from PIL import Image, ImageDraw


SIZES = [16, 24, 32, 48, 64, 128, 256]

BG_COLOR = (30, 30, 46)
ACCENT_COLOR = (77, 107, 254)
LIGHT_COLOR = (205, 214, 244)
MUTED_COLOR = (69, 71, 90)


def draw_rounded_rect(draw, bounds, radius, fill):
    x1, y1, x2, y2 = bounds
    draw.rounded_rectangle([x1, y1, x2, y2], radius=radius, fill=fill)


def create_icon_image(size):
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    margin = max(1, int(size * 0.08))
    inner_r = size * 0.42

    draw_rounded_rect(
        draw,
        [margin, margin, size - margin, size - margin],
        radius=max(1, int(size * 0.22)),
        fill=BG_COLOR,
    )

    cx, cy = size / 2.0, size / 2.0
    pad = max(1, int(size * 0.06))
    layer_bounds = [margin + pad, margin + pad, size - margin - pad, size - margin - pad]

    draw_rounded_rect(
        draw,
        layer_bounds,
        radius=max(1, int(size * 0.17)),
        fill=MUTED_COLOR,
    )

    circle_inset = size * 0.18
    draw.ellipse(
        [
            cx - inner_r + circle_inset,
            cy - inner_r + circle_inset,
            cx + inner_r - circle_inset,
            cy + inner_r - circle_inset,
        ],
        fill=ACCENT_COLOR,
    )

    arrow_w = max(1, int(size * 0.09))
    arrow_h = max(2, int(size * 0.22))
    gap = max(1, int(size * 0.06))
    tip_w = max(1, int(arrow_w * 1.3))
    mid_w = max(1, int(arrow_w * 0.5))

    def draw_arrow(direction):
        if direction == "up":
            top_y = cy - arrow_h - gap
            bot_y = cy - gap
            sign = -1
        else:
            top_y = cy + gap
            bot_y = cy + arrow_h + gap
            sign = 1

        y_mid_tip = bot_y if sign < 0 else top_y
        y_tip = y_mid_tip + sign * max(2, int(arrow_w * 1.1))
        y_base = top_y if sign < 0 else bot_y
        y_mid_body = y_base + sign * max(2, int(arrow_w * 0.5))

        draw.polygon(
            [
                (cx, y_mid_tip),
                (cx - tip_w, y_tip),
                (cx - mid_w, y_mid_tip),
                (cx - arrow_w, y_mid_tip),
                (cx - arrow_w, y_mid_body),
                (cx - arrow_w, y_base),
                (cx + arrow_w, y_base),
                (cx + arrow_w, y_mid_body),
                (cx + arrow_w, y_mid_tip),
                (cx + mid_w, y_mid_tip),
                (cx + tip_w, y_tip),
            ],
            fill=LIGHT_COLOR,
        )

    draw_arrow("up")
    draw_arrow("down")

    dot_r = max(1, int(size * 0.06))
    draw.ellipse(
        [cx - dot_r, cy - dot_r, cx + dot_r, cy + dot_r],
        fill=LIGHT_COLOR,
    )

    return img


def save_multires_ico(images, sizes, output_path):
    png_data_list = []
    for img in images:
        from io import BytesIO
        buf = BytesIO()
        img.save(buf, format="PNG")
        png_data_list.append(buf.getvalue())

    num_images = len(sizes)
    header_size = 6
    dir_entry_size = 16
    data_offset = header_size + num_images * dir_entry_size

    header = struct.pack("<HHH", 0, 1, num_images)

    dir_entries = b""
    image_bodies = b""

    for i, (size, png_data) in enumerate(zip(sizes, png_data_list)):
        w = size if size < 256 else 0
        h = size if size < 256 else 0
        entry_offset = data_offset + len(image_bodies)
        entry = struct.pack(
            "<BBBBHHII",
            w, h, 0, 0, 1, 0, len(png_data), entry_offset
        )
        dir_entries += entry
        image_bodies += png_data

    with open(output_path, "wb") as f:
        f.write(header)
        f.write(dir_entries)
        f.write(image_bodies)


def main():
    output_dir = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "resources",
    )
    os.makedirs(output_dir, exist_ok=True)
    output_path = os.path.join(output_dir, "icon.ico")

    images = [create_icon_image(s) for s in SIZES]
    save_multires_ico(images, SIZES, output_path)

    file_size = os.path.getsize(output_path)
    print(f"Icon saved to: {output_path} ({file_size:,} bytes)")
    for s in SIZES:
        print(f"  {s}x{s}")


if __name__ == "__main__":
    main()
