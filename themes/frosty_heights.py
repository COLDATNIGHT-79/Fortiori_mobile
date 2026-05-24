import random

def create_silhouette(width, height):
    """Creates a massive, multi-layer mountain landscape with a dominant central peak, matching the reference image."""
    layers = []
    
    # Utility to create the simpler foreground/background mountain ranges
    def make_simple_range(base_y, peak_range, seg_min, seg_max, jaggedness):
        pts = [(0, height), (0, base_y)]
        x = 0
        while x < width:
            seg_w = random.randint(seg_min, seg_max)
            peak_y = base_y - random.randint(*peak_range)
            # A simpler peak shape for atmospheric layers
            pts.append((x + seg_w // 2, peak_y + random.randint(-jaggedness, jaggedness)))
            pts.append((x + seg_w, base_y))
            x += seg_w
        if pts[-1][0] < width:
            pts.append((width, pts[-1][1] if pts[-1][1] > base_y else base_y))
        pts.append((width, height))
        return pts

    # --- Generate all layers based on the desired composition ---

    # Layer 1 (Foreground): A dark, close, and relatively low mountain range.
    foreground_points = make_simple_range(
        base_y=int(height * 0.9), 
        peak_range=(100, 180), 
        seg_min=200, 
        seg_max=350, 
        jaggedness=20
    )
    layers.append({'points': foreground_points, 'depth': 1.0})

    # Layer 2 (Mid-ground): The main, giant, detailed peak. This is the visual anchor.
    main_peak_points = [(0, height)]
    base_y_main = int(height * 0.75)
    peak_x = int(width * random.uniform(0.4, 0.6))
    peak_y = int(height * random.uniform(0.12, 0.2))  # The towering central point
    x = 0
    while x < peak_x:
        progress = x / peak_x if peak_x > 0 else 0
        y = base_y_main - (base_y_main - peak_y) * progress
        if random.random() < 0.4:
            y += random.randint(-60, -20)  # More pronounced jagged ascent
        main_peak_points.append((x, int(y)))
        x += random.randint(15, 30)
    main_peak_points.append((peak_x, peak_y))
    x = peak_x
    while x < width:
        progress = (x - peak_x) / (width - peak_x) if (width - peak_x) > 0 else 0
        y = peak_y + (base_y_main - peak_y) * progress
        if random.random() < 0.4:
            y += random.randint(-60, -20) # More pronounced jagged descent
        main_peak_points.append((x, int(y)))
        x += random.randint(15, 30)
    if main_peak_points[-1][0] < width:
        main_peak_points.append((width, base_y_main))
    main_peak_points.append((width, height))
    layers.append({'points': main_peak_points, 'depth': 0.8}) # Sits behind the foreground

    # Layer 3 (Background): Distant, smoother ridges behind the main peak.
    background_points = make_simple_range(
        base_y=int(height * 0.82), 
        peak_range=(120, 200), 
        seg_min=180, 
        seg_max=280, 
        jaggedness=30
    )
    layers.append({'points': background_points, 'depth': 0.6})

    # Layer 4 (Far Background): Very distant, hazy mountains near the horizon.
    far_background_points = make_simple_range(
        base_y=int(height * 0.86), 
        peak_range=(100, 160), 
        seg_min=200, 
        seg_max=350, 
        jaggedness=20
    )
    layers.append({'points': far_background_points, 'depth': 0.4})
    
    return layers