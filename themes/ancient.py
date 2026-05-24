import random

def create_silhouette(width, height):
    """Create beautiful, dense, and sprawling castle-city silhouettes without glitches."""
    layers = []

    # --- ENHANCED HELPER FUNCTIONS for more majestic structures ---

    def _create_tower(x, base_y, tower_width, tower_height, style='conical', detail_level=1.0):
        """Creates a single tower with more detail and varied styles."""
        points = [(x, base_y), (x, tower_height)]
        
        if style == 'conical':
            roof_peak = tower_height - random.randint(int(30 * detail_level), int(60 * detail_level))
            points.extend([
                (x + tower_width // 4, tower_height),
                (x + tower_width // 2, roof_peak),
                (x + tower_width * 3 // 4, tower_height),
                (x + tower_width, tower_height)
            ])
        elif style == 'crenelated_square':
            crenel_h = int(15 * detail_level)
            crenel_w = int(12 * detail_level)
            num_crenels = max(1, int(tower_width // crenel_w))
            points.append((x, tower_height - crenel_h))
            for i in range(num_crenels):
                cx = x + i * crenel_w
                points.extend([(cx, tower_height if i % 2 else tower_height - crenel_h),
                               (cx + crenel_w, tower_height if i % 2 else tower_height - crenel_h)])
            points.append((x + tower_width, tower_height))
        elif style == 'domed':
            # Create a simple curve for a dome, ensuring no math errors
            for i in range(int(tower_width) + 1):
                # Ensure the value inside sqrt is non-negative
                sqrt_val = max(0, (tower_width/2)**2 - (i - tower_width/2)**2)
                y_offset = (sqrt_val)**0.5
                points.append((x + i, tower_height - int(y_offset)))

        points.append((x + tower_width, base_y))
        return points[1:]

    def _create_wall(x, length, base_y, wall_height, detail_level=1.0):
        """Creates a wall segment, with the faulty watchtower logic removed."""
        points = [(x, wall_height)]
        if random.random() < 0.7 * detail_level:
            crenel_h = int(15 * detail_level)
            crenel_w = int(12 * detail_level)
            num_crenels = max(1, int(length // crenel_w))
            for i in range(num_crenels):
                cx = x + i * crenel_w
                points.extend([(cx, wall_height if i % 2 else wall_height - crenel_h),
                               (cx + crenel_w, wall_height if i % 2 else wall_height - crenel_h)])
        else:
            points.append((x + length, wall_height))
        points.append((x+length, base_y))
        return points[1:]
    
    def _create_bridge(x, length, base_y, arch_height):
        """Creates a simple arched bridge to connect structures."""
        points = [(x, base_y)]
        num_segments = 20
        for i in range(num_segments + 1):
            px = x + (i / num_segments) * length
            # Using a parabola for a smooth arch
            py = base_y - arch_height * (1 - ((i - num_segments/2)/(num_segments/2))**2)
            points.append((px, py))
        points.append((x + length, base_y))
        return points[1:]

    # --- DENSE CITYSCAPE GENERATION ---

    def generate_castle_layer(base_y, depth, detail_level):
        """The core function to generate one full layer of the castle-city."""
        points = [(0, height), (0, base_y)]
        x = 0
        while x < width:  # Generate until the screen edge is reached
            structure_chance = random.random()
            
            if structure_chance < 0.25 * detail_level and (width - x) > 150:
                keep_w = random.randint(120, 200)
                # *** FIX: Increased height variation for more visual interest ***
                keep_h = base_y - random.randint(int(180 * detail_level), int(300 * detail_level))
                points.extend(_create_tower(x, base_y, keep_w, keep_h, style='crenelated_square', detail_level=detail_level))
                
                x += keep_w
            
            elif structure_chance < 0.6 and (width - x) > 80:
                num_towers = random.randint(2, 4)
                cluster_x = x
                for _ in range(num_towers):
                    if (width - cluster_x) < 40: break
                    tower_w = random.randint(int(40*detail_level), int(70*detail_level))
                    tower_h = base_y - random.randint(int(80*detail_level), int(150*detail_level))
                    style = random.choice(['conical', 'crenelated_square', 'domed'])
                    points.extend(_create_tower(cluster_x, base_y, tower_w, tower_h, style=style, detail_level=detail_level))
                    cluster_x += tower_w 
                x = cluster_x
            
            else:
                if (width - x) > 150:
                    wall_len = random.randint(100, 200)
                    wall_h = base_y - random.randint(int(20*detail_level), int(50*detail_level))
                    points.extend(_create_wall(x, wall_len, base_y, wall_h, detail_level=detail_level))
                    x += wall_len
                    if random.random() < 0.3 and (width - x) > 80:
                        bridge_len = random.randint(50, 80)
                        points.extend(_create_bridge(x, bridge_len, base_y - 20, 25 * detail_level))
                        x += bridge_len
                else:
                    x = width  # End the loop if there's no space for a big structure
        
        points.append((width, base_y))
        points.append((width, height))
        return {'points': points, 'depth': depth}

    # Generate the three layers, from back to front
    layers.append(generate_castle_layer(height * 0.75, 0.3, 0.6))
    layers.append(generate_castle_layer(height * 0.82, 0.6, 0.8))
    layers.append(generate_castle_layer(height * 0.90, 1.0, 1.0))

    return layers