import json
import os
import sys
import importlib.util
from deep_translator import GoogleTranslator

# Add the project directory to sys.path so we can import local modules
project_dir = r"d:\dnld\CarDGame"
if project_dir not in sys.path:
    sys.path.append(project_dir)

LANG_MAP = {
    'ja.json': 'ja',
    'ru.json': 'ru',
    'de.json': 'de',
    'fr.json': 'fr',
    'hi.json': 'hi'
}

lang_dir = os.path.join(project_dir, "lang")

# Phonetic/Manual overrides for specific terms
MANUAL_TRANSLATIONS = {
    'hi': {
        'ui.iori_name': 'इओरी',
        'ui.buff_name': 'बफ',
        'ui.buffs_label': 'बफ ({count})',
        'ui.buffs_unlocked': 'अनलॉक किए गए बफ़: {count}',
        'ui.compendium_buffs': 'संग्रह: बफ़',
    },
    'ja': {
        'ui.iori_name': '伊織',
        'ui.buff_name': 'バフ',
        'ui.buffs_label': 'バフ ({count})',
        'ui.buffs_unlocked': 'バフ解除: {count}',
        'ui.compendium_buffs': 'コンペンディウム: バフ',
    },
    'de': {
        'ui.iori_name': 'Iori',
        'ui.buff_name': 'Buff',
        'ui.buffs_label': 'Buffs ({count})',
        'ui.show_buffs_toggle': 'Anzeigen: Buffs',
        'ui.show_debuffs_toggle': 'Anzeigen: Debuffs',
    },
    'fr': {
        'ui.iori_name': 'Iori',
        'ui.buff_name': 'Buff',
        'ui.buffs_label': 'Buffs ({count})',
    },
    'ru': {
        'ui.iori_name': 'Иори',
        'ui.buff_name': 'Бафф',
        'ui.buffs_label': 'Баффы ({count})',
    }
}

KEYS_TO_ADD = {
    'ui': {
        'iori_name': 'Iori',
        'buff_name': 'Buff',
        'setup_new_game': 'Setup New Game',
        'select_game_mode': 'Select Game Mode',
        'total_games_played': 'Total Games Played: {count}',
        'total_games_won': 'Total Games Won: {count}',
        'status_completed': 'Status: COMPLETED',
        'status_incomplete': 'Status: Incomplete',
        'run_history_title': 'Run History',
        'no_history': 'No debuffs or boss outcomes recorded yet.',
        'coins_tooltip': 'Your current amount of Coins.',
        'splits_tooltip': 'Splits let you duplicate a card by holding it.',
        'turn_tooltip': 'The current turn number.',
        'multiply': 'Multiply',
        'add': 'Add',
        'hold_to_split': 'Hold a card to split it',
        'rmb_to_learn_more': 'Click [RMB] to learn more',
        'score_tooltip': "This is your current score. Don't let your next product be less than this!",
        'last_product_tooltip': "This was the value of your last multiplication.",
        'click_to_continue': " Click to continue",
        'click_to_continue_ellipsis': "Click to continue...",
        'click_to_exit': "Click to exit",
        'time_to_play': "Time to Play: {theme_text}",
        'impress_iori': "Score at least {threshold} to impress Iori!",
        'click_to_start': "Click or press any key to start!",
        'return_to_menu_q': "Return to menu?",
        'yes': "Yes",
        'no': "No",
        'date_iori': "Date Iori",
        'ending_gallery_count': "Ending Gallery  {unlocked}/{total}",
        'click_ending_to_enlarge': "Click ending to enlarge",
        'back': 'Back',
        'hp_label': 'HP:',
        'turns_label': 'Turns:',
        'choose_debuff': 'Choose a Debuff',
        'your_buffs': 'Your Buffs',
        'hold_lmb_to_activate': 'Hold [LMB] for 1.5s to activate.',
        'no_buffs_inventory': 'No buffs in inventory.',
        'paused': 'Paused',
        'fortiori_title': 'FORTIORI',
        'ending_unlocked': '"{name}" unlocked!  {count}/{total} endings',
        'buffs_unlocked': 'Buffs Unlocked: {count}',
        'compendium_buffs': 'Compendium: Buffs',
        'compendium_debuffs': 'Compendium: Debuffs',
        'show_buffs_toggle': 'Show: Buffs',
        'show_debuffs_toggle': 'Show: Debuffs',
        'dating_continue': 'Continue Date',
        'dating_new': 'New Date',
        'dating_gallery': 'Gallery',
        'ending_together': 'Together',
        'ending_image': 'Image',
        'ending_famous': 'Famous',
        'ending_lol': 'LOLOLOL',
        'ending_fort_iori': 'Fort Iori',
        'ending_equality': 'Equality',
        'ending_iam': 'I am',
        'ending_chaos': 'Chaos'
    },
    'splash': {
        'from': 'from',
        'love': 'With love <3'
    },
    "tutorial": {
        "welcome": "Welcome to Fortiori :D Click to continue.",
        "multiply": "Click on Multiply and see what happens ,':)",
        "waiting_for_score": "tch tch tch :o",
        "score": "The result becomes your new Score! Your next product must be GREATER than this to continue :O",
        "tap_card": "Now, tap a card [LMB] to increase its value :) or [RMB] to learn something about it.",
        "split_gained": "You've gained a 'Split'! Hold [LMB] on a card to split it.",
        "stack_created": "Cards can stack! Use the [SCROLL] while hovering over a stack to cycle through them.",
        "buff_gained": "You've stored a buff! Click the button or press TAB to open your inventory.",
        "use_buff": "This is your buff inventory. To use a buff, hold [LMB] on it :)",
        "pre_boss_warning": "heads up! next turn is a boss >:D",
        "boss_hover_tip": "Hover over the boss's name to learn their gimmick. You must reduce their HP to zero!",
        "post_boss_info": "now you have learned all the basics of fortiori! defeat the 5th boss to enter endless mode :D",
        "finished": "this is fortori! I dont have any deep lore shit to say, just have fun and lmk if you need anything more added into it :)"
    }
}

def extract_game_data():
    """Extracts buff, debuff, boss, story, and epiclogue data from Python files."""
    data = {'buff': {}, 'debuff': {}, 'boss': {}, 'play_styles': {}, 'challenges': {}, 'story': {}, 'epilogue': {}}
    
    # Extract Buffs
    try:
        import buffs
        for k, v in buffs.BUFF_DATA.items():
            data['buff'][f"{k}.name"] = v.get('name', k)
            data['buff'][f"{k}.desc"] = v.get('description', '')
    except Exception as e: print(f"Error extracting buffs: {e}")

    # Extract Debuffs
    try:
        import debuff
        for k, v in debuff.DEBUFF_DATA.items():
            data['debuff'][f"{k}.name"] = v.get('name', k)
            data['debuff'][f"{k}.desc"] = v.get('description', '')
    except Exception as e: print(f"Error extracting debuffs: {e}")

    # Extract Bosses
    try:
        import bosses
        for k, v in bosses.BOSS_DATA.items():
            data['boss'][f"{k}.name"] = v.get('name', k)
            data['boss'][f"{k}.desc"] = v.get('description', '')
    except Exception as e: print(f"Error extracting bosses: {e}")

    # Extract Play Styles & Challenges
    try:
        import options
        for k, v in options.PLAY_STYLE_DATA.items():
            data['play_styles'][f"{k}_desc"] = v.get('description', '')
        for k, v in options.CHALLENGES_DATA.items():
            data['challenges'][f"{k}.name"] = v.get('name', k)
            data['challenges'][f"{k}.desc"] = v.get('description', '')
    except Exception as e: print(f"Error extracting options: {e}")

    # Extract Story
    try:
        import dating_sim
        for k, v in dating_sim.STORY_DATA.items():
            if 'text' in v:
                data['story'][f"{k}.text"] = v['text']
            if 'choices' in v:
                # We store choices as a list of strings for simplicity in JSON
                data['story'][f"{k}.choices"] = [c['text'] for c in v['choices']]
        
        for k, v in dating_sim.EPILOGUE_DATA.items():
            for i, line in enumerate(v):
                data['epilogue'][f"{k}.{i}"] = line
    except Exception as e: print(f"Error extracting story: {e}")

    return data

def translate_and_patch():
    # 1. Extract dynamic data
    extracted = extract_game_data()
    
    # 2. Update English first
    en_path = os.path.join(lang_dir, 'en.json')
    if os.path.exists(en_path):
        with open(en_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        # Patch static keys
        for cat, keys in KEYS_TO_ADD.items():
            if cat not in data: data[cat] = {}
            for k, v in keys.items():
                data[cat][k] = v
        
        # Patch dynamic keys
        for cat, keys in extracted.items():
            if cat not in data: data[cat] = {}
            for k, v in keys.items():
                data[cat][k] = v
                
        with open(en_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=4, ensure_ascii=False)
        print("Updated en.json")

    # 3. Update other languages
    for filename, target_lang in LANG_MAP.items():
        path = os.path.join(lang_dir, filename)
        if not os.path.exists(path): continue
        
        with open(path, 'r', encoding='utf-8') as f:
            data = json.load(f)
            
        print(f"Processing {filename}...")
        
        # Combine all categories
        all_categories = list(KEYS_TO_ADD.items()) + list(extracted.items())
        
        for category, keys in all_categories:
            if category not in data: data[category] = {}
            for key, en_text in keys.items():
                full_key = f"{category}.{key}"
                
                # Check for manual overrides first
                if target_lang in MANUAL_TRANSLATIONS and full_key in MANUAL_TRANSLATIONS[target_lang]:
                    data[category][key] = MANUAL_TRANSLATIONS[target_lang][full_key]
                    continue

                # Only translate if missing or if it's currently English
                if key not in data[category] or data[category][key] == en_text:
                    if not en_text: 
                        data[category][key] = ""
                        continue
                    
                    # Handle choices list
                    if isinstance(en_text, list):
                        translated_list = []
                        for item in en_text:
                            try:
                                t_item = GoogleTranslator(source='en', target=target_lang).translate(item)
                                translated_list.append(t_item)
                            except:
                                translated_list.append(item)
                        data[category][key] = translated_list
                        continue

                    # Basic tag handling
                    clean_text = en_text.replace('{count}', '').replace('{name}', '').replace('{theme}', '').replace('{op}', '').replace('{unlocked}', '').replace('{total}', '').replace('{threshold}', '').replace('{theme_text}', '').strip()
                    if not clean_text:
                         data[category][key] = en_text
                         continue
                         
                    try:
                        translated = GoogleTranslator(source='en', target=target_lang).translate(clean_text)
                        
                        # Re-insert tags
                        for tag in ['{count}', '{name}', '{theme}', '{op}', '{unlocked}', '{total}', '{threshold}', '{theme_text}']:
                            if tag in en_text and tag not in translated:
                                translated += f" {tag}"
                        
                        data[category][key] = translated
                        print(f"  Translated [{category}.{key}] -> {translated}")
                    except Exception as e:
                        print(f"  Failed to translate [{category}.{key}]: {e}")
                        data[category][key] = en_text
                        
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=4, ensure_ascii=False)

if __name__ == "__main__":
    translate_and_patch()
    print("Localization patching complete.")
