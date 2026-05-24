import random

def create_silhouette(width, height):
    """Creates the silhouette for The Matrix theme."""
    layers = []
    for layer_idx in range(3):
        points = [(0, height)]
        depth = (layer_idx + 1) / 3
        building_width = 40 + layer_idx * 20
        grid_height = 0.3 + layer_idx * 0.2
        x = 0
        while x < width:
            building_h = height * (grid_height + random.uniform(-0.1, 0.15))
            if random.random() < 0.15:
                building_h *= random.uniform(1.3, 2.0)
            points.extend([(x, int(building_h)), (x + building_width, int(building_h))])
            gap_width = 5 + layer_idx * 3
            if x + building_width + gap_width < width:
                points.append((x + building_width + gap_width, int(building_h + 20)))
            x += building_width + gap_width
        if points[-1][0] < width:
            points.append((width, points[-1][1]))
        points.append((width, height))
        layers.append({'points': points, 'depth': depth})
    return layers

