import importlib
import random
import pygame
import hashlib
import math
import sys
import os # Import os for path checking and joining

# MODIFIED: Added import for the central assets manager
from asset_manager import assets

# A cache to store generated artwork so we don't have to recreate it every frame.
_ARTWORK_CACHE = {}
# Define the expected size for the base image file
IMAGE_BASE_SIZE = (512, 512)

# --- ART GENERATION FUNCTIONS (Original) ---

def _art_half_life(surface, rand):
    """Visual: A central shape being violently cleaved in two."""
    bg_color = (25, 20, 30)
    surface.fill(bg_color)
    w, h = surface.get_size()
    center_x, center_y = w // 2, h // 2
    radius = w // 3
    color_base = (100, 90, 110, 50)
    pygame.draw.circle(surface, color_base, (center_x, center_y), radius)
    angle = rand.uniform(0, math.pi)
    p1 = (center_x - w * math.cos(angle), center_y - w * math.sin(angle))
    p2 = (center_x + w * math.cos(angle), center_y + w * math.sin(angle))
    pygame.draw.line(surface, (255, 0, 50, 200), p1, p2, 3)
    points_for_mask = [ p1, p2, (p2[0] - h * math.sin(angle), p2[1] + h * math.cos(angle)), (p1[0] - h * math.sin(angle), p1[1] + h * math.cos(angle))]
    darken_surface = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
    pygame.draw.polygon(darken_surface, (0, 0, 0, 100), points_for_mask)
    surface.blit(darken_surface, (0, 0))

def _art_one_half(surface, rand):
    """Visual: A circle, half-filled with a pulsing, dangerous red."""
    bg_color = (20, 20, 20)
    surface.fill(bg_color)
    w, h = surface.get_size()
    center_x, center_y = w//2, h//2
    radius = w/2 - 20
    # The container
    pygame.draw.circle(surface, (100,100,100), (center_x, center_y), radius, 2)

    # --- FIX: Perform additive blending using a temporary surface ---
    # 1. Create a temporary surface to draw the circles on.
    temp_surface = pygame.Surface(surface.get_size(), pygame.SRCALPHA)

    # 2. Draw the pulsing red circles onto the temporary surface without special flags.
    for i in range(10):
        alpha = 200 - i*15
        r = radius - i*2
        pygame.draw.circle(temp_surface, (255,0,0,alpha), (center_x, center_y), r)

    # 3. Blit the temporary surface onto the main surface using the blend flag.
    clip_rect = pygame.Rect(0, 0, int(w/2), h)
    surface.set_clip(clip_rect)
    surface.blit(temp_surface, (0, 0), None, pygame.BLEND_RGBA_ADD)
    surface.set_clip(None)


def _art_bank_fraud(surface, rand):
    """Visual: A vault symbol with value leaking out as red 'risk' lines."""
    bg_color = (10, 25, 20)
    surface.fill(bg_color)
    w, h = surface.get_size()
    center_x, center_y = w//2, h//2
    # Vault door
    vault_color = (150, 150, 150)
    pygame.draw.circle(surface, vault_color, (center_x, center_y), 50, 5)
    pygame.draw.line(surface, vault_color, (center_x-15, center_y-15), (center_x+15, center_y+15), 8)
    pygame.draw.line(surface, vault_color, (center_x-15, center_y+15), (center_x+15, center_y-15), 8)
    # Leaking risk
    leak_point = (center_x + 35, center_y + 35)
    for _ in range(30):
        end_pos = (leak_point[0] + rand.uniform(10, 40), leak_point[1] + rand.uniform(10, 40))
        pygame.draw.line(surface, (200, 50, 50, 100), leak_point, end_pos)

def _art_penetration(surface, rand):
    """Visual: A central core being pierced by aggressive shards."""
    bg_color = (10, 0, 0)
    surface.fill(bg_color)
    w, h = surface.get_size()
    center_x, center_y = w // 2, h // 2
    pygame.draw.rect(surface, (150, 150, 180, 40), (center_x-20, center_y-20, 40, 40))
    for _ in range(rand.randint(7, 12)):
        angle = rand.uniform(0, 2 * math.pi)
        start_radius = w * 0.7
        end_radius = w * 0.1
        start_pos = (center_x + math.cos(angle) * start_radius, center_y + math.sin(angle) * start_radius)
        end_pos = (center_x + math.cos(angle) * end_radius, center_y + math.sin(angle) * end_radius)
        color = (rand.randint(200, 255), rand.randint(50, 100), rand.randint(80, 120))
        pygame.draw.line(surface, color, start_pos, end_pos, rand.randint(1, 3))
        pygame.draw.circle(surface, color, start_pos, rand.randint(3, 6), 1)

def _art_castration(surface, rand):
    """Visual: Even numbers (polygons) being shattered, leaving only a '1'."""
    bg_color = (40, 10, 10)
    surface.fill(bg_color)
    w, h = surface.get_size()
    for _ in range(5):
        sides = rand.choice([4, 6, 8])
        cx, cy = rand.randint(0, w), rand.randint(0, h)
        radius = rand.randint(20, 40)
        angle_offset = rand.uniform(0, 2 * math.pi)
        color = (rand.randint(50,80), rand.randint(50,80), rand.randint(50,80), rand.randint(100,150))
        points = []
        for i in range(sides):
            angle = angle_offset + (i / sides) * 2 * math.pi
            points.append((cx + math.cos(angle) * radius, cy + math.sin(angle) * radius))
        for i in range(sides):
            p1 = points[i]
            p2 = points[(i + 1) % sides]
            if rand.random() > 0.3:
                mid_x = (p1[0]+p2[0])/2 + rand.uniform(-10,10)
                mid_y = (p1[1]+p2[1])/2 + rand.uniform(-10,10)
                pygame.draw.line(surface, color, (mid_x, mid_y), p1, 2)
    one_color = (255, 220, 220)
    pygame.draw.line(surface, one_color, (w//2, h//2 - 30), (w//2, h//2 + 30), 5)
    pygame.draw.line(surface, one_color, (w//2, h//2 - 30), (w//2 - 10, h//2 - 20), 5)

def _art_amnesia(surface, rand):
    """Visual: An intricate, bright pattern (a buff) being dissolved from the center."""
    bg_color = (30, 20, 40)
    surface.fill(bg_color)
    w, h = surface.get_size()
    center_x, center_y = w//2, h//2
    # The buff pattern
    for i in range(10):
        radius = int(w/2 - i*5)
        start_angle = i*0.5
        end_angle = start_angle + math.pi * 1.5
        color = (180, 220, 255, 200 - i*10)
        pygame.draw.arc(surface, color, (center_x-radius, center_y-radius, radius*2, radius*2), start_angle, end_angle, 2)
    # The dissolving hole
    for i in range(20):
        radius = i*3
        alpha = 255 - i*10
        pygame.draw.circle(surface, (*bg_color, alpha), (center_x, center_y), radius)

def _art_troll(surface, rand):
    """Visual: A solid bridge (score) with a large, cartoonish chunk taken out of it."""
    bg_color = (30, 40, 30)
    surface.fill(bg_color)
    w, h = surface.get_size()
    bridge_y = h//2 - 10
    bridge_h = 20
    # Bridge
    pygame.draw.rect(surface, (139, 69, 19), (0, bridge_y, w, bridge_h))
    # Hole
    hole_center_x = w/2 + rand.uniform(-20, 20)
    hole_radius = 30
    points = []
    for i in range(10): # Jagged hole
        angle = (i/10) * math.pi*2
        r = hole_radius + rand.uniform(-5, 5)
        points.append((hole_center_x + math.cos(angle)*r, bridge_y + bridge_h/2 + math.sin(angle)*r))
    pygame.draw.polygon(surface, bg_color, points)

def _art_granny(surface, rand):
    """Visual: A fast-moving object being caught in a thick, viscous fluid, showing drag lines."""
    bg_color = (50, 50, 30)
    surface.fill(bg_color)
    w, h = surface.get_size()
    # Fast object
    pos = (w*0.2, h*0.5)
    color = (200, 200, 255)
    pygame.draw.circle(surface, color, pos, 15)
    # Motion blur lines (now being dragged back)
    for i in range(20):
        start_x = pos[0] - rand.uniform(5, 50)
        y = pos[1] + rand.uniform(-10, 10)
        end_x = start_x + (pos[0]-start_x) * rand.uniform(0.6, 0.8)
        drag_y = y + rand.uniform(-5, 5)
        pygame.draw.line(surface, (*color, rand.randint(20,50)), (start_x, y), (end_x, drag_y))

def _art_the_village_fool(surface, rand):
    """Visual: A jester's hat with a large '0' emblazoned on it."""
    bg_color = (40, 20, 20)
    surface.fill(bg_color)
    w, h = surface.get_size()
    center_x, center_y = w//2, h//2
    # Jester hat
    c1 = (200,50,50)
    c2 = (50,50,200)
    pygame.draw.polygon(surface, c1, [ (center_x, center_y), (center_x-40, center_y+20), (center_x-20, center_y-40)])
    pygame.draw.polygon(surface, c2, [ (center_x, center_y), (center_x+40, center_y+20), (center_x+20, center_y-40)])
    # The Zero
    font = assets.fonts['large'] 
    text = font.render("0", True, (255,255,255))
    text_rect = text.get_rect(center=(center_x, center_y+10))
    surface.blit(text, text_rect)
    
def _art_dreaded(surface, rand):
    """Visual: An eye, wide with fear, as shadowy tendrils creep in from the edges."""
    bg_color = (0,0,0)
    surface.fill(bg_color)
    w, h = surface.get_size()
    center_x, center_y = w//2, h//2
    # Eye white
    pygame.draw.circle(surface, (220, 220, 220), (center_x, center_y), 40)
    # Iris
    pygame.draw.circle(surface, (200, 50, 50), (center_x, center_y), 25)
    # Pupil
    pygame.draw.circle(surface, (0,0,0), (center_x, center_y), 10)
    # Creeping shadows
    for i in range(10):
        angle = rand.uniform(0, math.pi*2)
        start_pos = (center_x + math.cos(angle)*w/2, center_y + math.sin(angle)*w/2)
        end_pos = (center_x + math.cos(angle)*50, center_y + math.sin(angle)*50)
        pygame.draw.aaline(surface, (20,0,0,100), start_pos, end_pos)

def _art_centipede(surface, rand):
    """Visual: Three distinct shapes merging into one long, connected form."""
    bg_color = (30, 35, 30)
    surface.fill(bg_color)
    w, h = surface.get_size()
    y = h//2
    # The 3 original shapes
    pygame.draw.circle(surface, (150,200,150,50), (w*0.2, y), 20)
    pygame.draw.rect(surface, (150,200,150,50), (w*0.5-20, y-20, 40, 40))
    pygame.draw.polygon(surface, (150,200,150,50), [(w*0.8, y-20), (w*0.8-17, y+10), (w*0.8+17, y+10)])
    # The merged shape
    pygame.draw.rect(surface, (150,200,150), (w*0.2-20, y-10, w*0.6+40, 20), border_radius=10)

def _art_witchs_curse(surface, rand):
    """Visual: A bubbling cauldron with a large '1' rising from the fumes."""
    bg_color = (25, 0, 25)
    surface.fill(bg_color)
    w, h = surface.get_size()
    center_x, center_y = w//2, h*0.7
    # Cauldron
    pygame.draw.circle(surface, (30,30,30), (center_x, center_y), 40)
    # Bubbles
    for _ in range(10):
        pos = (center_x + rand.uniform(-30,30), center_y - rand.uniform(0, 10))
        pygame.draw.circle(surface, (100,200,100,100), pos, rand.randint(2,8))
    # Fumes and the '1'
    font = assets.fonts['extra_large']
    text = font.render("1", True, (150,255,150))
    for i in range(10):
        alpha = 150 - i*10
        offset_x = rand.uniform(-5,5)
        offset_y = -i*5
        text_rect = text.get_rect(center=(center_x+offset_x, center_y-20+offset_y))
        text.set_alpha(alpha)
        surface.blit(text, text_rect)
    
def _art_the_black_spot(surface, rand):
    """Visual: A stark, black, ink-like spot spreading ominously in the center."""
    bg_color = (50,50,50)
    surface.fill(bg_color)
    w, h = surface.get_size()
    center_x, center_y = w//2, h//2
    # The spot
    points = []
    for i in range(20):
        angle = (i/20)*math.pi*2
        radius = 40 + rand.uniform(-10, 10)
        points.append((center_x + math.cos(angle)*radius, center_y + math.sin(angle)*radius))
    pygame.draw.polygon(surface, (0,0,0), points)

def _art_lords_greed(surface, rand):
    """Visual: A target goal line being pushed further and further away."""
    bg_color = (40, 30, 0)
    surface.fill(bg_color)
    w, h = surface.get_size()
    # Original goal lines
    for i in range(5):
        y = h*0.7 - i * 15
        alpha = 150 - i*30
        pygame.draw.line(surface, (255,223,0,alpha), (0, y), (w,y), 2)
    # New, further goal line
    pygame.draw.line(surface, (255,223,0,255), (0, h*0.2), (w, h*0.2), 3)
    # Arrow showing the push
    mid_x = w/2
    pygame.draw.line(surface, (255,255,255,100), (mid_x, h*0.65), (mid_x, h*0.25))
    pygame.draw.polygon(surface, (255,255,255,100), [(mid_x, h*0.2), (mid_x-5, h*0.3), (mid_x+5, h*0.3)])

def _art_curse_of_midas_shadow(surface, rand):
    """Visual: A golden object casting a creeping, dark shadow that obscures everything."""
    bg_color = (10,10,10)
    surface.fill(bg_color)
    w, h = surface.get_size()
    # Gold object
    gold_pos = (w*0.2, h*0.5)
    pygame.draw.circle(surface, (255,223,0), gold_pos, 20)
    # Shadow
    shadow_points = [ (gold_pos[0]+15, gold_pos[1]-15), (w,0), (w,h), (gold_pos[0]+15, gold_pos[1]+15) ]
    pygame.draw.polygon(surface, (0,0,0,200), shadow_points)

def _art_castle_upkeep(surface, rand):
    """Visual: A imposing castle wall acting as a ceiling, preventing growth."""
    bg_color = (30, 35, 40)
    surface.fill(bg_color)
    w, h = surface.get_size()
    # Castle wall/ceiling
    wall_y = h * 0.3
    wall_color = (100,100,110)
    pygame.draw.rect(surface, wall_color, (0, 0, w, wall_y))
    for i in range(10):
        x = (i/9) * w
        pygame.draw.rect(surface, (0,0,0,50), (x-10, 0, 20, wall_y)) # Shadows
    # Blocked growth
    for i in range(5):
        start_x = w * (0.15 + i*0.15)
        start_y = h
        end_y = wall_y + rand.uniform(5,20)
        pygame.draw.line(surface, (200,100,100,150), (start_x, start_y), (start_x, end_y), 4)
        # Impact sparks
        pygame.draw.circle(surface, (255,255,100), (start_x, wall_y), 5)
    
def _art_the_scapegoat(surface, rand):
    """Visual: Multiple streams of chaotic energy converging on a single, overloaded point."""
    bg_color = (10, 10, 25)
    surface.fill(bg_color)
    w, h = surface.get_size()
    center_x, center_y = w // 2, h // 2
    target_color = (255, 50, 50)
    num_sources = rand.randint(8, 15)
    for i in range(num_sources):
        angle = (i / num_sources) * 2 * math.pi + rand.uniform(-0.1, 0.1)
        radius = w * 0.6
        start_pos = (center_x + math.cos(angle) * radius, center_y + math.sin(angle) * radius)
        points = [start_pos]
        for j in range(3):
            t = (j + 1) / 4
            points.append(((1-t)*start_pos[0] + t*center_x + rand.uniform(-20,20), (1-t)*start_pos[1] + t*center_y + rand.uniform(-20,20)))
        points.append((center_x, center_y))
        line_color = (rand.randint(180,220), rand.randint(50,100), rand.randint(50,100), rand.randint(100,200))
        pygame.draw.lines(surface, line_color, False, points, 1)

    # --- FIX: Use a temporary surface for additive blending ---
    # 1. Create a temporary surface.
    temp_surface = pygame.Surface(surface.get_size(), pygame.SRCALPHA)

    # 2. Draw the glowing circles onto the temporary surface.
    for i in range(10):
        alpha = 200 - i * 18
        radius = 5 + i * 2
        pygame.draw.circle(temp_surface, (*target_color, alpha), (center_x, center_y), radius)

    # 3. Blit the temporary surface onto the main one with the blend flag.
    surface.blit(temp_surface, (0, 0), None, pygame.BLEND_RGBA_ADD)
    
def _art_rout(surface, rand):
    """Visual: A single shattered shape causing a chain reaction of cracks on others."""
    bg_color = (40, 20, 20)
    surface.fill(bg_color)
    w, h = surface.get_size()
    # Other shapes
    positions = [ (w*0.2, h*0.3), (w*0.8, h*0.3), (w*0.2, h*0.7), (w*0.8, h*0.7) ]
    for pos in positions:
        pygame.draw.circle(surface, (150,150,180), pos, 20, 2)
    # Shattered shape
    center_pos = (w//2, h//2)
    for _ in range(10):
        angle = rand.uniform(0, math.pi*2)
        pygame.draw.line(surface, (200,200,200), center_pos, (center_pos[0]+math.cos(angle)*25, center_pos[1]+math.sin(angle)*25))
    # Chain reaction cracks
    for pos in positions:
        angle_to_center = math.atan2(h//2-pos[1], w//2-pos[0])
        start_pos = (pos[0]+math.cos(angle_to_center)*20, pos[1]+math.sin(angle_to_center)*20)
        end_pos = (start_pos[0]+math.cos(angle_to_center)*10, start_pos[1]+math.sin(angle_to_center)*10)
        pygame.draw.line(surface, (255,100,100), start_pos, end_pos)

def _art_peasants_lot(surface, rand):
    """Visual: Several varied shapes and colors all being crushed down to a single, small, uniform shape."""
    bg_color = (40, 35, 30)
    surface.fill(bg_color)
    w, h = surface.get_size()
    # Crushing force from above
    pygame.draw.rect(surface, (20,20,20,150), (0,0,w,h*0.4))
    # Original shapes
    for _ in range(10):
        x = rand.randint(0,w)
        y = rand.randint(h//2, h)
        size = rand.randint(10,25)
        color = (rand.randint(100,200), rand.randint(100,200), rand.randint(100,200))
        pygame.draw.rect(surface, color, (x,y,size,size))
    # Crushed result
    for i in range(15):
        pos = (w*(i+1)/16, h*0.45)
        pygame.draw.circle(surface, (150,150,150), pos, 3)

def _art_specters_drain(surface, rand):
    """Visual: A central ghostly form drawing faint lines of energy from surrounding points."""
    bg_color = (20, 20, 35)
    surface.fill(bg_color)
    w, h = surface.get_size()
    center_x, center_y = w//2, h//2
    # Specter
    specter_color = (180, 200, 255)
    for i in range(15):
        radius = 10 + i*2
        alpha = 100 - i*5
        pygame.draw.circle(surface, (*specter_color, alpha), (center_x, center_y), radius, 1)
    # Surrounding points
    for i in range(8):
        angle = (i/8)*math.pi*2
        pos = (center_x + math.cos(angle)*70, center_y + math.sin(angle)*70)
        pygame.draw.circle(surface, (255,223,0,150), pos, 5)
        # Drain line
        pygame.draw.aaline(surface, (*specter_color, 80), pos, (center_x, center_y))

def _art_jimbos_folly(surface, rand):
    """Visual: A scale, wildly unbalanced, with a question mark hovering above."""
    bg_color = (40, 40, 40)
    surface.fill(bg_color)
    w, h = surface.get_size()
    pivot = (w/2, h*0.8)
    # Scale beam
    angle = rand.choice([-0.4, 0.4])
    p1 = (pivot[0] - math.cos(angle)*60, pivot[1] - math.sin(angle)*60)
    p2 = (pivot[0] + math.cos(angle)*60, pivot[1] + math.sin(angle)*60)
    pygame.draw.line(surface, (150,150,150), p1, p2, 3)
    # Buckets
    pygame.draw.circle(surface, (150,150,150), p1, 20, 2)
    pygame.draw.circle(surface, (150,150,150), p2, 20, 2)
    # Question mark
    font = assets.fonts['extra_large']
    text = font.render("?", True, (255,255,255))
    text_rect = text.get_rect(center=(w//2, h//2 - 20))
    surface.blit(text, text_rect)

def _art_sudden_dread(surface, rand):
    """Visual: A calm, serene pattern of dots, with a sudden, violent erasure sweeping across it."""
    bg_color = (20, 30, 40)
    surface.fill(bg_color)
    w, h = surface.get_size()
    # Serene dots
    for i in range(100):
        pos = (rand.randint(0,w), rand.randint(0,h))
        pygame.draw.circle(surface, (150,200,255,100), pos, 2)
    # Erasure sweep
    erase_x = w*0.3
    erase_width = 30
    points = [(erase_x, 0), (erase_x+erase_width, 0), (erase_x-erase_width, h), (erase_x-erase_width*2, h)]
    pygame.draw.polygon(surface, (255,50,50,150), points)

def _art_humbling_blow(surface, rand):
    """Visual: A row of shining pillars, with one randomly being struck by a dark bolt and greyed out."""
    bg_color = (30, 30, 30)
    surface.fill(bg_color)
    w, h = surface.get_size()
    num_pillars = 5
    struck_pillar = rand.randint(0, num_pillars-1)
    for i in range(num_pillars):
        x = w * (i+1)/(num_pillars+1)
        if i == struck_pillar:
            color = (80, 80, 80)
            # Bolt
            pygame.draw.line(surface, (50,50,50), (x,0), (x,h*0.7), 4)
        else:
            color = (255, 223, 0)
        pygame.draw.rect(surface, color, (x-10, h*0.3, 20, h*0.7))

def _art_bureaucracy(surface, rand):
    """Visual: Values moving towards a median line, with arrows indicating the direction of change."""
    bg_color = (25, 25, 35)
    surface.fill(bg_color)
    w, h = surface.get_size()
    center_y = h // 2
    pygame.draw.line(surface, (150, 150, 150), (0, center_y), (w, center_y), 1)
    for _ in range(15):
        start_x = rand.randint(0, w)
        start_y = rand.randint(center_y + 10, h)
        end_y = start_y - rand.randint(10, 30)
        color = (180, 220, 180, rand.randint(100, 200))
        pygame.draw.line(surface, color, (start_x, start_y), (start_x, end_y))
        pygame.draw.polygon(surface, color, [(start_x, end_y), (start_x-3, end_y+5), (start_x+3, end_y+5)])
    for _ in range(15):
        start_x = rand.randint(0, w)
        start_y = rand.randint(0, center_y - 10)
        end_y = start_y + rand.randint(10, 30)
        color = (220, 180, 180, rand.randint(100, 200))
        pygame.draw.line(surface, color, (start_x, start_y), (start_x, end_y))
        pygame.draw.polygon(surface, color, [(start_x, end_y), (start_x-3, end_y-5), (start_x+3, end_y-5)])

def _art_the_plague(surface, rand):
    """Visual: A sickly green, corrupted cell spreading tendrils to its neighbors."""
    bg_color = (30, 40, 30)
    surface.fill(bg_color)
    w, h = surface.get_size()
    center_x, center_y = w // 2, h // 2
    plague_palette = [(120, 180, 50), (150, 200, 80), (80, 140, 40)]
    for _ in range(40):
        pos = (rand.randint(0, w), rand.randint(0, h))
        radius = rand.randint(5, 15)
        color = (rand.randint(40,60), rand.randint(60,90), rand.randint(70,100), rand.randint(50,100))
        pygame.draw.circle(surface, color, pos, radius)
    plague_color = rand.choice(plague_palette)
    pygame.draw.circle(surface, plague_color, (center_x, center_y), 30)
    pygame.draw.circle(surface, (0,0,0,50), (center_x, center_y), 25)
    for i in range(rand.randint(5, 8)):
        angle = rand.uniform(0, 2 * math.pi)
        length = rand.uniform(40, 80)
        end_pos = (center_x + math.cos(angle) * length, center_y + math.sin(angle) * length)
        mid_pos = ((center_x+end_pos[0])/2 + rand.uniform(-20,20), (center_y+end_pos[1])/2 + rand.uniform(-20,20))
        pygame.draw.line(surface, plague_color, (center_x, center_y), mid_pos, 2)
        pygame.draw.line(surface, plague_color, mid_pos, end_pos, 2)
        pygame.draw.circle(surface, plague_color, end_pos, 5)

# --- NEW FALLBACK ART GENERATION ---
def _art_fallback_debuff(surface, rand):
    """A generic, menacing pattern for debuffs without specific art."""
    bg_color = (rand.randint(20, 40), rand.randint(10, 25), rand.randint(10, 25))
    surface.fill(bg_color)
    w, h = surface.get_size()
    center_x, center_y = w // 2, h // 2
    num_lines = rand.randint(15, 25)
    for _ in range(num_lines):
        angle = rand.uniform(0, 2 * math.pi)
        start_radius = rand.uniform(w * 0.1, w * 0.3)
        end_radius = rand.uniform(w * 0.4, w * 0.6)
        start_pos = (center_x + math.cos(angle) * start_radius, center_y + math.sin(angle) * start_radius)
        end_pos = (center_x + math.cos(angle) * end_radius, center_y + math.sin(angle) * end_radius)
        color = (rand.randint(180, 220), rand.randint(40, 80), rand.randint(40, 80), rand.randint(50, 150))
        pygame.draw.line(surface, color, start_pos, end_pos, rand.randint(1, 2))

# --- ART DISPATCHER ---
_ART_GENERATORS = {
    'half_life': _art_half_life,
    'one_half': _art_one_half,
    'bank_fraud': _art_bank_fraud,
    'penetration': _art_penetration,
    'castration': _art_castration,
    'amnesia': _art_amnesia,
    'troll': _art_troll,
    'granny': _art_granny,
    'the_village_fool': _art_the_village_fool,
    'dreaded': _art_dreaded,
    'centipede': _art_centipede,
    'witchs_curse': _art_witchs_curse,
    'the_black_spot': _art_the_black_spot,
    'lords_greed': _art_lords_greed,
    'curse_of_midas_shadow': _art_curse_of_midas_shadow,
    'castle_upkeep': _art_castle_upkeep,
    'the_scapegoat': _art_the_scapegoat,
    'rout': _art_rout,
    'peasants_lot': _art_peasants_lot,
    'specters_drain': _art_specters_drain,
    'jimbos_folly': _art_jimbos_folly,
    'sudden_dread': _art_sudden_dread,
    'humbling_blow': _art_humbling_blow,
    'bureaucracy': _art_bureaucracy,
    'the_plague': _art_the_plague,
}

def _generate_procedural_pattern(surface, seed_name):
    """Wrapper for procedural generation."""
    seed = int(hashlib.sha256(seed_name.encode('utf-8')).hexdigest(), 16) % (10**8)
    rand = random.Random(seed)
    art_func = _ART_GENERATORS.get(seed_name)
    if art_func and callable(art_func):
        art_func(surface, rand)
    else:
        _art_fallback_debuff(surface, rand)



def _load_base_artwork(debuff_id):
    try:
        IMAGE_BASE_SIZE  # noqa: F821
    except NameError:
        IMAGE_BASE_SIZE = (512, 512)

    cache_key = f"{debuff_id}_base_{IMAGE_BASE_SIZE[0]}x{IMAGE_BASE_SIZE[1]}"
    if cache_key in _ARTWORK_CACHE:
        return _ARTWORK_CACHE[cache_key]
    
    # 1. Permanent Penalty Exclusion (Pattern Gen)
    if debuff_id.endswith('_loss') or debuff_id.endswith('_penalty'):
        base_art_surface = pygame.Surface(IMAGE_BASE_SIZE, pygame.SRCALPHA)
        _generate_procedural_pattern(base_art_surface, debuff_id)
        _ARTWORK_CACHE[cache_key] = base_art_surface
        return base_art_surface

    base_art_surface = None
    tried = []

    # --- NEW: Check Asset Manager Cache (Extracted from debuffs.dll) ---
    cache_path = assets.get_cache_path("debuffs", f"{debuff_id}.png")
    tried.append(cache_path)

    if os.path.exists(cache_path):
        try:
            base_art_surface = pygame.image.load(cache_path).convert_alpha()
        except Exception as e:
            print(f"[debuffs] Cache load failed: {e}")

    # --- Fallback: Disk ---
    if base_art_surface is None:
        module_dir = os.path.dirname(os.path.abspath(__file__))
        candidate1 = os.path.join(module_dir, "debuffs", f"{debuff_id}.png")
        tried.append(candidate1)

        if getattr(sys, "_MEIPASS", None):
            candidate2 = os.path.join(sys._MEIPASS, "debuffs", f"{debuff_id}.png")
            tried.append(candidate2)
            
        for p in (candidate1, getattr(sys, "_MEIPASS", None) and candidate2 or None):
            if not p: continue
            if os.path.isfile(p):
                try:
                    base_art_surface = pygame.image.load(p).convert_alpha()
                    break
                except: pass

    if base_art_surface is None:
        # Fallback to procedural generation if image is missing
        print(f"[debuffs] Image failed to load for '{debuff_id}'. Falling back to procedural art.")
        base_art_surface = pygame.Surface(IMAGE_BASE_SIZE, pygame.SRCALPHA)
        _generate_procedural_pattern(base_art_surface, debuff_id)
    
    if base_art_surface.get_size() != IMAGE_BASE_SIZE:
        base_art_surface = pygame.transform.smoothscale(base_art_surface, IMAGE_BASE_SIZE)

    _ARTWORK_CACHE[cache_key] = base_art_surface
    return base_art_surface
def get_artwork(debuff_id, size):
    """
    Gets the requested size artwork for a debuff. Loads the 512x512 base image,
    and scales it to the desired size.
    """
    base_art_surface = _load_base_artwork(debuff_id)
    
    # 1. If the requested size matches the base size, return the base art directly
    if size == IMAGE_BASE_SIZE:
        return base_art_surface

    # 2. Check cache for the specific size
    cache_key = f"{debuff_id}_scaled_{size[0]}x{size[1]}"
    if cache_key in _ARTWORK_CACHE:
        return _ARTWORK_CACHE[cache_key]

    # 3. Scale it to the requested size (smoothscale for best quality)
    try:
        scaled_surface = pygame.transform.smoothscale(base_art_surface, size)
    except ValueError:
        # Fallback if size is invalid (e.g., zero or negative)
        # print(f"Error scaling debuff '{debuff_id}' to size {size}. Using base size.")
        scaled_surface = base_art_surface

    # 4. Cache and return the scaled surface
    _ARTWORK_CACHE[cache_key] = scaled_surface
    return scaled_surface


def get_inventory_thumbnail(debuff_id, size):
    """
    Gets the thumbnail artwork for a debuff by calling get_artwork.
    """
    return get_artwork(debuff_id, size)
    
# --- Helper Functions ---

def get_random_card(game_module, count=1, living_only=True):
    """Gets one or more random cards from all cards in play."""
    card_pool = [c for c in game_module.get_all_cards() if c.alive] if living_only else game_module.get_all_cards()
    if not card_pool:
        return []
    if len(card_pool) < count:
        return card_pool
    return random.sample(card_pool, count)

def show_debuff_popup(game_module, debuff_id):
    """Triggers the UI popup for a new debuff."""
    if not hasattr(game_module, 'current_play_style') or game_module.current_play_style != 'Ancient':
        game_module.coins += 5
    game_module.show_debuff_popup = True
    game_module.current_debuff_info = DEBUFF_DATA[debuff_id]
    game_module.current_debuff_info['id'] = debuff_id # Ensure ID is in the dict

def apply_debuff(debuff_id, game_module):
    """Applies the effect of a chosen debuff."""
    if debuff_id in DEBUFF_DATA:
        debuff = DEBUFF_DATA[debuff_id]
        if 'apply' in debuff and callable(debuff['apply']):
            debuff['apply'](game_module)
            # For non-instant debuffs, add them to the active list
            if not debuff.get('instant', False):
                duration = debuff.get('duration')
                game_module.active_debuffs[debuff_id] = {'duration': duration} if duration else {}


# --- Debuff Implementation Functions (Original 25) ---

def _apply_half_life(game_module):
    targets = get_random_card(game_module, count=2)
    for card in targets:
        card.value //= 2
        card.flash_timer = 60
        card._mark_dirty()

def _apply_one_half(game_module):
    targets = get_random_card(game_module, count=1)
    if targets:
        # Risk is clicks * 2. So 50% risk is 25 clicks.
        targets[0].clicks = 25
        targets[0].flash_timer = 60
        targets[0]._mark_dirty()

def _apply_bank_fraud(game_module):
    targets = get_random_card(game_module, count=1)
    if targets:
        risk = targets[0].get_risk_percentage()
        targets[0].value = max(1, targets[0].value - risk)
        targets[0].flash_timer = 60
        targets[0]._mark_dirty()

def _apply_penetration(game_module):
    targets = get_random_card(game_module, count=1)
    if targets:
        targets[0].statuses.add('locked')
        targets[0].debuff_timers['locked'] = 2 # Lasts for this turn and the next
        targets[0].flash_timer = 60
        targets[0]._mark_dirty()

def _apply_castration(game_module):
    """Finds all even valued cards and sets their value to 1."""
    for card in game_module.get_all_cards():
        if card.value % 2 == 0 and card.alive:
            card.value = 1
            card.flash_timer = 60
            card._mark_dirty()

def _apply_amnesia(game_module):
    if game_module.active_buffs:
        buff_to_remove = random.choice(list(game_module.active_buffs.keys()))
        del game_module.active_buffs[buff_to_remove]

def _apply_troll(game_module):
    if 'troll' in game_module.active_debuffs:
        game_module.active_debuffs['troll']['count'] += 1
    else:
        game_module.active_debuffs['troll'] = {'count': 1}

def _apply_granny(game_module):
    # This is a duration debuff, handled in the main loop
    pass

def _apply_the_village_fool(game_module):
    targets = get_random_card(game_module, count=1)
    if targets:
        target_card = targets[0]
        target_card.value = 0
        target_card.statuses.add('dud')
        target_card.flash_timer = 60
        target_card._mark_dirty()

def _apply_dreaded(game_module):
    # This is a duration debuff, state is added in apply_debuff
    pass

def _apply_centipede(game_module):
    # Flatten the list to target individual cards, not stacks
    all_cards = [c for c in game_module.get_all_cards() if c.alive]
    
    if len(all_cards) >= 3:
        targets = all_cards[:3]
        primary_card = targets[0]
        
        total_value = sum(c.value for c in targets)
        
        primary_card.value = total_value
        primary_card.flash_timer = 60
        primary_card._mark_dirty()
        
        # Carefully remove the other 2 cards from their respective locations
        for card_to_remove in targets[1:]:
            # If it's a top-level card (head of a stack)
            if card_to_remove in game_module.cards:
                game_module.cards.remove(card_to_remove)
            # If it's inside a stack
            elif card_to_remove.parent_card:
                if card_to_remove in card_to_remove.parent_card.stacked_cards:
                    card_to_remove.parent_card.stacked_cards.remove(card_to_remove)
            
            # Ensure it's marked dead so it isn't processed further
            card_to_remove.alive = False
            
        game_module.reposition_cards()

def _apply_witchs_curse(game_module):
    # This is a one-time debuff, state is added in apply_debuff
    pass

def _apply_the_black_spot(game_module):
    targets = get_random_card(game_module, count=1)
    if targets:
        targets[0].statuses.add('marked_for_death')
        targets[0].debuff_timers['marked_for_death'] = 3 # Dies at the start of the 3rd turn from now
        targets[0].flash_timer = 60
        targets[0]._mark_dirty()

def _apply_lords_greed(game_module):
    # This is a permanent debuff, state added in apply_debuff
    pass

def _apply_curse_of_midas_shadow(game_module):
    game_module.hide_map_ui = True

def _apply_castle_upkeep(game_module):
    # This is a duration debuff, state is added in apply_debuff
    pass

def _apply_the_scapegoat(game_module):
    all_cards = [c for c in game_module.get_all_cards() if c.alive]
    if len(all_cards) > 1:
        target_card = random.choice(all_cards)
        total_risk_from_others = 0
        for card in all_cards:
            if card is not target_card:
                total_risk_from_others += card.clicks
        target_card.clicks += total_risk_from_others
        target_card.flash_timer = 60
        target_card._mark_dirty()

def _apply_rout(game_module):
    # This is a permanent debuff, state is added in apply_debuff
    pass

def _apply_peasants_lot(game_module):
    targets = [c for c in game_module.get_all_cards() if c.alive and c.value < 4]
    for card in targets:
        card.value = 1
        card.flash_timer = 30
        card._mark_dirty()

def _apply_specters_drain(game_module):
    # REMOVED: if len(game_module.get_all_cards()) < game_module.max_cards:
    # Always spawn the card; add_new_card() will automatically stack it if the board is full.
    specter_card = game_module.add_new_card(value=0)
    specter_card.statuses.add('specter')
    specter_card._mark_dirty()
    game_module.reposition_cards()
    
    if specter_card.parent_card:
        start_pos = specter_card.parent_card.get_screen_rect().center
    else:
        specter_card.rect.topleft = (specter_card.target_x, specter_card.target_y)
        specter_card.is_moving = False
        start_pos = specter_card.rect.center
    specter_card.pop_in_animation.start(start_pos)

def _apply_jimbos_folly(game_module):
    roll = random.random()
    if roll <= 0.25: # 25%
        new_card = game_module.add_new_card()
        game_module.reposition_cards()
        if new_card.parent_card:
            start_pos = new_card.parent_card.get_screen_rect().center
        else:
            new_card.rect.topleft = (new_card.target_x, new_card.target_y)
            new_card.is_moving = False
            start_pos = new_card.rect.center
        new_card.pop_in_animation.start(start_pos)
    elif roll <= 0.75: # 50%
        if len(game_module.cards) >= 2:
            targets = random.sample(game_module.cards, 2)
            for card in targets:
                card.trigger_shatter_effect(game_module.sky_background)

def _apply_sudden_dread(game_module):
    cards_to_delete = [c for c in game_module.get_all_cards() if c.alive and c.get_risk_percentage() <= 4]
    for card in cards_to_delete:
        card.trigger_shatter_effect(game_module.sky_background)

def _apply_humbling_blow(game_module):
    # This is a duration debuff, handled in start_turn
    pass

def _apply_bureaucracy(game_module):
    all_cards = [c for c in game_module.get_all_cards() if c.alive]
    for card in all_cards:
        if card.value < 5:
            card.value += 1
        elif card.value > 5:
            card.value = max(1, card.value - 1)
        card.flash_timer = 30
        card._mark_dirty()

def _apply_the_plague(game_module):
    targets = get_random_card(game_module, count=1)
    if targets:
        targets[0].statuses.add('plagued')
        targets[0].flash_timer = 60
        targets[0]._mark_dirty()

# --- Debuff Implementation Functions (New 34) ---

def _apply_rust(game_module):
    for card in game_module.get_all_cards():
        if card.alive and card.value > 20:
            card.value -= 5
            card.flash_timer = 30
            card._mark_dirty()

def _apply_economic_downturn(game_module):
    num_cards = len(game_module.get_all_cards())
    game_module.coins = max(0, game_module.coins - num_cards)


def _apply_re_education(game_module):
    all_cards = [c for c in game_module.get_all_cards() if c.alive]
    if not all_cards: return
    avg_value = sum(c.value for c in all_cards) // len(all_cards)
    for card in all_cards:
        if card.value > avg_value:
            card.value = avg_value
            card.flash_timer = 30
            card._mark_dirty()

def _apply_obsolescence(game_module):
    if not game_module.cards: return
    num_to_halve = len(game_module.cards) // 5 + 1
    for i in range(min(num_to_halve, len(game_module.cards))):
        card = game_module.cards[i]
        card.value = max(1, card.value // 2)
        card.flash_timer = 30
        card._mark_dirty()

def _apply_paranoia(game_module):
    for card in game_module.get_all_cards():
        if card.alive:
            card.clicks += 3
            card.flash_timer = 30
            card._mark_dirty()


def _apply_contagion(game_module):
    all_cards = [c for c in game_module.get_all_cards() if c.alive]
    if not all_cards: return
    max_clicks = max(c.clicks for c in all_cards)
    for card in all_cards:
        card.clicks = max_clicks
        card.flash_timer = 30
        card._mark_dirty()

def _apply_feedback_loop(game_module):
    for card in game_module.get_all_cards():
        if card.alive:
            card.clicks += card.lives
            card.flash_timer = 30
            card._mark_dirty()

def _apply_fragility(game_module):
    for card in game_module.get_all_cards():
        if card.alive:
            card.clicks = min(25, card.clicks * 2)
            card.flash_timer = 30
            card._mark_dirty()

def _apply_famine(game_module):
    for card in game_module.get_all_cards():
        if card.alive and card.lives > 1:
            card.lives -= 1
            card.flash_timer = 30
            card._mark_dirty()

def _apply_vampirism(game_module):
    all_cards = [c for c in game_module.get_all_cards() if c.alive]
    if not all_cards: return
    target_card = max(all_cards, key=lambda c: c.lives)
    lives_lost = target_card.lives // 2
    if lives_lost > 0:
        target_card.lives -= lives_lost
        if game_module.current_boss:
            game_module.current_boss['hp'] += lives_lost
        target_card.flash_timer = 30
        target_card._mark_dirty()

def _apply_glassification(game_module):
    for card in game_module.get_all_cards():
        if card.alive:
            card.lives = 1
            card.flash_timer = 30
            card._mark_dirty()

def _apply_regression(game_module):
    all_cards = [c for c in game_module.get_all_cards() if c.alive]
    if not all_cards: return
    target_card = max(all_cards, key=lambda c: c.value)
    original_value = target_card.value
    target_card.trigger_shatter_effect(game_module.sky_background)
    v1 = original_value // 2
    v2 = original_value - v1
    game_module.add_new_card(value=v1)
    game_module.add_new_card(value=v2)
    game_module.reposition_cards()

def _apply_decay(game_module):
    # FIX: Target highest value card, not random
    all_cards = [c for c in game_module.get_all_cards() if c.alive]
    if all_cards:
        target = max(all_cards, key=lambda c: c.value)
        target.value = max(1, target.value - 6)
        target.flash_timer = 30
        target._mark_dirty()

def _apply_heavy_chains(game_module):
    # FIX: Target highest value card, not random
    all_cards = [c for c in game_module.get_all_cards() if c.alive]
    if all_cards:
        target = max(all_cards, key=lambda c: c.value)
        target.statuses.add('locked')
        # Lasts for this turn and the next 2 (total 3 turns locked)
        target.debuff_timers['locked'] = 3
        target.flash_timer = 60
        target._mark_dirty()

def _apply_collateral_damage(game_module):
    if len(game_module.cards) < 2: return
    
    # FIX: Find the absolute riskiest card (checking inside stacks too)
    all_cards = [c for c in game_module.get_all_cards() if c.alive]
    if not all_cards: return
    
    riskiest_card = max(all_cards, key=lambda c: c.clicks)
    
    # Find the top-level stack that contains this card to determine "neighbors"
    top_level_parent = riskiest_card
    while top_level_parent.parent_card:
        top_level_parent = top_level_parent.parent_card
        
    # Ensure the parent is in the main list (sanity check)
    if top_level_parent not in game_module.cards:
        return
        
    idx = game_module.cards.index(top_level_parent)
    
    cards_to_destroy = []
    if idx > 0:
        cards_to_destroy.append(game_module.cards[idx-1])
    if idx < len(game_module.cards) - 1:
        cards_to_destroy.append(game_module.cards[idx+1])

    for card in cards_to_destroy:
        card.trigger_shatter_effect(game_module.sky_background)

def _apply_blizzard(game_module):
    random.shuffle(game_module.cards)
    game_module.reposition_cards()

def _apply_short_term_memory(game_module):
    all_cards = [c for c in game_module.get_all_cards() if c.alive]
    if not all_cards: return
    highest_card = max(all_cards, key=lambda c: c.value)
    highest_card.trigger_shatter_effect(game_module.sky_background)
    game_module.add_new_card(value=game_module.last_product)
    game_module.reposition_cards()

def _apply_unraveling(game_module):
    cards_to_destroy = []
    # First, collect all top cards from stacks that need to be destroyed.
    for card in game_module.cards:
        if card.stacked_cards:
            top_card = card.stacked_cards[-1]
            cards_to_destroy.append(top_card)
    
    for card in cards_to_destroy:
        card.trigger_shatter_effect(game_module.sky_background)

def _apply_tithe(game_module):
    game_module.coins = int(game_module.coins * 0.75)

def _apply_tax_season(game_module):
    game_module.coins = max(0, game_module.coins - len(game_module.get_all_cards()))

def _apply_inflation(game_module):
    splits_lost = game_module.split
    game_module.split = 0
    for _ in range(splits_lost):
        target = get_random_card(game_module, 1)
        if target:
            target[0].value = max(1, target[0].value - 2)
            target[0].flash_timer = 30
            target[0]._mark_dirty()

def _apply_poverty(game_module):
    if game_module.coins > 10:
        game_module.coins = 10

def _apply_stagnation(game_module):
    game_module.score = max(0, game_module.score - game_module.last_product)

def _apply_boss_favor(game_module):
    if game_module.current_boss:
        max_hp = game_module.current_boss.get('max_hp', game_module.current_boss['hp'] / (random.uniform(0.1,0.9) or 1))
        heal_amount = int(max_hp * 0.15)
        game_module.current_boss['hp'] += heal_amount

def _apply_miscalculation(game_module):
    game_module.score //= 2

def _apply_doubt(game_module):
    game_module.score = int(game_module.score * 1.2)

def _apply_chaos(game_module):
    targets = get_random_card(game_module, 3)
    if len(targets) == 3:
        values = [c.value for c in targets]
        random.shuffle(values)
        for i, card in enumerate(targets):
            card.value = values[i]
            card.flash_timer = 30
            card._mark_dirty()

def _apply_disorder(game_module):
    if len(game_module.cards) >= 2:
        first_card = game_module.cards[0]
        last_card = game_module.cards[-1]
        first_val = first_card.value
        last_lives = last_card.lives
        first_card.value = max(1, last_lives)
        last_card.lives = first_val
        first_card.flash_timer = 30
        last_card.flash_timer = 30
        first_card._mark_dirty()
        last_card._mark_dirty()

def _apply_magnetic_repulsion(game_module):
    all_cards = [c for c in game_module.get_all_cards() if c.alive]
    if len(all_cards) >= 2:
        min_card = min(all_cards, key=lambda c: c.value)
        max_card = max(all_cards, key=lambda c: c.value)
        min_card.value = max(1, min_card.value - 10)
        max_card.value += 10
        min_card.flash_timer = 30
        max_card.flash_timer = 30
        min_card._mark_dirty()
        max_card._mark_dirty()

def _apply_ignorance(game_module):
    # Target 5 random cards
    targets = get_random_card(game_module, 5)
    for card in targets:
        card.statuses.add('ignorant')
        # Lasts for this turn and the next
        card.debuff_timers['ignorant'] = 2 
        card.flash_timer = 30
        card._mark_dirty()

def _apply_isolation(game_module):
    all_cards = [c for c in game_module.get_all_cards() if c.alive]
    if all_cards:
        lowest_card = min(all_cards, key=lambda c: c.value)
        lowest_card.statuses.add('locked')
        lowest_card.debuff_timers['locked'] = 2
        lowest_card.flash_timer = 60
        lowest_card._mark_dirty()

def _apply_gravity_well(game_module):
    # Sets all cards with value 5 to value 1
    for card in game_module.get_all_cards():
        if card.alive and card.value == 5:
            card.value = 1
            card.flash_timer = 60
            card._mark_dirty()

            
def _apply_leech(game_module):
    all_cards = [c for c in game_module.get_all_cards() if c.alive]
    if len(all_cards) >= 2:
        highest_card = max(all_cards, key=lambda c: c.value)
        for card in all_cards:
            if card is not highest_card:
                card.value = max(1, card.value - 2)
                card.flash_timer = 30
                card._mark_dirty()

def _apply_weight_of_the_crown(game_module):
    all_cards = [c for c in game_module.get_all_cards() if c.alive]
    if all_cards:
        highest_card = max(all_cards, key=lambda c: c.value)
        highest_card.clicks = min(25, highest_card.clicks + 10)
        highest_card.flash_timer = 30
        highest_card._mark_dirty()


# --- Debuff Data Dictionary ---

DEBUFF_DATA = {
    # Original 25
    'half_life': {'name': 'Half Life', 'description': 'Two random cards have their value halved (rounded down).', 'apply': _apply_half_life, 'instant': True},
    'one_half': {'name': '1/2', 'description': "Sets a random card's risk to 50%.", 'apply': _apply_one_half, 'instant': True},
    'bank_fraud': {'name': 'Bank Fraud', 'description': 'Subtracts the risk percentage from a random card\'s value (min 1).', 'apply': _apply_bank_fraud, 'instant': True},
    'penetration': {'name': 'Penetration', 'description': 'A random card is locked for one turn and cannot be tapped.', 'apply': _apply_penetration, 'instant': True},
    'castration': {'name': 'Castration', 'description': 'Your even valued cards are set to one.', 'apply': _apply_castration, 'instant': True},
    'amnesia': {'name': 'Amnesia', 'description': 'Lose a random active buff.', 'apply': _apply_amnesia, 'instant': True},
    'troll': {'name': 'Troll', 'description': 'Your next total score is reduced by 15%. This effect is stackable.', 'apply': _apply_troll, 'instant': True},
    'granny': {'name': 'Granny', 'description': 'For this turn, your game speed is set to 0.25x.', 'apply': _apply_granny, 'duration': 1},
    'the_village_fool': {'name': 'The Village Fool', 'description': "A random card becomes a 'DUD' with 0 value.", 'apply': _apply_the_village_fool, 'instant': True},
    'dreaded': {'name': 'Dreaded', 'description': 'For 5 turns, risk increases twice as fast (4% per tap).', 'apply': _apply_dreaded, 'duration': 6},
    'centipede': {'name': 'Centipede', 'description': 'Your first 3 cards combine into one.', 'apply': _apply_centipede, 'instant': True},
    'witchs_curse': {'name': 'Witch\'s Curse', 'description': "Your next tap sets that card's value to 1.", 'apply': _apply_witchs_curse},
    'the_black_spot': {'name': 'The Black Spot', 'description': 'A random card is marked for death and will be removed in 2 turns.', 'apply': _apply_the_black_spot, 'instant': True},
    'lords_greed': {'name': 'Lord\'s Greed', 'description': 'Permanently increase the score required to win by 10%.', 'apply': _apply_lords_greed},
    'curse_of_midas_shadow': {'name': 'Curse of Midas\'s Shadow', 'description': 'Hides the map UI for the rest of the game.', 'apply': _apply_curse_of_midas_shadow, 'instant': True},
    'castle_upkeep': {'name': 'Castle Upkeep', 'description': "For 5 turns, your cards can't exceed value 11.", 'apply': _apply_castle_upkeep, 'duration': 6},
    'the_scapegoat': {'name': 'The Scapegoat', 'description': 'One card receives the combined risk from all other cards.', 'apply': _apply_the_scapegoat, 'instant': True},
    'rout': {'name': 'Rout', 'description': 'If a card breaks, all other cards gain 2% risk. Permanent.', 'apply': _apply_rout},
    'peasants_lot': {'name': 'Peasant\'s Lot', 'description': 'Cards with value below 4 are reset to 1.', 'apply': _apply_peasants_lot, 'instant': True},
    'specters_drain': {'name': 'Specter\'s Drain', 'description': "A permanent 'Specter' card is added that steals 1 value from all cards each turn.", 'apply': _apply_specters_drain, 'instant': True},
    'jimbos_folly': {'name': 'Jimbo\'s Folly', 'description': '25% chance to gain a card, 50% chance to lose two cards.', 'apply': _apply_jimbos_folly, 'instant': True},
    'sudden_dread': {'name': 'Sudden Dread', 'description': 'All cards with less than 4% risk are destroyed.', 'apply': _apply_sudden_dread, 'instant': True},
    'humbling_blow': {'name': 'Humbling Blow', 'description': 'Every turn, a random card will not contribute to the product.', 'apply': _apply_humbling_blow},
    'bureaucracy': {'name': 'Bureaucracy', 'description': 'All cards with a value less than 5 gain 1 value. All cards with a value greater than 5 lose 1 value.', 'apply': _apply_bureaucracy, 'instant': True},
    'the_plague': {'name': 'The Plague', 'description': 'A card loses 1 value each turn. At value 1, it spreads to its neighbors.', 'apply': _apply_the_plague},

    # New 34
    'rust': {'name': 'Rust', 'description': 'All cards with a value over 20 lose 5 value.', 'apply': _apply_rust, 'instant': True},
    'economic_downturn': {'name': 'Economic Downturn', 'description': 'Lose coins equal to the number of cards you have.', 'apply': _apply_economic_downturn, 'instant': True},
    'decay': {'name': 'Decay', 'description': 'Your highest value card loses 6 value.', 'apply': _apply_decay, 'instant': True},
    're_education': {'name': 'Re-education', 'description': 'All cards with a value above the current average are set to that average. Cards below the average are unaffected.', 'apply': _apply_re_education, 'instant': True},
    'obsolescence': {'name': 'Obsolescence', 'description': 'The oldest cards in your hand have their value halved. The number of cards affected increases for every 5 cards you own (1-4 cards: 1 halved, 5-9: 2 halved, etc.).', 'apply': _apply_obsolescence, 'instant': True},
    'paranoia': {'name': 'Paranoia', 'description': 'All cards instantly gain 3 clicks (6% risk).', 'apply': _apply_paranoia, 'instant': True},
    'heavy_chains': {'name': 'Heavy Chains', 'description': 'Locks your highest value card for 2 turns.', 'apply': _apply_heavy_chains, 'instant': True},
    'contagion': {'name': 'Contagion', 'description': 'All cards adopt the risk level of your riskiest card.', 'apply': _apply_contagion, 'instant': True},
    'feedback_loop': {'name': 'Feedback Loop', 'description': 'Each card gains clicks equal to its number of lives.', 'apply': _apply_feedback_loop, 'instant': True},
    'fragility': {'name': 'Fragility', 'description': 'The risk of all cards is doubled (capped at 50%).', 'apply': _apply_fragility, 'instant': True},
    'famine': {'name': 'Famine', 'description': 'All cards with more than 1 life lose 1 life.', 'apply': _apply_famine, 'instant': True},
    'vampirism': {'name': 'Vampirism', 'description': "Your card with the most lives has its life total halved (rounded down). The boss heals for the amount lost, if active.", 'apply': _apply_vampirism, 'instant': True},
    'glassification': {'name': 'Glassification', 'description': 'All cards are set to 1 life.', 'apply': _apply_glassification, 'instant': True},
    'regression': {'name': 'Regression', 'description': 'Your highest value card is destroyed and replaced by two new cards, each with half of its original value.', 'apply': _apply_regression, 'instant': True},
    'collateral_damage': {'name': 'Collateral Damage', 'description': 'Destroy the cards adjacent to your highest-risk card.', 'apply': _apply_collateral_damage, 'instant': True},
    'blizzard': {'name': 'Blizzard', 'description': 'The positions of all cards in your hand are randomized.', 'apply': _apply_blizzard, 'instant': True},
    'short_term_memory': {'name': 'Short-Term Memory', 'description': 'Your highest-value card is destroyed. A new card is created with a value equal to your last product.', 'apply': _apply_short_term_memory, 'instant': True},
    'unraveling': {'name': 'Unraveling', 'description': 'The top card of every stack is destroyed.', 'apply': _apply_unraveling, 'instant': True},
    'tithe': {'name': 'Tithe', 'description': 'You lose 25% of your current coins.', 'apply': _apply_tithe, 'instant': True},
    'tax_season': {'name': 'Tax Season', 'description': 'Lose 1 coin for every card you currently have.', 'apply': _apply_tax_season, 'instant': True},
    'inflation': {'name': 'Inflation', 'description': 'You lose all your Splits. For each Split lost, a random card loses 2 value (min 1).', 'apply': _apply_inflation, 'instant': True},
    'poverty': {'name': 'Poverty', 'description': 'If you have more than 10 coins, your coin total is set to 10.', 'apply': _apply_poverty, 'instant': True},
    'stagnation': {'name': 'Stagnation', 'description': 'Your score is reduced by the value of your Last Product.', 'apply': _apply_stagnation, 'instant': True},
    'boss_favor': {'name': "Boss's Favor", 'description': "The boss heals for 15% of its maximum HP.", 'apply': _apply_boss_favor, 'instant': True},
    'miscalculation': {'name': 'Miscalculation', 'description': 'Your score is divided by 2.', 'apply': _apply_miscalculation, 'instant': True},
    'doubt': {'name': 'Doubt', 'description': 'Your score is increased by 20%.', 'apply': _apply_doubt, 'instant': True},
    'chaos': {'name': 'Chaos', 'description': 'The values of three random cards are randomly reassigned among them.', 'apply': _apply_chaos, 'instant': True},
    'disorder': {'name': 'Disorder', 'description': 'Swaps the value of the first card with the lives of the last card.', 'apply': _apply_disorder, 'instant': True},
    'magnetic_repulsion': {'name': 'Magnetic Repulsion', 'description': 'The values of your lowest and highest cards are pushed further from the average (lowest gets lower, highest gets higher).', 'apply': _apply_magnetic_repulsion, 'instant': True},
    'ignorance': {'name': 'Ignorance', 'description': 'The risk of 5 random cards is hidden.', 'apply': _apply_ignorance, 'instant': True},
    'isolation': {'name': 'Isolation', 'description': 'The lowest value card is locked for 1 turn.', 'apply': _apply_isolation, 'instant': True},
    'gravity_well': {'name': 'Gravity Well', 'description': 'All cards with value 5 or less are set to 1', 'apply': _apply_gravity_well, 'instant': True},
    'leech': {'name': 'Leech', 'description': 'All cards except your highest-value card lose 2 value.', 'apply': _apply_leech, 'instant': True},
    'weight_of_the_crown': {'name': 'Weight of the Crown', 'description': 'Your highest value card gains 20% risk.', 'apply': _apply_weight_of_the_crown, 'instant': True},
    
    # --- ADDED: Permanent Debuffs from Bosses for UI Display ---
    'diminisher_loss': {'name': "Diminisher's Burden",'description': "Permanently doubles the score you need to beat each turn.",'apply': lambda g: g.permanent_debuffs.add('diminisher_loss'),'instant': True},
    'road_sign_loss': {'name': "Pathfinder's Curse",'description': "Permanently doubles the rate at which card risk increases (from 2% to 4% per tap).",'apply': lambda g: g.permanent_debuffs.add('road_sign_loss'),'instant': True},
}

DEBUFF_LIST = list(DEBUFF_DATA.keys())