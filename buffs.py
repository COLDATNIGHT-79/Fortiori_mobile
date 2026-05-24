import importlib
import random
import sys
import pygame
import hashlib
import math
import config
import animations
from asset_manager import assets
import os # Import os for path checking and joining

_ARTWORK_CACHE = {}
# Define the expected size for the base image file
IMAGE_BASE_SIZE = (512, 512)

def _generate_abstract_pattern(surface, seed_name):
    # This is the fallback function, left intact in case an image is missing.

    seed = int(hashlib.sha256(seed_name.encode('utf-8')).hexdigest(), 16) % (10**8)
    rand = random.Random(seed)


    bg_color = (rand.randint(25, 40), rand.randint(30, 50), rand.randint(40, 60))
    surface.fill(bg_color)
    
    w, h = surface.get_size()
    center_x, center_y = w // 2, h // 2
    
  
    pattern_type = rand.choice(['nova', 'fractal_growth', 'crystalline'])
    num_elements = rand.randint(20, 40)

    for i in range(num_elements):
        progress = i / num_elements
        # Colors get brighter towards the end of the generation
        base_hue = rand.uniform(0.3, 0.6) # Cyan-Green-Yellow range
        saturation = rand.uniform(0.6, 1.0)
        brightness = rand.uniform(0.7, 1.0)
        alpha = rand.randint(80, 200)
        hsva_alpha = int(alpha * 100 / 255)  # Scale alpha to 0-100 for HSVA

        color = pygame.Color(0)
        color.hsva = (int(base_hue * 360), int(saturation * 100), int(brightness * 100), hsva_alpha)
        
        if pattern_type == 'nova':
            angle = rand.uniform(0, 2 * math.pi)
            start_radius = rand.uniform(0, w * 0.1)
            end_radius = rand.uniform(w * 0.2, w * 0.6)
            start_pos = (center_x + math.cos(angle) * start_radius, center_y + math.sin(angle) * start_radius)
            end_pos = (center_x + math.cos(angle) * end_radius, center_y + math.sin(angle) * end_radius)
            pygame.draw.line(surface, color, start_pos, end_pos, rand.randint(1, 3))

        elif pattern_type == 'fractal_growth':
            angle = rand.uniform(0, 2 * math.pi)
            radius = progress * (w * 0.5)
            x = center_x + math.cos(angle) * radius * rand.uniform(0.8, 1.2)
            y = center_y + math.sin(angle) * radius * rand.uniform(0.8, 1.2)
            size = int((1 - progress) * (w * 0.15)) + 2
            pygame.draw.circle(surface, color, (int(x), int(y)), size)

        elif pattern_type == 'crystalline':
            points = []
            num_points = 4
            angle_offset = rand.uniform(0, 2 * math.pi)
            for j in range(num_points):
                angle = angle_offset + (j / num_points) * 2 * math.pi
                radius = rand.uniform(w * 0.1, w * 0.5) * (1 - progress)
                points.append((center_x + math.cos(angle) * radius, center_y + math.sin(angle) * radius))
            if len(points) > 2:
                 pygame.draw.polygon(surface, color, points)


def _load_base_artwork(buff_id):
    """
    Load artwork. Priorities:
    1. Boss logic (exclusions).
    2. Secure Cache (buffs.dll content).
    3. Disk fallback (dev mode).
    """
    try:
        IMAGE_BASE_SIZE  # noqa: F821
    except NameError:
        IMAGE_BASE_SIZE = (512, 512)

    # --- Boss Logic Exclusion (Same as before) ---
    boss_buff_ids = set()
    try:
        bosses = importlib.import_module("bosses")
        if hasattr(bosses, "BOSS_DATA"):
            for bid, info in bosses.BOSS_DATA.items():
                for key in ("reward_id", "penalty_id"):
                    if key in info and info[key]:
                        boss_buff_ids.add(info[key])
                boss_buff_ids.add(bid)
    except Exception:
        pass

    if buff_id in boss_buff_ids:
        surf = pygame.Surface(IMAGE_BASE_SIZE, flags=pygame.SRCALPHA)
        surf.fill((0, 0, 0, 0))
        return surf

    base_art_surface = None
    tried = []

    # --- NEW: Check Asset Manager Cache (Extracted from buffs.dll) ---
    # This is the primary method for the packed game
    cache_path = assets.get_cache_path("buffs", f"{buff_id}.png")
    tried.append(cache_path)
    
    if os.path.exists(cache_path):
        try:
            base_art_surface = pygame.image.load(cache_path).convert_alpha()
            # print(f"[buffs] Loaded from cache: {buff_id}") 
        except Exception as e:
            print(f"[buffs] Cache load failed: {e}")

    # --- Fallback: Check local disk (Dev environment) ---
    if base_art_surface is None:
        module_dir = os.path.dirname(os.path.abspath(__file__))
        candidate1 = os.path.join(module_dir, "buffs", f"{buff_id}.png")
        tried.append(candidate1)
        
        # Check PyInstaller path just in case
        if getattr(sys, "_MEIPASS", None):
            candidate2 = os.path.join(sys._MEIPASS, "buffs", f"{buff_id}.png")
            tried.append(candidate2)
            
        for p in (candidate1, getattr(sys, "_MEIPASS", None) and candidate2 or None):
            if not p: continue
            if os.path.isfile(p):
                try:
                    base_art_surface = pygame.image.load(p).convert_alpha()
                    break
                except: pass

    if base_art_surface is None:
        print(f"[buffs] Image failed to load for '{buff_id}'. Falling back to abstract pattern.")
        
        # 1. Create a new surface
        base_art_surface = pygame.Surface(IMAGE_BASE_SIZE, flags=pygame.SRCALPHA)
        
        # 2. Use the abstract pattern generator as a guaranteed visual
        _generate_abstract_pattern(base_art_surface, buff_id)
        

    # Scale if needed
    if base_art_surface.get_size() != IMAGE_BASE_SIZE:
        base_art_surface = pygame.transform.smoothscale(base_art_surface, IMAGE_BASE_SIZE)

    return base_art_surface

def get_artwork(buff_id, size):
    """
    Gets the requested size artwork for a buff. Loads the 512x512 base image,
    and scales it to the desired size.
    """
    base_art_surface = _load_base_artwork(buff_id)
    
    # 1. If the requested size matches the base size, return the base art directly
    if size == IMAGE_BASE_SIZE:
        return base_art_surface

    # 2. Check cache for the specific size
    cache_key = f"{buff_id}_scaled_{size[0]}x{size[1]}"
    if cache_key in _ARTWORK_CACHE:
        return _ARTWORK_CACHE[cache_key]

    # 3. Scale it to the requested size (smoothscale for best quality)
    try:
        scaled_surface = pygame.transform.smoothscale(base_art_surface, size)
    except ValueError:
        # Fallback if size is invalid (e.g., zero or negative)
        print(f"Error scaling buff '{buff_id}' to size {size}. Using base size.")
        scaled_surface = base_art_surface

    # 4. Cache and return the scaled surface
    _ARTWORK_CACHE[cache_key] = scaled_surface
    return scaled_surface


def get_inventory_thumbnail(buff_id, size):
    """
    Gets the thumbnail artwork for a buff by calling get_artwork.
    """
    # The logic is now unified under get_artwork, which handles loading and scaling
    return get_artwork(buff_id, size)

# --- The rest of your buffs.py file follows ---

# Defines statuses that give a positive visual indicator (blue dot)
POSITIVE_STATUSES = {'knighted', 'veteran', 'shielded'}
# ADDED: Status for Quantum Entanglement
PLAYER_BUFF_STATUSES = {'knighted', 'veteran', 'shielded', 'quantum_linked'}

# Maps internal status IDs to their user-facing names for the UI.
STATUS_EFFECT_DATA = {
    'knighted': {'name': "Knighted"},
    'veteran': {'name': "Veteran"},
    'shielded': {'name': "Shielded"},
    'locked': {'name': "Locked"},
    'dud': {'name': "Dud"},
    'specter': {'name': "Specter"},
    'marked_for_death': {'name': "Marked for Death"},
    'plagued': {'name': "Plagued"},
    'voided_turn': {'name': "Voided"},
    'blackout': {'name': "Blackout"},
    'quantum_linked': {'name': "Quantum Linked"}, # ADDED
    'ignorant': {'name': "Ignorant"},
}

# --- HELPER FUNCTIONS ---
def _is_fibonacci(n):
    if n < 0: return False
    a, b = 0, 1
    while a < n:
        a, b = b, a + b
    return a == n

def _flash_card(card):
    """A simple helper to apply a visual flash to a card."""
    card.flash_timer = 30
    card._mark_dirty()


def _apply_jesters_folly(g):
    all_cards = [c for c in g.get_all_cards() if c.alive]
    if len(all_cards) > 1:
        min_card = min(all_cards, key=lambda c: c.value)
        max_card = max(all_cards, key=lambda c: c.value)
        min_val = min_card.value
        min_card.value = max_card.value
        max_card.value = min_val
        _flash_card(min_card)
        _flash_card(max_card)

def _apply_equalizer(g):
    all_cards = [c for c in g.get_all_cards() if c.alive]
    if all_cards:
        avg_val = sum(c.value for c in all_cards) // len(all_cards)
        for c in all_cards:
            c.value = avg_val
            _flash_card(c)

def _apply_siphon(g):
    all_cards = [c for c in g.get_all_cards() if c.alive]
    if len(all_cards) > 1:
        min_card = min(all_cards, key=lambda c: c.value)
        max_card = max(all_cards, key=lambda c: c.value)
        if min_card.value > 1:
            drained = min_card.value - 1
            max_card.value += drained
            min_card.value = 1
            _flash_card(min_card)
            _flash_card(max_card)

def _apply_chain_reaction(g):
    for i in range(1, len(g.cards)):
        if g.cards[i-1].alive and g.cards[i].alive:
            g.cards[i].value += g.cards[i-1].value
            _flash_card(g.cards[i])

def _apply_value_inversion(g):
    for c in g.get_all_cards():
        if c.alive:
            c.value = max(1, 100 - c.value)
            _flash_card(c)

def _apply_odd_job(g):
    for c in g.get_all_cards():
        if c.alive:
            if c.value % 2 != 0:
                c.value += 5
            else:
                c.value = max(1, c.value - 1)
            _flash_card(c)

def _apply_fibonacci_sequence(g):
    for c in g.get_all_cards():
        if c.alive and _is_fibonacci(c.value):
            c.value += 2
            _flash_card(c)

def _apply_perfect_squares(g):
    for c in g.get_all_cards():
        if c.alive and c.value > 1 and math.sqrt(c.value).is_integer():
            c.value **= 2
            _flash_card(c)

def _apply_the_underdog(g):
    eligible = [c for c in g.get_all_cards() if c.alive]
    if eligible:
        targets = sorted(eligible, key=lambda c: c.value)[:3]
        for c in targets:
            c.value *= 3
            _flash_card(c)

def _apply_life_for_power(g):
    eligible_to_sac = [c for c in g.get_all_cards() if c.alive and c.lives > 1]
    eligible_to_gain = [c for c in g.get_all_cards() if c.alive]
    if eligible_to_sac and eligible_to_gain:
        sac_count = len(eligible_to_sac)
        for c in eligible_to_sac:
            c.lives -= 1
            _flash_card(c)
        for _ in range(sac_count):
            target = random.choice(eligible_to_gain)
            target.value += 5
            _flash_card(target)

def _apply_gamblers_charm(g):
    eligible = [c for c in g.get_all_cards() if c.alive]
    if eligible:
        card = random.choice(eligible)
        bonus = card.lives
        card.value += bonus
        card.clicks += bonus
        _flash_card(card)

def _apply_divine_shield(g):
    eligible = [c for c in g.get_all_cards() if c.alive]
    if eligible:
        card = max(eligible, key=lambda c: c.value)
        card.statuses.add('shielded')
        card.status_shielded_count = 99
        _flash_card(card)

def _apply_last_stand(g):
    for c in g.get_all_cards():
        if c.alive and c.lives > 0:
            c.lives = 0
            c.value *= 2
            _flash_card(c)

def _apply_risk_harmonization(g):
    eligible = [c for c in g.get_all_cards() if c.alive]
    if eligible:
        min_clicks = min(c.clicks for c in eligible)
        for c in eligible:
            c.clicks = min_clicks
            _flash_card(c)

def _apply_tontine(g):
    eligible = [c for c in g.get_all_cards() if c.alive]
    if eligible:
        total_lives = sum(c.lives for c in eligible)
        card_count = len(eligible)
        base_lives = total_lives // card_count
        remainder = total_lives % card_count
        for c in eligible:
            c.lives = base_lives
            _flash_card(c)
        for i in range(remainder):
            eligible[i].lives += 1

def _apply_battle_hardened(g):
    eligible = [c for c in g.get_all_cards() if c.alive]
    if eligible:
        card = max(eligible, key=lambda c: c.clicks)
        card.lives += 2
        _flash_card(card)

def _apply_overcharge(g):
    eligible = [c for c in g.get_all_cards() if c.alive]
    if eligible:
        card = random.choice(eligible)
        card.value *= 2
        card.clicks = min(25, card.clicks * 2)
        _flash_card(card)

def _apply_mitosis(g):
    eligible = [c for c in g.cards if c.alive]
    if eligible:
        g.split += 1
        card_to_split = max(eligible, key=lambda c: c.value)
        g.split_card(card_to_split)

def _apply_royal_marriage(g):
    eligible = [c for c in g.get_all_cards() if c.alive]
    if len(eligible) < 2:
        show_modifier_animation(g, "Not enough cards to marry!")
        return
    
    lowest = sorted(eligible, key=lambda c: c.value)[:2]
    new_val = lowest[0].value + lowest[1].value
    new_lives = lowest[0].lives + lowest[1].lives
    
    lowest[0].trigger_shatter_effect(g.sky_background)
    lowest[1].trigger_shatter_effect(g.sky_background)
    
    new_card = g.add_new_card(value=new_val)
    new_card.lives = new_lives
    g.reposition_cards()
    show_modifier_animation(g, "Royal Marriage!")

def _apply_targeted_clone(g):
    """Activates a game buff that waits for the next tap, then clones that card."""
    
    # Store the buff state on the game module's active buffs
    g.active_buffs['targeted_clone'] = {'status': 'pending'}
    show_modifier_animation(g, "Targeted Clone: Click a card to clone!")

def _apply_smelting(g):
    eligible = [c for c in g.get_all_cards() if c.alive]
    if not eligible: 
        show_modifier_animation(g, "No cards to smelt!")
        return
    
    card = random.choice(eligible)
    value = card.value
    g.coins += value
    card.trigger_shatter_effect(g.sky_background)
    show_modifier_animation(g, f"Smelted for +{value} coins!")

def _apply_growth_spurt(g):
    for c in g.get_all_cards():
        if c.alive and c.value == 1:
            c.value = 5
            _flash_card(c)

def _apply_ancestral_knowledge(g):
    new_card = g.add_new_card(value=g.turn_count)
    g.reposition_cards()
    # Add visual feedback for the new card
    if new_card.parent_card:
        start_pos = new_card.parent_card.get_screen_rect().center
    else:
        new_card.rect.topleft = (new_card.target_x, new_card.target_y)
        new_card.is_moving = False
        start_pos = new_card.rect.center
    new_card.pop_in_animation.start(start_pos)

def _apply_juggernaut(g):
    eligible = [c for c in g.get_all_cards() if c.alive]
    if eligible:
        card = max(eligible, key=lambda c: c.value)
        card.value += 10
        if card.lives > 1:
            card.lives -= 1
        _flash_card(card)

def _apply_lowest_highest_reroll(g):
    """Rerolls the value of every card to a new random number between the current min and max card values."""
    all_cards = [c for c in g.get_all_cards() if c.alive]
    if not all_cards:
        show_modifier_animation(g, "No cards to reroll!")
        return
    
    # Find the current min and max values
    min_val = min(c.value for c in all_cards)
    max_val = max(c.value for c in all_cards)
    
    # Ensure min_val is at least 1, max_val is at least min_val
    min_val = max(1, min_val)
    max_val = max(min_val, max_val)

    if min_val == max_val:
        show_modifier_animation(g, f"All cards are value {min_val}. No change.")
        return
    
    reroll_count = 0
    for c in all_cards:
        original_value = c.value
        c.value = random.randint(min_val, max_val)
        if c.value != original_value:
            _flash_card(c)
            reroll_count += 1

    if reroll_count > 0:
        show_modifier_animation(g, f"Rerolled: {min_val} to {max_val}!")
    else:
        show_modifier_animation(g, "Reroll complete (no change).")

def _apply_payday(g):
    num_cards = len(g.get_all_cards())
    if num_cards > 0:
        g.coins += num_cards
        show_modifier_animation(g, f"+{num_cards} Coins!")

def _apply_tax_refund(g):
    refund = min(50, g.score // 1000)
    if refund > 0:
        g.coins += refund
        show_modifier_animation(g, f"Tax Refund: +{refund} Coins!")

def _apply_scavenger(g):
    empty_tiles = sum(1 for event in g.game_map[:g.current_map_index] if event.get('type') == 'empty')
    if empty_tiles > 0:
        g.coins += empty_tiles
        show_modifier_animation(g, f"Scavenged: +{empty_tiles} Coins!")

def _apply_gilding(g):
    eligible = [c for c in g.get_all_cards() if c.alive]
    if eligible:
        card = random.choice(eligible)
        card.clicks = 0
        card.value += 10
        _flash_card(card)

def _apply_numerical_harmony(g):
    for c in g.get_all_cards():
        if c.alive:
            original_value = c.value
            if c.value % 10 == 0:
                c.value += 10
            elif c.value % 5 == 0:
                c.value += 5
            
            if c.value != original_value:
                _flash_card(c)

def _apply_debt_forgiven(g):
    if g.current_boss:
        reduction = int(g.current_boss['hp'] * 0.3)
        g.current_boss['hp'] -= reduction
        show_modifier_animation(g, f"Boss HP -30%!")
    else:
        reduction = int(g.score * 0.3)
        g.score -= reduction
        show_modifier_animation(g, f"Score -30%!")

def _apply_echo_chamber(g):
    max_stack = max([len(c.stacked_cards) for c in g.cards] or [0])
    new_card = g.add_new_card(value=1 + max_stack)
    g.reposition_cards()
    # Add visual feedback for the new card
    if new_card.parent_card:
        start_pos = new_card.parent_card.get_screen_rect().center
    else:
        new_card.rect.topleft = (new_card.target_x, new_card.target_y)
        new_card.is_moving = False
        start_pos = new_card.rect.center
    new_card.pop_in_animation.start(start_pos)

def _apply_glimpse_of_the_future(g):
    if not g.current_boss:
        g.score = 0
        g.score_blink_timer = 120
        show_modifier_animation(g, "Score Reset!")

def _apply_turn_the_tide(g):
    if g.current_boss and g.score < g.current_boss['hp']:
        current_score = g.score
        g.score = g.current_boss['hp']
        g.current_boss['hp'] = current_score
        show_modifier_animation(g, "Tide Turned!")

def _apply_royal_guard(g):
    eligible = [c for c in g.get_all_cards() if c.alive]
    if eligible:
        targets = sorted(eligible, key=lambda c: c.value)[:2]
        for c in targets:
            c.statuses.add('shielded')
            c.status_shielded_count = 3
            _flash_card(c)

def _apply_monastic_seclusion(g):
    eligible = [c for c in g.get_all_cards() if c.alive]
    if eligible:
        card = max(eligible, key=lambda c: c.value)
        card.statuses.add('locked')
        card.value *= 2
        _flash_card(card)

def _apply_quantum_entanglement(g):
    """Links the highest and lowest value cards. Tapping one increases the risk of both."""
    all_cards = [c for c in g.get_all_cards() if c.alive and 'quantum_linked' not in c.statuses]
    
    # Needs at least 2 unlinked cards
    if len(all_cards) < 2:
        show_modifier_animation(g, "Need 2 unlinked cards!")
        return

    min_card = min(all_cards, key=lambda c: c.value)
    max_card = max(all_cards, key=lambda c: c.value)
    
    # Remove any existing quantum links (shouldn't be needed if checking for 'unlinked' but for safety)
    for c in g.get_all_cards():
        c.statuses.discard('quantum_linked')
        c.quantum_partner = None

    # Apply new links and store partner reference
    min_card.statuses.add('quantum_linked')
    max_card.statuses.add('quantum_linked')
    min_card.quantum_partner = max_card # Store reference on the card object
    max_card.quantum_partner = min_card # Store reciprocal reference

    _flash_card(min_card)
    _flash_card(max_card)
    show_modifier_animation(g, "Quantum Entanglement!")

def _apply_card_recall(g):
    """Instantly destroy all cards with 1 life or less, adding their value to the score or prefix."""
    cards_to_recall = [c for c in g.get_all_cards() if c.alive and c.lives <= 1]
    
    if not cards_to_recall:
        show_modifier_animation(g, "No fragile cards to Recall.")
        return

    total_value = sum(c.value for c in cards_to_recall)
    
    for card in cards_to_recall:
        card.trigger_shatter_effect(g.sky_background)
    
    if g.fortiori_prefix:
        # If prefix is active, add to the score base (which is effectively the 'remainder')
        g.score += total_value
        show_modifier_animation(g, f"+{g.format_large_number(total_value)} to Score (Recall)")
    else:
        # Otherwise, add to the score directly
        g.score += total_value
        show_modifier_animation(g, f"+{g.format_large_number(total_value)} to Score")
    
    g.reposition_cards()
    g.score_blink_timer = 120
    show_modifier_animation(g, f"Recalled {len(cards_to_recall)} Fragile Cards!")

def _apply_life_bond(g):
    """Lowest Lives card gains +3 value for every life Highest Value card has. Highest Value card loses 50% risk."""
    all_cards = [c for c in g.get_all_cards() if c.alive]
    if len(all_cards) < 2:
        show_modifier_animation(g, "Need at least 2 cards for Life Bond.")
        return

    # Find target cards
    target_low_lives = min(all_cards, key=lambda c: c.lives)
    target_high_value = max(all_cards, key=lambda c: c.value)
    
    if target_low_lives == target_high_value:
        show_modifier_animation(g, "Cards are identical, no Bond formed.")
        return

    # 1. Calculate bonus value
    bonus_per_life = 3
    life_count = target_high_value.lives
    value_bonus = life_count * bonus_per_life
    
    # 2. Apply value bonus to lowest lives card
    target_low_lives.value += value_bonus
    _flash_card(target_low_lives)

    # 3. Apply risk reduction to highest value card
    target_high_value.clicks = target_high_value.clicks // 2
    _flash_card(target_high_value)
    
    show_modifier_animation(g, f"Life Bond! +{value_bonus} value to lowest lives card.")

def _apply_palindrome_power(g):
    for c in g.get_all_cards():
        # Check for values > 9 to exclude single-digit numbers which are always palindromic
        if c.alive and c.value > 9 and str(c.value) == str(c.value)[::-1]:
            c.value *= 2
            _flash_card(c)

def _apply_rally(g):
    all_cards = [c for c in g.get_all_cards() if c.alive]
    if all_cards:
        bonus = len(all_cards)
        for c in all_cards:
            c.value += bonus
            _flash_card(c)

def _apply_fortification(g):
    for c in g.get_all_cards():
        if c.alive:
            c.lives += 1
            c.value = max(1, c.value - 1)
            _flash_card(c)

def _apply_royal_decree(g):
    eligible = [c for c in g.get_all_cards() if c.alive and c.value > 50]
    for c in eligible:
        c.statuses.add('locked')
        c.value += 25
        _flash_card(c)

def _apply_unstable_concoction(g):
    eligible = [c for c in g.get_all_cards() if c.alive]
    if len(eligible) >= 2:
        targets = random.sample(eligible, 2)
        for card in targets:
            card.statuses.add(random.choice(list(POSITIVE_STATUSES)))
            _flash_card(card)
    elif eligible:
        eligible[0].statuses.add(random.choice(list(POSITIVE_STATUSES)))
        _flash_card(eligible[0])

def _apply_hoarder(g):
    all_cards = [c for c in g.get_all_cards() if c.alive]
    if all_cards:
        bonus = g.coins // 10
        if bonus > 0:
            for c in all_cards:
                c.value += bonus
                _flash_card(c)

def _apply_nine_lives(g):
    eligible = [c for c in g.get_all_cards() if c.alive]
    if eligible:
        card = random.choice(eligible)
        card.lives = 9
        _flash_card(card)

def _apply_chastity_belt(g):
    for c in g.get_all_cards():
        if c.alive and c.clicks == 0:
            c.value = int(c.value * 1.5)
            _flash_card(c)

def _apply_investment(g):
    spent_coins = g.coins
    if spent_coins <= 0: return
    g.coins = 0
    all_cards = [c for c in g.get_all_cards() if c.alive]
    if all_cards:
        bonus = math.ceil(spent_coins / len(all_cards))
        for c in all_cards:
            c.value += bonus
            _flash_card(c)

# --- CARD DESTRUCTION BUFFS (Already well-defined) ---
def _apply_card_assimilation(g):
    cards_to_shatter = []
    assimilated = False
    for card in g.cards: # Iterate only through top-level cards
        if card.stacked_cards:
            assimilated = True
            value_to_add = sum(sc.value for sc in card.stacked_cards)
            card.value += value_to_add
            cards_to_shatter.extend(card.stacked_cards)
            card.stacked_cards = [] # Clear the stack
            _flash_card(card)
    
    for sc in cards_to_shatter:
        sc.trigger_shatter_effect(g.sky_background)
    
    if assimilated:
        show_modifier_animation(g, "Cards Assimilated!")

def _apply_shadow_broker(g):
    negative_statuses = {'dud', 'specter', 'marked_for_death', 'plagued', 'voided_turn', 'blackout'}
    to_destroy = [c for c in g.get_all_cards() if c.alive and any(s in c.statuses for s in negative_statuses)]
    
    if to_destroy:
        count = len(to_destroy)
        for c in to_destroy:
            c.trigger_shatter_effect(g.sky_background)
        g.coins += count * 2
        show_modifier_animation(g, f"Brokerage fee: +{count * 2} coins!")
    else:
        show_modifier_animation(g, "No deals to be made.")

# --- BUFF DATA DICTIONARY (WITH CORRECTIONS) ---

BUFF_DATA = {
    # --- ORIGINAL 30 BUFFS ---
    'royal_pardon': {
        'name': "Royal Pardon",
        'description': "Delete the 3 lowest value cards and reset the risk of all cards to 0%.",
        'apply': lambda g: royal_pardon(g),
        'is_used': False
    },
    'countryside_robbery': {
        'name': "Countryside Robbery",
        'description': "Instantly divide your current score by the number of turns. (Not usable in boss fights)",
        'apply': lambda g: countryside_robbery_apply(g),
        'is_used': False
    },
   'knighting_ceremony': {
        'name': "Knighting Ceremony",
        'description': "Marks 2 random cards. When that card is tapped, it will have its value squared.",
        'apply': lambda g: add_buff_status_to_random_card(g, 'knighted'),
        'is_used': False
    },
    'divine_favor': {
        'name': "I Promiser",
        'description': "Doubles the value of the most risked card and removes its risk.",
        'apply': lambda g: divine_favor(g),
        'is_used': False
    },
    'foul_hooters': {
        'name': "Foul Hooters",
        'description': "Delete one card to Reduces the risk of half your cards by 10%",
        'apply': lambda g: foul_hooters(g),
        'is_used': False
    },
    'breastfeeding': {
        'name': "Breast Feeding",
        'description': "Adds +6 and +9 value to two random cards.",
        'apply': lambda g: breastfeeding(g),
        'is_used': False
    },
    'vaccine': {
        'name': "Vaccine",
        'description': "Your next 3 taps do not increase risk.",
        'apply': lambda g: add_game_buff(g, 'vaccine', count=3),
        'is_used': False
    },
    'amulet_of_warding': {
        'name': "Amulet of Warding",
        'description': "I won't let you take her from me",
        'apply': lambda g: add_game_buff(g, 'amulet_of_warding'),
        'is_used': False
    },
    'its_a_boy': {
        'name': "It's a Boy",
        'description': "Creates a copy of a random card.",
        'apply': lambda g: its_a_boy(g),
        'is_used': False
    },
    'banner_of_unity': {
        'name': "Banner of Unity",
        'description': "Your 5 Highest value cards gain the value of the first card.",
        'apply': lambda g: banner_of_unity(g),
        'is_used': False
    },
    'unwavering_loyalty': {
        'name': "Please Come Back",
        'description': "Delete your Lowest powered card to instantly reduces your current score (or the boss's HP) by 50%.",
        'apply': lambda g: unwavering_loyalty_apply(g),
        'is_used': False
   },
    'master_blacksmith': {
        'name': "Literally Drugs",
        'description': "Your taps give +3 instead of +1 for 5 turns.",
        'apply': lambda g: add_game_buff(g, 'master_blacksmith', duration=5),
        'is_used': False
    },
    'balls': {
        'name': "You Made Me",
        'description': "All even-valued cards gain +2 value.",
        'apply': lambda g: balls(g),
        'is_used': False
    },
    'peenur': {
        'name': "Love you",
        'description': "All odd-valued cards gain +3 value.",
        'apply': lambda g: peenur(g),
        'is_used': False
    },
    'veteran_warrior': {
        'name': "The Three Knights",
        'description': "3 random cards become knights. They gain +3 value when you hit mulitply",
        'apply': lambda g: add_buff_status_to_random_card(g, 'veteran'),
        'is_used': False
    },
    'harnessing_fear': {
        'name': "Harnessing Fear",
        'description': "Add the risk percentage of all cards to their value.",
        'apply': lambda g: harnessing_fear(g),
        'is_used': False
    },
     'war_bonds': {
        'name': "War Bonds",
        'description': "Reduces your current score (or the boss's HP) by 10%.",
        'apply': lambda g: war_bonds_apply(g),
        'is_used': False
    },
    'leg_day': {
        'name': "Leg Day",
        'description': "ALL cards with value below 10 are set to 10.",
        'apply': lambda g: leg_day(g),
        'is_used': False
    },
    'shield_wall': {
        'name': "Shield Wall",
        'description': "One random card can be tapped 3 times before its risk increases.",
        'apply': lambda g: add_buff_status_to_random_card(g, 'shielded', count=3),
        'is_used': False
    },
    'pudding_king': {
        'name': "Pudding King",
        'description': "Gain a new card whose value is equal to your total number of cards. This new card is locked.",
        'apply': lambda g: pudding_king(g),
        'is_used': False
   },
    'guardian_angel': {
        'name': "I Hope This Works",
        'description': "For this turn, if a card breaks, it gets revived.",
        'apply': lambda g: add_game_buff(g, 'guardian_angel'),
        'is_used': False
    },
    'cookie_clicker': {
        'name': "Cookie Clicker",
        'description': "The next tap adds +10 value instead of +1. Each subsequent tap decreases this bonus by 1 (minimum +1).",
        'apply': lambda g: add_game_buff(g, 'cookie_clicker', count=10),
        'is_used': False
    },
    'four_of_a_kind': {
        'name': "It's Fantastic!",
        'description': "The first four cards get squared.",
        'apply': lambda g: four_of_a_kind(g),
        'is_used': False
    },
    'time_travel': {
        'name': "Time Travel",
        'description': "Go back 5 turns. The map resets; boss encounters are replaced with split paths. (Not usable in boss fights)",
        'apply': lambda g: time_travel(g),
        'is_used': False
    },
    'asmongold': {
        'name': "Asmongold",
        'description': "Delete the lowest 2 value cards and give +2 value to all other cards.",
        'apply': lambda g: asmongold_apply(g),
        'is_used': False
    },
    'three_fools': {
        'name': "Three Idiots",
        'description': "Gain 3 cards with value 2 and 50% risk each.",
        'apply': lambda g: three_fools(g),
        'is_used': False
    },
    'gripping_tale': {
        'name': "Gripping Tale",
        'description': "For every card with 30% or more risk, gain one Split.",
        'apply': lambda g: _apply_gripping_tale(g),
        'is_used': False
    },
    'for_those_who_come_after': {
        'name': "For Those Who Come After",
        'description': "Every card with exactly one life remaining gains an additional life.",
        'apply': lambda g: _apply_for_those_who_come_after(g),
        'is_used': False
    },
    'this_ffffire': {
        'name': "This Fffffire",
        'description': "Sacrifice your highest value card to gain 3 new cards with 1 value and 1 life each.",
        'apply': lambda g: _apply_this_ffffire(g),
        'is_used': False
    },
    'reboot': {
        'name': "Reboot",
        'description': "Keep the lowest 3 cards and reset score to zero.",
        'apply': lambda g: _apply_reboot(g),
        'is_used': False
    },

    # --- NEWLY IMPLEMENTED NRG DRINK ---
    'nrg_drink': {
        'name': "NRG DRINK",
        'description': "For the next 3 turns, the game speed is set to 10x.",
        'apply': lambda g: add_game_buff(g, 'nrg_drink', duration=3),
        'is_used': False
    },
    
    # --- GENERATED BUFFS (50 Total) ---
  
    'card_assimilation': {
        'name': "Card Assimilation",
        'description': "Instantly destroys all stacked cards, adding their value to the top card of their stack.",
        'apply': _apply_card_assimilation,
        'is_used': False
    },
    'jesters_folly': {
        'name': "Jester's Folly",
        'description': "Instantly swaps the values of your highest and lowest value cards.",
        'apply': _apply_jesters_folly,
        'is_used': False
    },
    'equalizer': {
        'name': "Equalizer",
        'description': "Instantly sets the value of all your cards to their average value.",
        'apply': _apply_equalizer,
        'is_used': False
    },
    'siphon': {
        'name': "Siphon",
        'description': "Instantly drains all value but 1 from your lowest card and gives it to your highest card.",
        'apply': _apply_siphon,
        'is_used': False
    },
    'chain_reaction': {
        'name': "Chain Reaction",
        'description': "Instantly causes each card (from left to right) to add its value to the card on its right.",
        'apply': _apply_chain_reaction,
        'is_used': False
    },
    'value_inversion': {
        'name': "Value Inversion",
        'description': "Instantly inverts the value of all cards (Value = 100 - Value). Min 1.",
        'apply': _apply_value_inversion,
        'is_used': False
    },
    'odd_job': {
        'name': "Odd Job",
        'description': "Instantly gives +5 value to all odd-valued cards and -1 value to all even-valued cards (Min 1).",
        'apply': _apply_odd_job,
        'is_used': False
    },
    'fibonacci_sequence': {
        'name': "Fibonacci Sequence",
        'description': "Instantly gives +2 value to all cards whose value is a Fibonacci number.",
        'apply': _apply_fibonacci_sequence,
        'is_used': False
    },
    'perfect_squares': {
        'name': "Perfect Squares",
        'description': "Instantly squares the value of any card that is a perfect square (e.g., 4, 9, 16).",
        'apply': _apply_perfect_squares,
        'is_used': False
    },
    'the_underdog': {
        'name': "The Underdog",
        'description': "Instantly triples the value of your 3 lowest value cards.",
        'apply': _apply_the_underdog,
        'is_used': False
    },
    'life_for_power': {
        'name': "Life for Power",
        'description': "Instantly sacrifice 1 life from all cards that have more than 1. For each life sacrificed, a random card gains +5 value.",
        'apply': _apply_life_for_power,
        'is_used': False
    },
    'gamblers_charm': {
        'name': "Gambler's Charm",
        'description': "Instantly grants a random card bonus value and risk equal to its current lives.",
        'apply': _apply_gamblers_charm,
        'is_used': False
    },
    'divine_shield': {
        'name': "Divine Shield",
        'description': "Instantly grants your highest value card a 'Shielded' status, preventing risk gain for 99 taps.",
        'apply': _apply_divine_shield,
        'is_used': False
    },
    'last_stand': {
        'name': "Last Stand",
        'description': "Instantly sets all your cards to 0 lives, but doubles their current value.",
        'apply': _apply_last_stand,
        'is_used': False
    },
    'risk_harmonization': {
        'name': "Risk Harmonization",
        'description': "Instantly sets the risk of all cards equal to the lowest risk card you control.",
        'apply': _apply_risk_harmonization,
        'is_used': False
    },
    'tontine': {
        'name': "Tontine",
        'description': "Instantly totals all lives from all cards and redistributes them as evenly as possible.",
        'apply': _apply_tontine,
        'is_used': False
    },
    'battle_hardened': {
        'name': "Battle Hardened",
        'description': "Instantly grants +2 lives to the card with the highest risk.",
        'apply': _apply_battle_hardened,
        'is_used': False
    },
    'overcharge': {
        'name': "Overcharge",
        'description': "Instantly doubles the value and risk (up to 25 clicks) of one random card.",
        'apply': _apply_overcharge,
        'is_used': False
    },
    'mitosis': {
        'name': "Mitosis",
        'description': "Instantly grants one Split charge and splits your highest value card.",
        'apply': _apply_mitosis,
        'is_used': False
    },
    'royal_marriage': {
        'name': "Royal Marriage",
        'description': "Instantly destroys your 2 lowest value cards and creates a new card with their combined value and lives.",
        'apply': _apply_royal_marriage,
        'is_used': False
    },
    'cloning_vat': {
        'name': "Targeted Clone",
        'description': "The next card you successfully tap will be cloned (value, lives, clicks, statuses).",
        'apply': _apply_targeted_clone,
        'is_used': False
    },
    'smelting': {
        'name': "Smelting",
        'description': "Instantly destroys a random card and grants you coins equal to its value.",
        'apply': _apply_smelting,
        'is_used': False
    },
    'growth_spurt': {
        'name': "Growth Spurt",
        'description': "Instantly sets the value of all '1-value' cards to 5.",
        'apply': _apply_growth_spurt,
        'is_used': False
    },
    'ancestral_knowledge': {
        'name': "Ancestral Knowledge",
        'description': "Instantly creates a new card with a value equal to the current turn number.",
        'apply': _apply_ancestral_knowledge,
        'is_used': False
    },
    'juggernaut': {
        'name': "Juggernaut",
        'description': "Instantly gives your highest value card +10 value, but it loses 1 life (if it has more than 1).",
        'apply': _apply_juggernaut,
        'is_used': False
    },
    're-roll': {
        'name': "Lowest/Highest Reroll",
        'description': "Instantly re-rolls the value of every card to a new random number between the current lowest and highest card values.",
        'apply': _apply_lowest_highest_reroll,
        'is_used': False
    },
    'payday': {
        'name': "Payday",
        'description': "Instantly gain coins equal to the number of cards you control.",
        'apply': _apply_payday,
        'is_used': False
    },
    'tax_refund': {
        'name': "Tax Refund",
        'description': "Instantly gain 1 coin for every 1000 score, up to a maximum of 50 coins.",
        'apply': _apply_tax_refund,
        'is_used': False
    },
    'scavenger': {
        'name': "Scavenger",
        'description': "Instantly gain 1 coin for every 'empty' map tile you have visited.",
        'apply': _apply_scavenger,
        'is_used': False
    },
    'gilding': {
        'name': "Gilding",
        'description': "Instantly sets a random card's risk to 0% and gives it +10 value.",
        'apply': _apply_gilding,
        'is_used': False
    },
    'numerical_harmony': {
        'name': "Numerical Harmony",
        'description': "Instantly grants +10 value to cards with values ending in 0, and +5 value to cards ending in 5.",
        'apply': _apply_numerical_harmony,
        'is_used': False
    },
    'debt_forgiven': {
        'name': "Debt Forgiven",
        'description': "Instantly reduces the current Boss's HP by 30%. If there is no boss, reduces your Score by 30% instead.",
        'apply': _apply_debt_forgiven,
        'is_used': False
    },
    'echo_chamber': {
        'name': "Echo Chamber",
        'description': "Instantly creates a new card with value equal to 1 + the number of cards in your largest stack.",
        'apply': _apply_echo_chamber,
        'is_used': False
    },
    'glimpse_of_the_future': {
        'name': "Glimpse of the Future",
        'description': "Instantly resets your score to 0. (Not usable in boss fights)",
        'apply': _apply_glimpse_of_the_future,
        'is_used': False
    },
    'turn_the_tide': {
        'name': "Turn the Tide",
        'description': "If your score is lower than the Boss's HP, instantly swap them.",
        'apply': _apply_turn_the_tide,
        'is_used': False
    },
    'royal_guard': {
        'name': "Royal Guard",
        'description': "Instantly grants your 2 lowest value cards a 'Shielded' status, preventing risk gain for 3 taps.",
        'apply': _apply_royal_guard,
        'is_used': False
    },
    'monastic_seclusion': {
        'name': "Monastic Seclusion",
        'description': "Instantly doubles the value of your highest card, but that card becomes 'Locked' (untappable).",
        'apply': _apply_monastic_seclusion,
        'is_used': False
    },
    'blink_dagger': {
        'name': "Quantum Entanglement",
        'description': "Instantly links your highest and lowest value cards. Tapping one increases the risk of both. Multiplication counts the linked value twice.",
        'apply': _apply_quantum_entanglement,
        'is_used': False
    },
    'shuffling_the_deck': {
        'name': "Card Recall",
        'description': "Instantly destroy all cards with 1 life or less, adding their total value to your permanent Fortiori Prefix (if active) or your score.",
        'apply': _apply_card_recall,
        'is_used': False
    },
    'palindrome_power': {
        'name': "Palindrome Power",
        'description': "Instantly doubles the value of any card (over 9) whose value is a palindrome (e.g., 22, 131).",
        'apply': _apply_palindrome_power,
        'is_used': False
    },
    'rally': {
        'name': "Rally",
        'description': "Instantly gives all cards bonus value equal to the total number of cards you control.",
        'apply': _apply_rally,
        'is_used': False
    },
    'fortification': {
        'name': "Fortification",
        'description': "Instantly grants +1 life to all cards, but they each lose 1 value (to a minimum of 1).",
        'apply': _apply_fortification,
        'is_used': False
    },
    'royal_decree': {
        'name': "Royal Decree",
        'description': "Instantly gives +25 value to all cards over 50 value, but those cards become 'Locked'.",
        'apply': _apply_royal_decree,
        'is_used': False
    },
    'shadow_broker': {
        'name': "Shadow Broker",
        'description': "Instantly destroys all cards with a negative status effect, granting you 2 coins for each card destroyed.",
        'apply': _apply_shadow_broker,
        'is_used': False
    },
    'unstable_concoction': {
        'name': "Unstable Concoction",
        'description': "Instantly applies a random positive status effect ('Knighted', 'Veteran', or 'Shielded') to 2 random cards.",
        'apply': _apply_unstable_concoction,
        'is_used': False
    },
    'hoarder': {
        'name': "Hoarder",
        'description': "Instantly gives all cards bonus value equal to your coins divided by 10.",
        'apply': _apply_hoarder,
        'is_used': False
    },
    'nine_lives': {
        'name': "Nine Lives",
        'description': "Instantly sets a random card's lives to 9.",
        'apply': _apply_nine_lives,
        'is_used': False
    },
    'fair_trade': {
        'name': "Life Bond",
        'description': "The card with the lowest lives gains +3 value for every life the highest-value card has. The highest-value card loses half its risk.",
        'apply': _apply_life_bond,
        'is_used': False
    },
    'chastity_belt': {
        'name': "Chastity Belt",
        'description': "Instantly increases the value of all cards with 0% risk by 50%.",
        'apply': _apply_chastity_belt,
        'is_used': False
    },
    'investment': {
        'name': "Investment",
        'description': "Instantly spends all your coins, distributing their value as a bonus evenly among all your cards.",
        'apply': _apply_investment,
        'is_used': False
    },
    # --- ADDED: Permanent Buffs from Bosses for UI Display ---
    'the_six_win': {
        'name': "The Six's Tithe",
        'description': "Permanently gain 10% of your current score as a bonus to your next product.",
        'apply': lambda g: None, # Effect is hardcoded in scoring logic
        'is_used': False
    },
    'diminisher_win': {
        'name': "Diminisher's Boon",
        'description': "Permanently multiply your next product by itself (your product is squared).",
        'apply': lambda g: None, # Effect is hardcoded in scoring logic
        'is_used': False
    },
    'erosion_win': {
        'name': "Essence of Erosion",
        'description': "Permanently changes scoring. Your new score becomes Old Score + Product.",
        'apply': lambda g: None, # Effect is hardcoded in scoring logic
        'is_used': False
    },
    'road_sign_win': {
        'name': "Pathfinder's Insight",
        'description': "Permanently adds each card's risk percentage to its value during multiplication.",
        'apply': lambda g: None, # Effect is hardcoded in scoring logic
        'is_used': False
    },
    'eclipse_win': {
        'name': "Eclipse's Favor",
        'description': "The maximum value a card can reach is increased by 10x.",
        'apply': lambda g: None, # Effect is hardcoded in game logic
        'is_used': False
    },
}

BUFF_LIST = list(BUFF_DATA.keys())

def apply_buff(buff_id, game_instance):
    if buff_id in BUFF_DATA:
        BUFF_DATA[buff_id]['apply'](game_instance)
        BUFF_DATA[buff_id]['is_used'] = True

def show_modifier_animation(game_instance, text, card=None, color=None,  delay=0):
    """Creates and adds a score modifier animation, now with color support."""
    # Set a default color if none is provided during the function call
    if color is None:
        color = (255, 223, 0)  # Default gold color

    if card:
        start_pos = card.get_screen_rect().center
        end_pos = (start_pos[0], start_pos[1] - 50)
    else:
        start_pos = (config.VIRTUAL_WIDTH / 2, config.VIRTUAL_HEIGHT / 2 + 50)
        end_pos = (config.VIRTUAL_WIDTH / 2, config.VIRTUAL_HEIGHT / 2)

    anim = animations.ScoreModifierAnimation(
        text,
        start_pos,
        end_pos,
        color,  
        assets.fonts['small'],
        delay=delay
    )
    game_instance.modifier_animations.append(anim)

def countryside_robbery_apply(g):
    """Instantly divides the score by the number of turns."""
    if g.current_boss:
        show_modifier_animation(g, "Cannot be used during boss fights!")
        return
    if g.turn_count > 0:
        original_score = g.score
        g.score //= g.turn_count
        reduction = original_score - g.score
        show_modifier_animation(g, f"Score / {g.turn_count}! -{g.format_large_number(reduction)}")
    else:
        show_modifier_animation(g, "No effect on turn 0!")

def royal_pardon(g):
    alive_cards = [card for card in g.get_all_cards() if card.alive]
    if not alive_cards: return
    lowest_cards = sorted(alive_cards, key=lambda c: c.value)[:3]
    
    for card in lowest_cards:
        # MODIFIED: Use the proper shatter effect.
        card.trigger_shatter_effect(g.sky_background)

    for card in g.get_all_cards():
        if card.alive:
            card.clicks = 0
            card.flash_timer = 30
            card._mark_dirty()
    show_modifier_animation(g, "Royal Pardon!")

def add_buff_status_to_random_card(g, status, **kwargs):
    eligible_cards = [c for c in g.get_all_cards() if c.alive]
    if not eligible_cards:
        return

    if status == 'knighted':
        num = min(2, len(eligible_cards))
    elif status == 'veteran':
        num = min(3, len(eligible_cards))
    else:
        num = 1

    selected_cards = random.sample(eligible_cards, num)
    for card in selected_cards:
        card.statuses.add(status)
        for key, value in kwargs.items():
            setattr(card, f"status_{status}_{key}", value)
        card.flash_timer = 30
        card._mark_dirty()
        animation_text = f"{status.replace('_', ' ').title()}!"
        show_modifier_animation(g, animation_text, card)

def pudding_king(g):
    """Adds a new, locked card with a value equal to the current card count."""
    card_count = len(g.get_all_cards())
    new_card = g.add_new_card(value=card_count)
    new_card.statuses.add('locked') # Makes the card untappable
    new_card._mark_dirty()

    g.reposition_cards()

    if new_card.parent_card:
        start_pos = new_card.parent_card.get_screen_rect().center
    else:
        new_card.rect.topleft = (new_card.target_x, new_card.target_y)
        new_card.is_moving = False
        start_pos = new_card.rect.center
    new_card.pop_in_animation.start(start_pos)
    new_card.flash_timer = 30

    show_modifier_animation(g, "Pudding King's Gift!")

def unwavering_loyalty_apply(g):
    """Delete your lowest powered card, then instantly cut the player's current score or the boss's HP in half."""
    alive_cards = [card for card in g.get_all_cards() if card.alive]
    if alive_cards:
        lowest_card = min(alive_cards, key=lambda c: c.value)
        # MODIFIED: Use the proper shatter effect.
        lowest_card.trigger_shatter_effect(g.sky_background)
        g.reposition_cards()

    if g.current_boss:
        original_hp = g.current_boss['hp']
        g.current_boss['hp'] //= 2
        reduction = original_hp - g.current_boss['hp']
        show_modifier_animation(g, f"Boss HP Halved! -{g.format_large_number(reduction)}")
    else:
        original_score = g.score
        g.score //= 2
        reduction = original_score - g.score
        show_modifier_animation(g, f"Score Halved! -{g.format_large_number(reduction)}")
        g.score_blink_timer = 120

def war_bonds_apply(g):
    """Instantly reduces the player's current score or the boss's HP by 10%."""
    if g.current_boss:
        reduction = int(g.current_boss['hp'] * 0.10)
        g.current_boss['hp'] -= reduction
        show_modifier_animation(g, f"Boss HP Reduced by 10%! -{g.format_large_number(reduction)}")
    else:
        reduction = int(g.score * 0.10)
        g.score -= reduction
        show_modifier_animation(g, f"Score Reduced by 10%! -{g.format_large_number(reduction)}")

def add_game_buff(g, buff_id, **kwargs):
    g.active_buffs[buff_id] = kwargs
    buff_name = BUFF_DATA.get(buff_id, {}).get('name', buff_id)
    show_modifier_animation(g, f"{buff_name}!")

def divine_favor(g):
    most_risked_card = None
    max_risk = -1
    all_cards = [c for c in g.get_all_cards() if c.alive]
    if not all_cards: return
    for card in all_cards:
        if card.get_risk_percentage() > max_risk:
            max_risk = card.get_risk_percentage()
            most_risked_card = card

    if most_risked_card:
        most_risked_card.value *= 2
        most_risked_card.clicks = 0
        most_risked_card.flash_timer = 30
        most_risked_card._mark_dirty()
        show_modifier_animation(g, "Divine Favor!", most_risked_card)

def foul_hooters(g):
    alive_cards = [card for card in g.get_all_cards() if card.alive]
    if not alive_cards:
        show_modifier_animation(g, "No cards to delete!")
        return

    lowest_card = min(alive_cards, key=lambda c: c.value)
    # MODIFIED: Use the proper shatter effect.
    lowest_card.trigger_shatter_effect(g.sky_background)
    
    remaining_cards = [card for card in g.get_all_cards() if card.alive]
    if not remaining_cards:
        show_modifier_animation(g, "No cards left to reduce risk!")
        return

    sorted_cards = sorted(remaining_cards, key=lambda c: c.value)
    half = len(sorted_cards) // 2
    cards_to_reduce_risk = sorted_cards[:half] if half > 0 else []

    for card in cards_to_reduce_risk:
        card.clicks = max(0, card.clicks - 5)
        card.flash_timer = 30
        card._mark_dirty()

    show_modifier_animation(g, "Foul Hooters!")

def breastfeeding(g):
    all_cards = [c for c in g.get_all_cards() if c.alive]
    if not all_cards: return
    cards_to_buff = random.sample(all_cards, k=min(2, len(all_cards)))
    if len(cards_to_buff) > 0:
        cards_to_buff[0].value += 6
        cards_to_buff[0].flash_timer = 30
        cards_to_buff[0]._mark_dirty()
    if len(cards_to_buff) > 1:
        cards_to_buff[1].value += 9
        cards_to_buff[1].flash_timer = 30
        cards_to_buff[1]._mark_dirty()
    show_modifier_animation(g, "Breastfeeding!")

def its_a_boy(g):
    eligible_cards = [c for c in g.get_all_cards() if c.alive and not c.parent_card]
    if eligible_cards:
        card_to_copy = random.choice(eligible_cards)
        new_card = g.add_new_card(value=card_to_copy.value)

        g.reposition_cards()

        if new_card.parent_card:
            start_pos = new_card.parent_card.get_screen_rect().center
        else:
            new_card.rect.topleft = (new_card.target_x, new_card.target_y)
            new_card.is_moving = False
            start_pos = new_card.rect.center
        new_card.pop_in_animation.start(start_pos)

        show_modifier_animation(g, "It's a Boy!")

def _apply_reboot(g):
    """Deletes all cards except the 3 lowest value cards and resets the score AND prefixes to zero."""
    alive_cards = [card for card in g.get_all_cards() if card.alive]
    if len(alive_cards) <= 3:
        show_modifier_animation(g, "Not enough cards to Reboot!")
        return

    lowest_cards = sorted(alive_cards, key=lambda c: c.value)[:3]
    cards_to_delete = [card for card in alive_cards if card not in lowest_cards]

    for card in cards_to_delete:
        card.trigger_shatter_effect(g.sky_background)

    g.reposition_cards()
    
    g.score = 0
    g.fortiori_prefix = "" # Reset the letter prefixes (e.g., "FFF")
    g.fortiori_index = 0   # Reset the letter sequence index
    
    g.score_blink_timer = 120
    show_modifier_animation(g, "System Reboot: Prefixes Purged!")

def banner_of_unity(g):
    all_alive_cards = [c for c in g.get_all_cards() if c.alive]
    if len(all_alive_cards) >= 1 and g.cards:
        first_card_val = g.cards[0].value
        sorted_cards = sorted(all_alive_cards, key=lambda c: c.value, reverse=True)
        for card in sorted_cards[:5]:
            card.value += first_card_val
            card.flash_timer = 30
            card._mark_dirty()
        show_modifier_animation(g, "Banner of Unity!")

def balls(g):
    for card in g.get_all_cards():
        if card.alive and card.value % 2 == 0:
            card.value += 2
            card.flash_timer = 30
            card._mark_dirty()
    show_modifier_animation(g, "Balls!")

def peenur(g):
    for card in g.get_all_cards():
        if card.alive and card.value % 2 != 0:
            card.value += 3
            card.flash_timer = 30
            card._mark_dirty()
    show_modifier_animation(g, "Peenur!")

def harnessing_fear(g):
    for card in g.get_all_cards():
        if card.alive:
            card.value += card.get_risk_percentage()
            card.flash_timer = 30
            card._mark_dirty()
    show_modifier_animation(g, "Harnessing Fear!")

def leg_day(g):
    cards_to_buff = [c for c in g.get_all_cards() if c.alive and c.value < 10]
    if cards_to_buff:
        for card in cards_to_buff:
            card.value = 10
            card.flash_timer = 30
            card._mark_dirty()
        show_modifier_animation(g, "Leg Day!")

def four_of_a_kind(g):
    # Use get_all_cards to target the first 4 cards regardless of stacking
    all_cards = [c for c in g.get_all_cards() if c.alive]
    for i, card in enumerate(all_cards):
        if i < 4:
            card.value = card.value ** 2
            card.flash_timer = 30
            card._mark_dirty()
    show_modifier_animation(g, "Four of a Kind!")

def time_travel(g):
    if g.current_boss:
        show_modifier_animation(g, "Cannot be used in boss fights!")
        return

    g.turn_count = max(0, g.turn_count - 5)
    g.current_map_index = max(-1, g.current_map_index - 5)
    for i in range(g.current_map_index + 1, g.current_map_index + 6):
        if 0 <= i < len(g.game_map) and g.game_map[i].get('type') == 'boss':
            g.game_map[i] = {'type': 'split', 'count': 1}
    show_modifier_animation(g, "Time Travel!")

def asmongold_apply(g):
    """Delete the 2 lowest value cards and give every other card +2 value."""
    alive_cards = [card for card in g.get_all_cards() if card.alive]
    if len(alive_cards) < 2:
        show_modifier_animation(g, "Not enough cards!")
        return

    lowest_cards = sorted(alive_cards, key=lambda c: c.value)[:2]
    cards_to_keep = [card for card in alive_cards if card not in lowest_cards]

    for card in lowest_cards:
        # MODIFIED: Use the proper shatter effect.
        card.trigger_shatter_effect(g.sky_background)

    for card in cards_to_keep:
        card.value += 2
        card.flash_timer = 30
        card._mark_dirty()

    g.reposition_cards()
    show_modifier_animation(g, "Vendor Trash Deleted!")

def three_fools(g):
    new_cards = []
    for _ in range(3):
        new_card = g.add_new_card(value=2)
        new_card.lives = 1 # Set lives explicitly for consistency
        new_cards.append(new_card)

    g.reposition_cards()

    for card in new_cards:
        if card.parent_card:
            start_pos = card.parent_card.get_screen_rect().center
        else:
            card.rect.topleft = (card.target_x, card.target_y)
            card.is_moving = False
            start_pos = card.rect.center
        card.pop_in_animation.start(start_pos)
        
        card.clicks = 25 # 50% risk
        card.flash_timer = 30
        card._mark_dirty()

    show_modifier_animation(g, "Three Fools!")

def _apply_gripping_tale(g):
    """For every card with 30% or more risk, gain one split."""
    eligible_cards = [c for c in g.get_all_cards() if c.alive and c.get_risk_percentage() >= 30]
    splits_gained = len(eligible_cards)

    if splits_gained > 0:
        g.split += splits_gained
        show_modifier_animation(g, f"+{splits_gained} Splits!")
    else:
        show_modifier_animation(g, "No cards with enough risk!")

def _apply_for_those_who_come_after(g):
    """For every card with one life, give it another life."""
    cards_revitalized = 0
    for card in g.get_all_cards():
        if card.alive and card.lives == 1:
            card.lives += 1
            card.flash_timer = 30
            card._mark_dirty()
            cards_revitalized += 1

    if cards_revitalized > 0:
        show_modifier_animation(g, f"{cards_revitalized} cards were reinforced!")
    else:
        show_modifier_animation(g, "No cards had only one life.")

def _apply_this_ffffire(g):
    """Deletes the highest value card to create 3 new, weak cards."""
    alive_cards = [c for c in g.get_all_cards() if c.alive]
    if not alive_cards:
        show_modifier_animation(g, "No cards to sacrifice!")
        return

    card_to_sacrifice = max(alive_cards, key=lambda card: card.value)
    # MODIFIED: Use the proper shatter effect.
    card_to_sacrifice.trigger_shatter_effect(g.sky_background)

    new_cards_list = []
    for _ in range(3):
        new_card = g.add_new_card(value=1)
        new_card.lives = 1
        new_cards_list.append(new_card)

    g.reposition_cards()

    for card in new_cards_list:
        if card.parent_card:
            start_pos = card.parent_card.get_screen_rect().center
        else:
            card.rect.topleft = (card.target_x, card.target_y)
            card.is_moving = False
            start_pos = card.rect.center
        card.pop_in_animation.start(start_pos)

    show_modifier_animation(g, "A worthy sacrifice!")