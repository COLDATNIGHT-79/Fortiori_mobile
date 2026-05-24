import random
import math

def lerp(a, b, t):
    """Linear interpolation"""
    return a + (b - a) * t

# --- Helper functions to draw BLOCKY flower profiles ---

def _draw_blocky_tulip(x, y_base, w, h):
    """Generates points for a blocky, 'U' shaped tulip."""
    h_left = h * random.uniform(0.8, 1.0)
    h_right = h * random.uniform(0.8, 1.0)
    # This is the dip in the middle
    h_center = h * random.uniform(0.3, 0.5) 
    
    # A simple 8-point polygon that defines a cup/U shape
    points = [
        (x, y_base), # Start at ground
        (int(x + w * 0.1), int(y_base)), # Flat base
        (int(x + w * 0.15), int(y_base - h_left * 0.7)), # Sharp rise left
        (int(x + w * 0.3), int(y_base - h_left)),      # Left tip
        (int(x + w * 0.5), int(y_base - h_center)),    # Center dip
        (int(x + w * 0.7), int(y_base - h_right)),     # Right tip
        (int(x + w * 0.85), int(y_base - h_right * 0.7)), # Sharp fall right
        (int(x + w * 0.9), int(y_base)), # Flat base
        (int(x + w), int(y_base)) # End at ground
    ]
    return points

def _draw_blocky_daisy(x, y_base, w, h):
    """Generates points for a simple, spiky/blocky daisy."""
    points = [(x, y_base)]
    num_petals = random.randint(3, 5) # Fewer, blockier petals
    if num_petals == 0: return [(x, y_base), (x+w, y_base)]
    
    segment_w = w / float(num_petals) # width of one petal
    
    current_x = x
    for i in range(num_petals):
        petal_h = h * random.uniform(0.5, 1.0)
        
        # Define one petal: (base_left, tip, base_right)
        p1 = (int(current_x), int(y_base))
        p2 = (int(current_x + segment_w * 0.2), int(y_base)) # small base
        p3 = (int(current_x + segment_w * 0.5), int(y_base - petal_h)) # tip
        p4 = (int(current_x + segment_w * 0.8), int(y_base)) # small base
        p5 = (int(current_x + segment_w), int(y_base))
        
        points.extend([p1, p2, p3, p4, p5])
        current_x += segment_w
        
    points.append((x + w, y_base)) # Ensure it finishes
    return points


# List of available flower functions
FLOWER_TYPES = [
    _draw_blocky_tulip,
    _draw_blocky_daisy
]

def create_silhouette(width, height):
    """Creates recognizable flower bed layers."""
    layers = []
    
    # These parameters match the 'silhouette_params' in options.py
    params = {
        'base_y': [0.93, 0.86, 0.78, 0.70], # Back to front
        'amplitude_min': [20, 30, 40, 60],
        'amplitude_max': [30, 50, 70, 100],
        'width_min': [40, 60, 80, 100],
        'width_max': [70, 100, 150, 180]
    }
    num_layers = 4
    
    for i in range(num_layers):
        y_base = int(height * params['base_y'][i])
        
        # Determine shape properties for this layer
        h_min = params['amplitude_min'][i]
        h_max = params['amplitude_max'][i]
        w_min = params['width_min'][i]
        w_max = params['width_max'][i]
        
        # Store (x, y) points for the polygon
        points = [(0, height), (0, y_base)]
        
        x = 0
        while x < width:
            # 1. Add a "ground" section (a gap between flowers)
            # This creates the "rows" effect
            gap_factor = (1.0 - (i / num_layers)) * 0.25 + 0.1 # from 0.1 to 0.35
            ground_width = random.randint(int(w_min * gap_factor), int(w_max * gap_factor))
            
            if x + ground_width >= width:
                break 
            
            # Add the flat "ground" segment
            points.append((int(x + ground_width), y_base))
            x += ground_width
            
            # 2. Add a flower shape
            if x >= width: break

            shape_func = random.choice(FLOWER_TYPES)
            shape_w = random.randint(w_min, w_max)
            shape_h = random.randint(h_min, h_max)
            
            if x + shape_w > width:
                shape_w = width - x # Truncate last flower
            
            shape_points = shape_func(x, y_base, shape_w, shape_h)
            # shape_points[0] is (x, y_base). We are already at (x, y_base).
            # So we extend from the *second* point onwards.
            points.extend(shape_points[1:])
            
            x += shape_w
        
        # Finish the polygon
        points.append((width, y_base))
        points.append((width, height))
        
        layer_depth = (num_layers - i) / num_layers 
        layers.append({'points': points, 'depth': layer_depth})
        
    return layers


def update_silhouette(layers, width, height, time_delta):
    """Gentle wind swaying animation."""
    if not hasattr(update_silhouette, 'time'):
        update_silhouette.time = 0
    
    update_silhouette.time += time_delta * 0.5
    
    for layer in layers:
        if 'points' not in layer or 'original_points' not in layer:
            # Store the original points on the first run
            layer['original_points'] = [p for p in layer['points']]
            continue
        
        new_points = []
        
        # Wind strength is greater for front layers (lower depth value)
        wind_strength = (1.0 - layer['depth']) * 4.0 + 1.0 # Reduced sway
        
        for x, y in layer['original_points']:
            # Only affect points that aren't on the ground
            if y < height * 0.95: 
                # Gentle horizontal sway
                offset_x = math.sin(update_silhouette.time + (x * 0.01) + layer['depth']) * wind_strength
                new_points.append((int(x + offset_x), int(y)))
            else:
                new_points.append((x, y))
        
        layer['points'] = new_points
    
    return layers