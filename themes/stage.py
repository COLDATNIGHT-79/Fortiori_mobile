def create_silhouette(width, height):
    """
    Optimized 'The Stage' silhouette.
    Reduces polygon count and layers for maximum performance.
    """
    layers = []
    
    # Dimensions
    stage_y = int(height * 0.88)  # Floor level
    tower_width = int(width * 0.12)
    tower_height = int(height * 0.6)
    
    # 1. Main Stage Floor (Single solid block, no steps)
    # High depth (1.0) makes it the darkest/foreground color
    points_floor = [
        (0, stage_y),
        (width, stage_y),
        (width, height),
        (0, height)
    ]
    layers.append({'points': points_floor, 'depth': 1.0})
    
    # 2. Left Monolith/Speaker Tower
    points_left_tower = [
        (0, height),
        (tower_width, height),
        (tower_width, height - tower_height),
        (0, height - tower_height)
    ]
    layers.append({'points': points_left_tower, 'depth': 0.8})
    
    # 3. Right Monolith/Speaker Tower
    points_right_tower = [
        (width - tower_width, height),
        (width, height),
        (width, height - tower_height),
        (width - tower_width, height - tower_height)
    ]
    layers.append({'points': points_right_tower, 'depth': 0.8})

    # 4. Central Screen Backing
    # This sits behind the animated StageScreen defined in background.py
    screen_w = int(width * 0.36)
    screen_h = int(height * 0.26)
    screen_x = (width - screen_w) // 2
    screen_y = stage_y - screen_h
    
    points_screen = [
        (screen_x, stage_y),
        (screen_x + screen_w, stage_y),
        (screen_x + screen_w, screen_y),
        (screen_x, screen_y)
    ]
    layers.append({'points': points_screen, 'depth': 0.85})
    
    return layers