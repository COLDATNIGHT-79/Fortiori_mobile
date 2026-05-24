import random

def create_silhouette(width, height):
    """Creates the silhouette for the Synthwave theme."""
    layers = []

    # --- Layer 0: Dense foreground cityscape ---
    points = [(0, height)]
    depth = 1.0
    x = 0
    while x < width:
        building_width = random.randint(20, 45)  # Smaller, more numerous
        building_height = height * random.uniform(0.3, 0.7)
        points.append((x, int(building_height)))
        points.append((x + building_width, int(building_height)))
        x += building_width + random.randint(0, 5) # Small gaps
    points.append((width, points[-1][1]))
    points.append((width, height))
    layers.append({'points': points, 'depth': depth})

    # --- Layer 1: Mid-ground connected blocks ---
    points = [(0, height)]
    depth = 0.6
    x = 0
    while x < width:
        block_width = random.randint(40, 80)
        block_height = height * random.uniform(0.75, 0.9)
        points.append((x, int(block_height)))
        points.append((x + block_width, int(block_height)))
        x += block_width + random.randint(0, 3)  # Minimal gaps
    points.append((width, points[-1][1]))
    points.append((width, height))
    layers.append({'points': points, 'depth': depth})

    # --- Layer 2: Background cityscape ---
    points = [(0, height)]
    depth = 0.3
    x = 0
    while x < width:
        block_width = random.randint(80, 150) # Wider, less detailed buildings
        block_height = height * random.uniform(0.85, 0.95) # Shorter buildings
        points.append((x, int(block_height)))
        points.append((x + block_width, int(block_height)))
        x += block_width + random.randint(0, 2)  # Almost no gaps
    points.append((width, points[-1][1]))
    points.append((width, height))
    layers.append({'points': points, 'depth': depth})

    # --- Layer 3: Distant hills/mountains ---
    points = [(0, height)]
    depth = 0.1
    x = 0
    while x < width:
        hill_width = random.randint(150, 300) # Very wide, rolling shapes
        hill_height = height * random.uniform(0.92, 0.98) # Very low on the horizon
        points.append((x, int(hill_height)))
        points.append((x + hill_width, int(hill_height)))
        x += hill_width # No gaps for a continuous line
    points.append((width, points[-1][1]))
    points.append((width, height))
    layers.append({'points': points, 'depth': depth})

    return layers