import random
import math

def create_silhouette(width, height):
    """Creates a detailed jungle silhouette that loops perfectly."""
    layers = []
    
    for i in range(4):
        depth = (i + 1) / 4.0
        
        # Determine the mandatory starting height for this layer
        # This guarantees the left side of the screen matches the right side
        start_y_val = int(height * (0.65 + i * 0.08))
        
        points = [(0, height), (0, start_y_val)] # Bottom-left, then Top-Left (Start)
        
        base_y = height * (0.65 + i * 0.08)
        amp = 60 - i * 12
        freq_base = 0.007 + i * 0.003
        
        x = 0
        in_clearing = False
        clearing_end_x = 0
        
        # We iterate in small chunks
        step = random.randint(8, 20)
        x += step

        while x < width:
            # --- Clearing Logic ---
            if not in_clearing and random.random() < 0.01:
                in_clearing = True
                clearing_end_x = x + random.randint(80, 200)
            if in_clearing and x >= clearing_end_x:
                in_clearing = False

            # --- Ground Calculation ---
            freq = freq_base + random.uniform(-0.001, 0.001)
            ground_y = base_y - abs(math.sin(x * freq) * amp)
            if in_clearing:
                ground_y += 40

            # --- SEAMLESS STITCHING LOGIC ---
            # Define a zone at the end where we force alignment
            stitch_zone = 150 # last 150 pixels
            remaining_dist = width - x
            
            if remaining_dist < stitch_zone:
                # Disable trees in the stitch zone to prevent half-cut trees at the edge
                current_tree_chance = 0 
                
                # Blend ground_y back to start_y_val
                t = 1.0 - (remaining_dist / stitch_zone) # 0 to 1
                ground_y = ground_y * (1 - t) + start_y_val * t
            else:
                # Normal tree generation logic
                current_tree_chance = 0.1 if in_clearing else 0.5

            # --- Tree Generation ---
            if random.random() < current_tree_chance:
                # Giant tree (rare)
                if random.random() < 0.04 and not in_clearing:
                    tree_height = random.uniform(120, 200)
                    canopy_width = random.randint(15, 30)
                    points.append((x, int(ground_y)))
                    points.append((x - canopy_width // 2, int(ground_y - tree_height)))
                    points.append((x, int(ground_y - tree_height - 25)))
                    points.append((x + canopy_width // 2, int(ground_y - tree_height)))
                # Regular tree spike
                else:
                    tree_height = random.uniform(30, 90)
                    points.append((x, int(ground_y - tree_height)))
            else:
                # Just ground
                points.append((x, int(ground_y)))

            x += random.randint(8, 20)

        # Force the absolute final point to match the start point
        points.append((width, start_y_val))
        points.append((width, height)) # Bottom-right anchor
        
        layers.append({'points': points, 'depth': depth})
        
    return layers