import random
import math
import sys
import options

def is_prime(n):
    """Helper function to check if a number is prime."""
    n = int(n)
    if n <= 1: return False
    if n <= 3: return True
    if n % 2 == 0 or n % 3 == 0: return False
    i = 5
    while i * i <= n:
        if n % i == 0 or n % (i + 2) == 0:
            return False
        i += 6
    return True

# --- Boss 1: The Gambler ---
def gambler_check_victory(game):
    """Instant victory if sum of all card values is prime."""
    total_value = sum(c.value for c in game.get_all_cards() if c.alive)
    return is_prime(total_value)

def gambler_apply_reward(game):
    """PERMANENT BUFF: Prime numbers multiply twice."""
    game.permanent_buffs.add('gambler_win')

def gambler_apply_penalty(game):
    """PERMANENT DEBUFF: Cards reaching prime values get locked."""
    game.permanent_debuffs.add('gambler_loss')

# --- Boss 2: The Road Sign (MODIFIED) ---
def road_sign_calculate_hp(game):
    """HP is 1.5x the player's current score."""
    return (int(game.score * 1.5) if game.score > 0 else 750) 

def road_sign_apply_reward(game):
    """PERMANENT BUFF: Cards with value X and risk Y% first multiply X, then add Y."""
    game.permanent_buffs.add('road_sign_win')

def road_sign_apply_penalty(game):
    """PERMANENT DEBUFF: Each tap increases risk by 4% instead of 2%."""
    game.permanent_debuffs.add('road_sign_loss')

# --- Boss 3: The Black (MODIFIED) ---
def the_black_calculate_hp(game):
    """HP is 1.5x the player's current score."""
    return (int(game.score * 1.5) if game.score > 0 else 1000) 

def the_black_apply_start_challenge(game):
    """Disables one random stack at the start of the fight."""
    active_stacks = [c for c in game.cards if c.alive]
    if active_stacks:
        target_stack_parent = random.choice(active_stacks)
        all_cards_in_stack = [target_stack_parent] + target_stack_parent.stacked_cards
        for card in all_cards_in_stack:
            card.statuses.add('blackout')
            card._mark_dirty()
        game.bf.show_modifier_animation(game, "Locked!", target_stack_parent)

def the_black_apply_turn_challenge(game):
    """Disables one random stack each turn, and re-enables the previous one."""
    for card in game.get_all_cards():
        if 'blackout' in card.statuses:
            card.statuses.remove('blackout')
            card._mark_dirty()
    
    active_stacks = [c for c in game.cards if c.alive]
    if active_stacks:
        target_stack_parent = random.choice(active_stacks)
        all_cards_in_stack = [target_stack_parent] + target_stack_parent.stacked_cards
        for card in all_cards_in_stack:
            card.statuses.add('blackout')
            card._mark_dirty()
        game.bf.show_modifier_animation(game, "Locked!", target_stack_parent)

def the_black_apply_reward(game):
    """PERMANENT BUFF: All cards in a random column gain 3 extra lives."""
    eligible_stacks = [c for c in game.cards if c.alive]
    if eligible_stacks:
        target_stack = random.choice(eligible_stacks)
        all_cards_in_stack = [target_stack] + target_stack.stacked_cards
        for card in all_cards_in_stack:
            card.lives += 3
            card.flash_timer = 60
        game.bf.show_modifier_animation(game, "+3 Lives!", target_stack)

def the_black_apply_penalty(game):
    """PERMANENT DEBUFF: Reset value of the most populated stack without resetting risk."""
    most_populated_stack = None
    max_stack_size = -1
    for card in game.cards:
        if card.alive:
            stack_size = 1 + len(card.stacked_cards)
            if stack_size > max_stack_size:
                max_stack_size = stack_size
                most_populated_stack = card
    
    if most_populated_stack:
        for card_in_stack in [most_populated_stack] + most_populated_stack.stacked_cards:
            card_in_stack.value = 1
        most_populated_stack.flash_timer = 60


# --- Boss 5: The Tapper ---
def tapper_calculate_hp(game):
    """HP is 2x the player's current score."""
    return (int(game.score * 3) if game.score > 0 else 1000) 
def tapper_apply_start_challenge(game):
    """Grants the player 5 splits at the start of the fight."""
    game.split += 3
    game.bf.show_modifier_animation(game, "+5 Splits!")
def tapper_apply_reward(game):
    """SPECIAL BUFF: Adds more split nodes to the future map."""
    converted_count = 0
    for i in range(game.current_map_index + 1, len(game.game_map)):
        if converted_count >= 3: break
        if game.game_map[i]['type'] == 'empty':
            if random.random() < 0.50:
                game.game_map[i]['type'] = game.mg.SPLIT
                game.game_map[i]['count'] = random.randint(1,2)
                converted_count += 1
def tapper_apply_penalty(game):
    """PERMANENT DEBUFF: 50% chance for a tap to not increase value (risk still increases)."""
    game.permanent_debuffs.add('tapper_penalty')

# --- Boss 6: The Six (MODIFIED) ---
def the_six_calculate_hp(game):
    return (int(game.score * 3) if game.score > 0 else 5000) 

def the_six_apply_turn_challenge(game):
    """Cards with a value of 7 or more lose 1 value each turn."""
    for card in game.get_all_cards():
        if card.alive and card.value >= 7:
            card.value -= 1
            card.flash_timer = 30

def the_six_apply_reward(game):
    """PERMANENT BUFF: 10% of your current score is added to the product each turn."""
    game.permanent_buffs.add('the_six_win')

def the_six_apply_penalty(game):
    """PENALTY: Two random cards permanently lose 1 value."""
    for _ in range(2):
        eligible_cards = [c for c in game.get_all_cards() if c.alive and c.value > 1]
        if eligible_cards:
            target_card = random.choice(eligible_cards)
            target_card.value -= 1
            target_card.flash_timer = 60

# --- Boss 7: The Pulldown (MODIFIED) ---
def pulldown_calculate_hp(game):
    operation = options.game_settings.get('scoring_operation', 'multiply')
    if operation == 'add':
        result = 0
        for card in game.cards:
            if card.alive and card.stacked_cards:
                result += card.stacked_cards[-1].value
        return max(1000, result) 
    else:
        result = 1
        for card in game.cards:
            if card.alive and card.stacked_cards:
                result *= card.stacked_cards[-1].value
        return max(1000, result)

def pulldown_apply_reward(game):
    """PERMANENT BUFF: When a card in a stack gets a buff, all cards in that stack get it."""
    game.permanent_buffs.add('pulldown_win')

def pulldown_apply_penalty(game):
    """PERMANENT DEBUFF: When any card gets a debuff, all cards in its stack get that debuff."""
    game.permanent_debuffs.add('pulldown_loss')

# --- Boss 8: The Diminisher ---
def the_diminisher_calculate_hp(game):
    return (int(game.score * 2) if game.score > 0 else 2000) 
def the_diminisher_apply_reward(game):
    """PERMANENT BUFF: The final product of a multiplication is squared."""
    game.permanent_buffs.add('diminisher_win')
def the_diminisher_apply_penalty(game):
    """PERMANENT DEBUFF: The score required to not lose a turn is doubled."""
    game.permanent_debuffs.add('diminisher_loss')

# --- Boss 9: DLSS ---
def dlss_calculate_hp(game):
    """HP is 6x the player's current score."""
    return (int(game.score * 5) if game.score > 0 else 6000)

def dlss_apply_start_challenge(game):
    game.video_settings_before_boss = {
        'resolution': options.game_settings['resolution'],
        'fullscreen': options.game_settings['fullscreen']
    }
    game.request_video_mode_change = {
        'resolution': (500, 281),
        'fullscreen': False 
    }
    game.dlss_mode = True

def dlss_apply_reward(game):
    """PERMANENT BUFF: Grants 'dlss_win'."""
    game.permanent_buffs.add('dlss_win')
    options.game_settings['resolution'] = (1280, 720)
    options.game_settings['fullscreen'] = False
    options.save_settings()

def dlss_apply_penalty(game):
    game.game_over_message = "LOL YOU LOSE"
    game.game_over = True

# --- Boss 10: Jumper ---
def jumper_calculate_hp(game):
    return (int(game.score * 2.5) if game.score > 0 else 3000)

def jumper_apply_start_challenge(game):
    """Initializes the debuff list for the fight."""
    game.temporary_boss_debuffs = []

def jumper_apply_turn_challenge(game):
    available_debuffs = [
        d for d in list(game.db.DEBUFF_DATA.keys())
        if d not in game.active_debuffs and d not in game.permanent_debuffs
    ]
    if len(available_debuffs) < 3:
        available_debuffs = list(game.db.DEBUFF_DATA.keys())

    game.jumper_debuff_choices = random.sample(available_debuffs, 3)
    game.jumper_choice_buttons = []
    card_w, card_h = 280, 380
    num_cards = len(game.jumper_debuff_choices)
    card_spacing = 40
    total_width = (num_cards * card_w) + ((num_cards - 1) * card_spacing)
    start_x = (game.config.VIRTUAL_WIDTH - total_width) / 2
    y_pos = (game.config.VIRTUAL_HEIGHT - card_h) / 2
    
    for i, debuff_id in enumerate(game.jumper_debuff_choices):
        x = start_x + i * (card_w + card_spacing)
        btn = game.Button(x, y_pos, card_w, card_h, "") 
        game.jumper_choice_buttons.append(btn)
    game.show_jumper_debuff_choice = True

def jumper_apply_reward(game):
    """PERMANENT BUFF: Grants 'jumper_win' for spacebar zoom."""
    game.permanent_buffs.add('jumper_win')

def jumper_apply_penalty(game):
    """PENALTY: Adds two random debuffs for 99 turns."""
    for _ in range(2):
        debuff_id = random.choice(list(game.db.DEBUFF_DATA.keys()))
        game.db.apply_debuff(debuff_id, game, duration=99)

# --- Boss 11: The Architect ---
def architect_calculate_hp(game):
    """HP = (stacks * 5000) + (total cards * 1000)"""
    num_stacks = len(game.cards)
    total_cards = len(game.get_all_cards())
    hp = (num_stacks * 5000) + (total_cards * 1000)
    return max(10000, hp) 

def architect_apply_turn_challenge(game):
    """Merges weakest stacks."""
    total_cards = len(game.get_all_cards())
    num_to_merge = 2
    if total_cards > 50:
        num_to_merge = 5
    elif total_cards > 21:
        num_to_merge = 3
    
    for _ in range(num_to_merge - 1):
        if len(game.cards) < 2: break
        stack_values = []
        for stack in game.cards:
            total_val = sum(c.value for c in [stack] + stack.stacked_cards if c.alive)
            stack_values.append((total_val, stack))
        sorted_stacks = sorted(stack_values, key=lambda x: x[0])
        weakest_stack = sorted_stacks[0][1]
        target_stack = sorted_stacks[1][1]
        cards_to_move = [weakest_stack] + weakest_stack.stacked_cards
        for card in cards_to_move:
            card.parent_card = target_stack
        target_stack.stacked_cards.extend(cards_to_move)
        game.cards.remove(weakest_stack)
        
    game.reposition_cards()
    game.bf.show_modifier_animation(game, "Merged!")

def architect_apply_reward(game):
    """PERMANENT BUFF: Splits become 3-way."""
    game.permanent_buffs.add('architect_win')

def architect_apply_penalty(game):
    """PERMANENT DEBUFF: Risky stacks can collapse."""
    game.permanent_debuffs.add('architect_loss')

# --- Boss 12: The Jester ---
def jester_calculate_hp(game):
    """HP is random between 1x and 5x score."""
    return random.randint(game.score * 1, game.score * 5) if game.score > 0 else 2500

def jester_apply_start_challenge(game):
    pass 

def jester_apply_reward(game):
    """PERMANENT BUFF: 15% chance for x5 tap value."""
    game.permanent_buffs.add('jester_win')

def jester_apply_penalty(game):
    """PERMANENT DEBUFF: Card values are permanently hidden."""
    game.permanent_debuffs.add('fools_folly')

# --- Boss 13: Timekeeper ---
def timekeeper_calculate_hp(game):
    return (int(game.score * 3) if game.score > 0 else 7000)

def timekeeper_apply_start_challenge(game):
    """Initiates the speed-switching timer."""
    game.timekeeper_timer = random.uniform(3, 5)

def timekeeper_apply_reward(game):
    """PERMANENT BUFF: Game speed permanently 2x."""
    game.permanent_buffs.add('timekeeper_win')

def timekeeper_apply_penalty(game):
    """PERMANENT DEBUFF: Game speed permanently 0.25x."""
    game.permanent_debuffs.add('timekeeper_loss')

# --- Boss 14: The Chemist ---
def chemist_calculate_hp(game):
    return (int(game.score * 1.1) if game.score > 0 else 4000)

def chemist_apply_reward(game):
    """PERMANENT BUFF: 50% chance for no risk on tap > 16% risk."""
    game.permanent_buffs.add('chemist_win')

def chemist_apply_penalty(game):
    """PERMANENT DEBUFF: All cards start at 20% risk."""
    for card in game.get_all_cards():
        if card.alive:
            card.clicks = 10 
            card._mark_dirty()
    game.permanent_debuffs.add('chemist_loss')

# --- Boss 15: The Big One ---
def the_big_one_calculate_hp(game):
    """HP is 10x current score."""
    return (int(game.score * 10) if game.score > 0 else 50000)

def the_big_one_apply_reward(game):
    """REWARD: Gain 30 coins."""
    game.coins += 30
    game.bf.show_modifier_animation(game, "+30 Coins!", color=(255, 215, 0))

def the_big_one_apply_penalty(game):
    pass

# --- Final Bosses ---
def eclipse_calculate_hp(game): return int(game.score * 5) 
def eclipse_apply_start_challenge(game):
    for card in game.get_all_cards():
        if card.alive: card.clicks = 25 
def eclipse_apply_reward(game): game.permanent_buffs.add('eclipse_win')
def eruption_calculate_hp(game): return sum(c.value for c in game.get_all_cards() if c.alive) * 5
def eruption_apply_start_challenge(game):
    for card in game.get_all_cards(): card.value = 1
def eruption_apply_reward(game):
    game.max_cards += 3
    for _ in range(7): game.add_new_card()
def erosion_calculate_hp(game): return int(game.score * 3) 
def erosion_apply_turn_challenge(game):
    if game.cards:
        card_to_lose = random.choice(game.cards)
        card_to_lose.is_falling = True; card_to_lose.alive = False
def erosion_apply_reward(game):
    game.permanent_buffs.add('erosion_win')
    game.sky_background.set_permanent_rain(True)
def endeavor_calculate_hp(game): return int(game.score * 10) 
def endeavor_apply_start_challenge(game): game.show_endeavor_choice = True
def endeavor_apply_reward(game): game.permanent_buffs.add('endeavor_win')


# ==============================================================================
# --- BOSS DATA STRUCTURE & CONTROL ---
# ==============================================================================

BOSS_DATA = {
    'gambler':        {'name': 'The Gambler',     'duration': 2, 'type': 'regular', 'description': "  Instantly win if the sum of all card values is a prime number.\nVictory: Products from prime-valued cards are calculated twice.\nDefeat: Cards with prime values are permanently locked.", 'calculate_hp': lambda g: 2, 'check_victory_condition': gambler_check_victory, 'apply_reward': gambler_apply_reward, 'apply_penalty': gambler_apply_penalty, 'reward_id': 'gambler_win', 'penalty_id': 'gambler_loss', 'is_beaten_once': False},
    'road_sign':      {'name': 'The Road Sign',   'duration': 3, 'type': 'regular', 'description': "  Each card's risk percentage is multiplied instead of its value.\nVictory: The final product is multiplied by card value, then the card's risk is added.\nDefeat: Each tap increases risk by 4% instead of 2%.", 'calculate_hp': road_sign_calculate_hp, 'apply_reward': road_sign_apply_reward, 'apply_penalty': road_sign_apply_penalty, 'reward_id': 'road_sign_win', 'penalty_id': 'road_sign_loss', 'is_beaten_once': False},
    'the_black':      {'name': 'The Black',       'duration': 3, 'type': 'regular', 'description': "  A random card stack is disabled each turn.\nVictory: All cards in a random stack gain 3 extra lives.\nDefeat: The value of your most populated stack is reset to 1.", 'calculate_hp': the_black_calculate_hp, 'apply_start_challenge': the_black_apply_start_challenge, 'apply_turn_challenge': the_black_apply_turn_challenge, 'apply_reward': the_black_apply_reward, 'apply_penalty': the_black_apply_penalty, 'reward_id': 'the_black_win', 'penalty_id': 'the_black_loss', 'is_beaten_once': False},
    'the_tapper':     {'name': 'The Tapper',      'duration': 3, 'type': 'regular', 'description': "  Tapping cards does not increase their value. You get 3 free splits!\nVictory: More split events are added to the future map.\nDefeat: Tapping a card has a 50% chance to not increase its value.", 'calculate_hp': tapper_calculate_hp, 'apply_start_challenge': tapper_apply_start_challenge, 'apply_reward': tapper_apply_reward, 'apply_penalty': tapper_apply_penalty, 'reward_id': 'the_tapper_win', 'penalty_id': 'tapper_penalty', 'is_beaten_once': False},
    'the_six':        {'name': 'The Six',         'duration': 3, 'type': 'regular', 'description': "  Each turn, cards with a value of 7 or more lose 1 value.\nVictory: 10% of your current score is added to your product each turn.\nDefeat: Two random cards permanently lose 1 value.", 'calculate_hp': the_six_calculate_hp, 'apply_turn_challenge': the_six_apply_turn_challenge, 'apply_reward': the_six_apply_reward, 'apply_penalty': the_six_apply_penalty, 'reward_id': 'the_six_win', 'penalty_id': 'the_six_loss', 'is_beaten_once': False},
    'pulldown':       {'name': 'The Pulldown',    'duration': 3, 'type': 'regular', 'description': "  Only the front card of each stack contributes to the score. Single cards are ignored.\nVictory: When a card is buffed, all cards in its stack get the same buff.\nDefeat: When a card is debuffed, all cards in its stack get the same debuff.", 'calculate_hp': pulldown_calculate_hp, 'apply_reward': pulldown_apply_reward, 'apply_penalty': pulldown_apply_penalty, 'reward_id': 'pulldown_win', 'penalty_id': 'pulldown_loss', 'is_beaten_once': False},
    'the_diminisher': {'name': 'The Diminisher',  'duration': 3, 'type': 'regular', 'description': "  Your total multiplied damage is halved before hitting the boss.\nVictory: The final product of each turn is permanently Doubled.\nDefeat: The score required to avoid losing is permanently doubled.", 'calculate_hp': the_diminisher_calculate_hp, 'apply_reward': the_diminisher_apply_reward, 'apply_penalty': the_diminisher_apply_penalty, 'reward_id': 'diminisher_win', 'penalty_id': 'diminisher_loss', 'is_beaten_once': False},
    
    'dlss':           {'name': 'DLSS',          'duration': 4, 'type': 'regular', 'description': "  The game resolution is shrunk to 500x281.\nVictory: Unlocks 1280x720 windowed mode (Requires game restart).\nDefeat: LOL YOU LOSE.", 'calculate_hp': dlss_calculate_hp, 'apply_start_challenge': dlss_apply_start_challenge, 'apply_reward': dlss_apply_reward, 'apply_penalty': dlss_apply_penalty, 'reward_id': 'dlss_win', 'penalty_id': 'dlss_loss', 'is_beaten_once': False},
    'jumper':         {'name': 'Jumper',        'duration': 4, 'type': 'regular', 'description': "  Each turn, you must choose one of three new debuffs.\nVictory: Press [SPACE] to zoom in on the cursor.\nDefeat: Gain two random debuffs.", 'calculate_hp': jumper_calculate_hp, 'apply_start_challenge': jumper_apply_start_challenge, 'apply_turn_challenge': jumper_apply_turn_challenge, 'apply_reward': jumper_apply_reward, 'apply_penalty': jumper_apply_penalty, 'reward_id': 'jumper_win', 'penalty_id': 'jumper_loss', 'is_beaten_once': False},
    'architect':      {'name': 'The Architect', 'duration': 5, 'type': 'regular', 'description': "  Merges your weakest card stacks each turn.\nVictory: Splits now divide cards into 3 parts.\nDefeat: Stacks of 5+ cards may collapse, destroying a card.", 'calculate_hp': architect_calculate_hp, 'apply_turn_challenge': architect_apply_turn_challenge, 'apply_reward': architect_apply_reward, 'apply_penalty': architect_apply_penalty, 'reward_id': 'architect_win', 'penalty_id': 'architect_loss', 'is_beaten_once': False},
    'jester':         {'name': 'The Jester',    'duration': 3, 'type': 'regular', 'description': "  Card values and boss HP are hidden. Taps are 50/50 increase/decrease.\nVictory: 15% chance for taps to be 5x value.\nDefeat: Card values are permanently hidden.", 'calculate_hp': jester_calculate_hp, 'apply_start_challenge': jester_apply_start_challenge, 'apply_reward': jester_apply_reward, 'apply_penalty': jester_apply_penalty, 'reward_id': 'jester_win', 'penalty_id': 'fools_folly', 'is_beaten_once': False},
    'timekeeper':     {'name': 'Timekeeper',    'duration': 4, 'type': 'regular', 'description': "  Game speed randomly switches between 0.25x and 2x every few seconds.\nVictory: Game speed is permanently 2x.\nDefeat: Game speed is permanently 0.25x.", 'calculate_hp': timekeeper_calculate_hp, 'apply_start_challenge': timekeeper_apply_start_challenge, 'apply_reward': timekeeper_apply_reward, 'apply_penalty': timekeeper_apply_penalty, 'reward_id': 'timekeeper_win', 'penalty_id': 'timekeeper_loss', 'is_beaten_once': False},
    'chemist':        {'name': 'The Chemist',   'duration': 3, 'type': 'regular', 'description': "  Only cards with >10% risk contribute their value (others = 1).\nVictory: Taps on cards with >16% risk have a 50% chance to not add risk.\nDefeat: All cards (now and future) start with 20% risk.", 'calculate_hp': chemist_calculate_hp, 'apply_reward': chemist_apply_reward, 'apply_penalty': chemist_apply_penalty, 'reward_id': 'chemist_win', 'penalty_id': 'chemist_loss', 'is_beaten_once': False},
    'the_big_one':    {'name': 'The Big One',   'duration': 3, 'type': 'regular', 'description': "  It's just... big.\nVictory: Gain 30 Coins.\nDefeat: Nothing.", 'calculate_hp': the_big_one_calculate_hp, 'apply_reward': the_big_one_apply_reward, 'apply_penalty': the_big_one_apply_penalty, 'reward_id': 'the_big_one_win', 'penalty_id': 'the_big_one_loss', 'is_beaten_once': False},

    'eclipse':        {'name': 'Eclipse',         'duration': 4, 'type': 'final',   'description': "  All cards start with 50% risk.\nVictory: The maximum value a card can have is increased tenfold.\nDefeat: Game Over.", 'calculate_hp': eclipse_calculate_hp, 'apply_start_challenge': eclipse_apply_start_challenge, 'apply_reward': eclipse_apply_reward, 'reward_id': 'eclipse_win', 'is_beaten_once': False},
    'eruption':       {'name': 'Eruption',        'duration': 4, 'type': 'final',   'description': "  All cards are reset to value 1. Your score is added, not multiplied.\nVictory: Gain 3 more card slots and 7 new cards instantly.\nDefeat: Game Over.", 'calculate_hp': eruption_calculate_hp, 'apply_start_challenge': eruption_apply_start_challenge, 'apply_reward': eruption_apply_reward, 'reward_id': 'eruption_win', 'is_beaten_once': False},
    'erosion':        {'name': 'Erosion',         'duration': 4, 'type': 'final',   'description': "  A random card stack is destroyed at the start of each turn.\nVictory: Your score becomes additive (new_score = old_score + product).\nDefeat: Game Over.", 'calculate_hp': erosion_calculate_hp, 'apply_turn_challenge': erosion_apply_turn_challenge, 'apply_reward': erosion_apply_reward, 'reward_id': 'erosion_win', 'is_beaten_once': False},
    'endeavor':       {'name': 'Endeavor',        'duration': 4, 'type': 'final',   'description': "  All buffs and debuffs disabled. Each turn, choose 1 new buff and 3 debuffs.\nVictory: When you land on a debuff tile, you can choose from 3 options.\nDefeat: Game Over.", 'calculate_hp': endeavor_calculate_hp, 'apply_start_challenge': endeavor_apply_start_challenge, 'apply_reward': endeavor_apply_reward, 'reward_id': 'endeavor_win', 'is_beaten_once': False},
}

REGULAR_BOSS_IDS = [id for id, data in BOSS_DATA.items() if data['type'] == 'regular']
FINAL_BOSS_IDS = [id for id, data in BOSS_DATA.items() if data['type'] == 'final']


def start_boss_fight(game):
    """Selects and initializes a new boss fight, capping HP."""
    game.current_boss = {}
    game.temporary_boss_debuffs = [] 

    # Determine available bosses
    num_defeated = len(game.defeated_bosses)
    
    # --- CHALLENGE LOGIC CHECK ---
    challenge_id = game.active_challenge_id if hasattr(game, 'active_challenge_id') else None
    
    if challenge_id in ['day_stalker', 'night_prowler']:
        # For Boss Rush modes, only spawn Final Boss if ALL regular bosses are dead
        defeated_regulars = [bid for bid in game.defeated_bosses if bid in REGULAR_BOSS_IDS]
        is_final_boss_time = len(defeated_regulars) >= len(REGULAR_BOSS_IDS)
    else:
        # Standard logic
        is_final_boss_time = num_defeated >= 5 

    if is_final_boss_time:
        available_bosses = [id for id in FINAL_BOSS_IDS if id not in game.defeated_bosses]
    else:
        # Filter regular bosses not yet defeated
        available_bosses = [id for id in REGULAR_BOSS_IDS if id not in game.defeated_bosses]
        # Prevent Pulldown as the very first boss if it's available
        if num_defeated == 0 and 'pulldown' in available_bosses:
            available_bosses.remove('pulldown')

    if not available_bosses:
        print("WARN: No available bosses to fight!")
        return

    random.seed() 
    
    boss_id = random.choice(available_bosses)
    print(f"🎲 Boss Roulette: Picked '{boss_id}' from {len(available_bosses)} candidates.")
    
    boss_info = BOSS_DATA[boss_id]

    calculated_hp = boss_info['calculate_hp'](game)
    capped_hp = min(calculated_hp, 10**100) 

    game.current_boss = {
        'id': boss_id,
        'name': boss_info['name'],
        'hp': capped_hp,
        'max_hp': capped_hp,
        'turns_left': boss_info['duration'],
        'description': boss_info['description'],
        'prefix': game.fortiori_prefix, 
        'prefix_index': game.fortiori_index
    }

    if 'apply_start_challenge' in boss_info:
        boss_info['apply_start_challenge'](game)

    game.sound_manager.play_sfx('rumble')
    
def end_boss_fight(game, won):
    """Finalizes a boss fight, applying rewards or penalties, and logging the outcome."""
    boss_id = game.current_boss.get('id')
    if not boss_id: return

    # Revert temporary boss effects that linger after a fight
    if boss_id == 'the_black':
        for card in game.get_all_cards():
            if 'blackout' in card.statuses:
                card.statuses.remove('blackout')
    
    if boss_id == 'dlss':
        if game.video_settings_before_boss:
            game.request_video_mode_change = game.video_settings_before_boss
            game.video_settings_before_boss = None
        else:
            game.request_video_mode_change = {
                'resolution': options.game_settings['resolution'],
                'fullscreen': options.game_settings['fullscreen']
            }
        game.dlss_mode = False 

    if boss_id == 'jumper':
        for debuff_id in game.temporary_boss_debuffs:
            if debuff_id in game.active_debuffs:
                del game.active_debuffs[debuff_id]
        game.temporary_boss_debuffs = []
        game.show_jumper_debuff_choice = False 
    
    if boss_id == 'timekeeper':
        game.game_speed_multiplier = 1.0 
        game.timekeeper_timer = 0

    boss_info = BOSS_DATA[boss_id]
    outcome_description = ""
    
    if won:
        game.coins += 7
        if 'apply_reward' in boss_info:
            boss_info['apply_reward'](game)
        
        boss_info['is_beaten_once'] = True

        if boss_info['type'] == 'final':
            # Night Prowler: Game only ends if ALL final bosses are beaten
            should_win_game = True
            if hasattr(game, 'active_challenge_id') and game.active_challenge_id == 'night_prowler':
                 current_defeated_finals = [bid for bid in game.defeated_bosses if bid in FINAL_BOSS_IDS]
                 # We haven't added the current boss yet (line 549), so +1
                 if len(current_defeated_finals) + 1 < len(FINAL_BOSS_IDS):
                     should_win_game = False
            
            if should_win_game:
                game.you_won = True
                game.sound_manager.play_adaptive_music('win') 
                game.delete_save_file() 
            else:
                 game.sound_manager.play_adaptive_music('popup')
                 game.bf.show_modifier_animation(game, "BOSS DEFEATED!", None)
        else:
            game.sound_manager.play_adaptive_music('popup')
            game.bf.show_modifier_animation(game, "VICTORY!", None)

        try:
            victory_text = [line for line in boss_info['description'].split('\n') if line.startswith('Victory:')][0]
            outcome_description = f"Defeated {boss_info['name']}. {victory_text}"
        except IndexError:
            outcome_description = f"Defeated {boss_info['name']}."

    else: 
        if boss_info['type'] != 'final':
            if not hasattr(game, 'current_play_style') or game.current_play_style != 'Ancient':
                game.coins += 3
        if boss_info['type'] == 'final':
            game.game_over = True
            game.delete_save_file() 
            outcome_description = f"Was defeated by {boss_info['name']}. Game Over."
        else:
            game.sound_manager.play_adaptive_music('popup')
            if 'apply_penalty' in boss_info:
                boss_info['apply_penalty'](game)
                game.bf.show_modifier_animation(game, "DEFEAT...", None)

            try:
                defeat_text = [line for line in boss_info['description'].split('\n') if line.startswith('Defeat:')][0]
                outcome_description = f"Was defeated by {boss_info['name']}. {defeat_text}"
            except IndexError:
                outcome_description = f"Was defeated by {boss_info['name']}."
 
    game.defeated_bosses.append(boss_id)
    
    # --- CHECK BOSS RUSH CHALLENGE WIN CONDITIONS ---
    if won and hasattr(game, 'active_challenge_id') and game.active_challenge_id:
        challenge_id = game.active_challenge_id
        
        if challenge_id == 'day_stalker':
            # Day Stalker: All regular bosses + 1 final boss
            defeated_regulars = [bid for bid in game.defeated_bosses if bid in REGULAR_BOSS_IDS]
            defeated_finals = [bid for bid in game.defeated_bosses if bid in FINAL_BOSS_IDS]
            
            if len(defeated_regulars) >= len(REGULAR_BOSS_IDS) and len(defeated_finals) >= 1:
                game.you_won = True
                # Mark challenge as completed
                if hasattr(game, 'player_stats') and hasattr(game.player_stats, 'completed_challenges'):
                    if challenge_id not in game.player_stats.completed_challenges:
                        game.player_stats.completed_challenges.add(challenge_id)
                        game.player_stats.save_stats()
                game.sound_manager.play_adaptive_music('win')
                game.delete_save_file()
        
        elif challenge_id == 'night_prowler':
            # Night Prowler: All regular bosses + all final bosses
            defeated_regulars = [bid for bid in game.defeated_bosses if bid in REGULAR_BOSS_IDS]
            defeated_finals = [bid for bid in game.defeated_bosses if bid in FINAL_BOSS_IDS]
            
            if len(defeated_regulars) >= len(REGULAR_BOSS_IDS) and len(defeated_finals) >= len(FINAL_BOSS_IDS):
                game.you_won = True
                # Mark challenge as completed
                if hasattr(game, 'player_stats') and hasattr(game.player_stats, 'completed_challenges'):
                    if challenge_id not in game.player_stats.completed_challenges:
                        game.player_stats.completed_challenges.add(challenge_id)
                        game.player_stats.save_stats()
                game.sound_manager.play_adaptive_music('win')
                game.delete_save_file()
        
        elif challenge_id == 'presents_mode':
             if boss_info['type'] == 'final':
                # Mark challenge as completed and unlock achievement
                if hasattr(game, 'player_stats') and hasattr(game.player_stats, 'complete_challenge'):
                    game.player_stats.complete_challenge(challenge_id)
                elif hasattr(game, 'player_stats') and hasattr(game.player_stats, 'completed_challenges'):
                     # Fallback if complete_challenge method doesn't exist for some reason
                    if challenge_id not in game.player_stats.completed_challenges:
                        game.player_stats.completed_challenges.add(challenge_id)
                        game.player_stats.save_stats()
    # --- END BOSS RUSH CHALLENGE CHECK ---
    game.effects_history.append({
        'turn': game.turn_count,
        'type': 'boss',
        'name': boss_info['name'], 
        'description': outcome_description
    })

    game.current_boss = None
    if game.sky_background:
        game.sky_background.trigger_boss_transition(False)


def get_boss_outcome_details(game, won):
    """Parses the boss description to get the text for the outcome popup."""
    boss_id = game.current_boss.get('id')
    if not boss_id: return {}

    boss_info = BOSS_DATA[boss_id]
    
    if won:
        try:
            victory_text = [line for line in boss_info['description'].split('\n') if line.startswith('Victory:')][0]
        except IndexError:
            victory_text = "You are victorious!"
        return {
            'title': "VICTORY",
            'description': f"You have defeated {boss_info['name']}!\n\n{victory_text}",
            'color': (100, 150, 100), # GREEN
            'won': True
        }
    else: 
        try:
            defeat_text = [line for line in boss_info['description'].split('\n') if line.startswith('Defeat:')][0]
        except IndexError:
            defeat_text = "You have been defeated."
        
        game_over_text = "\n\nGame Over." if boss_info['type'] == 'final' else ""

        return {
            'title': "DEFEAT",
            'description': f"You were defeated by {boss_info['name']}.\n\n{defeat_text}{game_over_text}",
            'color': (255, 100, 100), # RED
            'won': False
        }
def handle_boss_turn_start(game):
    """Applies start-of-turn effects for the current boss and checks for end conditions."""
    if not game.current_boss: return

    boss_id = game.current_boss['id']
    boss_info = BOSS_DATA[boss_id]
    
  
    if game.current_boss['turns_left'] > 0:
        game.current_boss['turns_left'] -= 1

    if 'apply_turn_challenge' in boss_info:
        boss_info['apply_turn_challenge'](game)