import pygame
import math

# --- Style Constants ---
COLOR_BACKGROUND = (10, 15, 25)
COLOR_CUBE_LINES = (120, 200, 255)
COLOR_TEXT = (200, 220, 240)
COLOR_SHADOW = (10, 15, 25, 150) # Semi-transparent shadow

# --- Cube Geometry ---
VERTICES = [
    pygame.math.Vector3(-1, -1, -1),
    pygame.math.Vector3( 1, -1, -1),
    pygame.math.Vector3( 1,  1, -1),
    pygame.math.Vector3(-1,  1, -1),
    pygame.math.Vector3(-1, -1,  1),
    pygame.math.Vector3( 1, -1,  1),
    pygame.math.Vector3( 1,  1,  1),
    pygame.math.Vector3(-1,  1,  1),
]

FACES = [
    (0, 1, 2, 3, 'F'), # Back
    (4, 5, 6, 7, 'o'), # Front
    (0, 4, 7, 3, 'r'), # Left
    (1, 5, 6, 2, 't'), # Right
    (3, 2, 6, 7, 'i'), # Top
    (0, 1, 5, 4, '79'), # Bottom
]

_font_cache = {}
_last_time = 0
_angles = pygame.math.Vector3(0, 0, 0)
_loading_dot_state = 0
_loading_dot_last_update = 0

def _get_font(size):
    """Gets a monospaced font for a consistent, retro look."""
    if size in _font_cache:
        return _font_cache[size]
    try:
        font = pygame.font.SysFont('Consolas', size, bold=True)
    except:
        font = pygame.font.Font(None, size)
    _font_cache[size] = font
    return font

def draw(surface):
    """
    Draws a rotating 3D ASCII cube animation.
    The animation's state is managed internally based on time.
    Also draws a loading text at the bottom with animated dots.
    """
    global _last_time, _angles, _loading_dot_state, _loading_dot_last_update

    # --- Animation Update ---
    current_time = pygame.time.get_ticks()
    if _last_time == 0:
        _last_time = current_time
    dt = (current_time - _last_time) / 1000.0
    _last_time = current_time

    # Increment rotation angles
    _angles.x += 0.2 * dt * 360  # Y-axis spin
    _angles.y += 0.15 * dt * 360 # X-axis tilt

    surface.fill(COLOR_BACKGROUND)

    # --- 3D to 2D Projection ---
    center_x, center_y = surface.get_width() // 2, surface.get_height() // 2
    scale = 150

    rotated_vertices = []
    for vertex in VERTICES:
        rotated = vertex.rotate_y(_angles.x)
        rotated = rotated.rotate_x(_angles.y)
        rotated_vertices.append(rotated)

    # --- Depth Sorting and Rendering ---
    face_data = []
    for v1, v2, v3, v4, char in FACES:
        points = [rotated_vertices[v] for v in (v1, v2, v3, v4)]
        avg_z = sum(p.z for p in points) / 4
        face_data.append((avg_z, points, char))

    face_data.sort(key=lambda x: x[0], reverse=True)
    font = _get_font(90)

    for avg_z, points, char in face_data:
        screen_points = [(p.x * scale + center_x, p.y * scale + center_y) for p in points]
        pygame.draw.polygon(surface, COLOR_CUBE_LINES, screen_points, 4)

        text_surface = font.render(char, True, COLOR_TEXT)
        face_center_x = sum(p[0] for p in screen_points) / 4
        face_center_y = sum(p[1] for p in screen_points) / 4
        text_rect = text_surface.get_rect(center=(face_center_x, face_center_y))

        shadow_surface = font.render(char, True, COLOR_SHADOW)
        surface.blit(shadow_surface, text_rect.move(4, 4))
        surface.blit(text_surface, text_rect)

    # --- Loading Text Animation ---
    # Update dot state every 400ms
    if current_time - _loading_dot_last_update > 400:
        _loading_dot_state = (_loading_dot_state + 1) % 3
        _loading_dot_last_update = current_time

    dots = '.' * (_loading_dot_state + 1)
    loading_text = f"loading {dots}"
    loading_font = _get_font(32)
    loading_surface = loading_font.render(loading_text, True, COLOR_TEXT)
    loading_rect = loading_surface.get_rect(midbottom=(surface.get_width() // 2, surface.get_height() - 30))

    shadow_surface = loading_font.render(loading_text, True, COLOR_SHADOW)
    surface.blit(shadow_surface, loading_rect.move(2, 2))
    surface.blit(loading_surface, loading_rect)

    pygame.display.flip()
