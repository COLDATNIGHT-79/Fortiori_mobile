import random
import math

def create_silhouette(width, height):
    """Creates the silhouette for the Royal theme with seamless looping."""
    layers = []
    
    # Configuration for the 3 layers
    layer_configs = [
        {'depth': 0.3, 'base_h': 0.75, 'freq': 0.003, 'amp': 30, 'spike_prob': 0.08, 'spike_h': (20, 50)},
        {'depth': 0.6, 'base_h': 0.82, 'freq': 0.004, 'amp': 40, 'spike_prob': 0.12, 'spike_h': (30, 80)},
        {'depth': 1.0, 'base_h': 0.85, 'freq': 0.005, 'amp': 50, 'spike_prob': 0.0, 'spike_h': (0, 0)} # Foreground
    ]

    for config in layer_configs:
        points = [(0, height)] # Bottom-left corner anchor
        
        # Calculate the starting Y explicitly
        # We need this to ensure the end matches the start
        start_y = int(height * config['base_h'])
        points.append((0, start_y))

        step = 20
        x = step
        
        # Parameters for the castle keep (only for foreground)
        is_foreground = config['depth'] == 1.0
        keep_center_x = width * random.uniform(0.45, 0.55)
        keep_width = width * 0.1

        while x < width:
            # 1. Calculate the 'natural' random height
            y_base = height * config['base_h']
            y_variation = abs(math.sin(x * config['freq']) * config['amp']) + random.randint(-10, 10)
            
            # Add spikes (trees/towers)
            spike = 0
            if random.random() < config['spike_prob']:
                spike = random.randint(*config['spike_h'])
            
            y = y_base - y_variation - spike

            # 2. Castle Keep Logic (Foreground only)
            if is_foreground:
                if keep_center_x - keep_width < x < keep_center_x + keep_width:
                    dist = abs(x - keep_center_x)
                    # Create the keep hill
                    y -= 150 * (1 - (dist / keep_width))
                    # Turrets
                    if abs(dist - keep_width * 0.5) < 10:
                        y -= 50
                # Don't put random spikes inside the castle area
                elif random.random() < 0.1: 
                    y -= random.randint(40, 100)

            # 3. SEAMLESS STITCHING LOGIC
            # If we are in the last 15% of the width, force the Y to drift back to start_y
            stitch_threshold = width * 0.85
            if x > stitch_threshold:
                # 0.0 to 1.0 progress towards end
                ratio = (x - stitch_threshold) / (width - stitch_threshold)
                # Interpolate between current calculated Y and the mandatory Start Y
                y = y * (1 - ratio) + start_y * ratio

            points.append((x, int(y)))
            x += step

        # Ensure the final point is exactly the start Y (excluding the bottom anchor)
        points.append((width, start_y))
        
        # Bottom-right anchor to close the polygon
        points.append((width, height))
        
        layers.append({'points': points, 'depth': config['depth']})

    return layers