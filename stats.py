import json
import os
import traceback

import mobile_api

def get_achievement_status(ach_id): 
    return False

class achievement_manager:
    @staticmethod
    def is_ready(): 
        return True
    
    @staticmethod
    def unlock(ach_id):
        ach_str = ach_id.decode('utf-8') if isinstance(ach_id, bytes) else ach_id
        mobile_api.mobile_gpgs.unlock_achievement(ach_str)

try:
    import buffs as bf
except ImportError:
    bf = None

try:
    import bosses as bb
except ImportError:
    bb = None

try:
    import options
except ImportError:
    options = None

STATS_FILE = 'stats.json'

# --- EXISTING ACHIEVEMENT API NAMES ---
ACH_LAUNCH_GAME = b"ACH_LAUNCH_GAME"
ACH_FIRST_LOSS = b"ACH_FIRST_LOSS"
ACH_HUNDRED_CONSECUTIVE_LOSSES = b"ACH_HUNDRED_CONSECUTIVE_LOSSES"
ACH_FIRST_WIN = b"ACH_FIRST_WIN"
ACH_TEN_WINS = b"ACH_TEN_WINS"
ACH_HUNDRED_GAMES = b"ACH_HUNDRED_GAMES"
ACH_THOUSAND_GAMES = b"ACH_THOUSAND_GAMES"
ACH_ALL_TUTORIALS = b"ACH_ALL_TUTORIALS"
ACH_ALL_BUFFS = b"ACH_ALL_BUFFS"
ACH_ALL_BOSSES = b"ACH_ALL_BOSSES"
ACH_WALLPAPER = b"ACH_WALLPAPER"

# --- PONG ACHIEVEMENTS ---
ACH_PONG_5 = b"ACH_PONG_5"
ACH_PONG_10 = b"ACH_PONG_10"
ACH_PONG_15 = b"ACH_PONG_15"

# --- NEW CHALLENGE ACHIEVEMENTS ---
ACH_CHALLENGE_CORN_ROAD = b"ACH_CHALLENGE_CORN_ROAD"
ACH_CHALLENGE_DAY_STALKER = b"ACH_CHALLENGE_DAY_STALKER"
ACH_CHALLENGE_NIGHT_PROWLER = b"ACH_CHALLENGE_NIGHT_PROWLER"
ACH_CHALLENGE_WEED_PLANTS = b"ACH_CHALLENGE_WEED_PLANTS"
ACH_CHALLENGE_YOU_ARE_DONE = b"ACH_CHALLENGE_YOU_ARE_DONE"
ACH_CHALLENGE_PRESENTS_MODE = b"ACH_CHALLENGE_PRESENTS_MODE"

ACH_FULL_FORTIORI = b"ACH_FULL_FORTIORI"

# --- DATING ENDING ACHIEVEMENTS ---
ACH_ENDING_DUMPED = b"ACH_ENDING_DUMPED"
ACH_ENDING_PEPPER_SPRAY = b"ACH_ENDING_PEPPER_SPRAY"
ACH_ENDING_SECRET = b"ACH_ENDING_SECRET"
ACH_ALL_ENDINGS = b"ACH_ALL_ENDINGS"

# Mapping Challenge IDs (from options.py) to Steam Achievement IDs
CHALLENGE_ACHIEVEMENT_MAP = {
    'corn_road': ACH_CHALLENGE_CORN_ROAD,
    'day_stalker': ACH_CHALLENGE_DAY_STALKER,
    'night_prowler': ACH_CHALLENGE_NIGHT_PROWLER,
    'weed_plants': ACH_CHALLENGE_WEED_PLANTS,
    'you_are_done': ACH_CHALLENGE_YOU_ARE_DONE,
    'presents_mode': ACH_CHALLENGE_PRESENTS_MODE
}


SCORE_ACHIEVEMENTS = {
    8848: b"ACH_SCORE_EVEREST",
    384400: b"ACH_SCORE_MOON_DISTANCE",
    299792458: b"ACH_SCORE_SPEED_OF_LIGHT",
    100000000000: b"ACH_SCORE_MILKY_WAY_STARS",
    10**50: b"ACH_SCORE_ATOMS_EARTH",
    10**80: b"ACH_SCORE_ATOMS_UNIVERSE",
    10**99: b"ACH_SCORE_YOUR_MOM",
    10**100: b"ACH_SCORE_BOOKS_OF_BABEL",
}

class PlayerStats:
    def __init__(self):
        self.high_score = 0
        self.high_score_prefix = ""
        self.high_score_index = 0
        self.games_played = 0
        self.games_won = 0
        self.buffs_used = set()
        self.bosses_defeated = set()
        self.highest_cards_held = 0
        self.consecutive_losses = 0
        self.has_launched_before = False
        self.tutorial_completed_steps = set()
        self.pong_high_score = 0
        
        # --- THEME UNLOCK ATTRIBUTES ---
        self.unlocked_themes = {'Royal'}
        self.seen_unlocked_themes = {'Royal'}
        self.has_wallpaper_dlc_unlocked = False

        # --- NEW CHALLENGE TRACKING ---
        self.completed_challenges = set()
        
        # --- DATING SIM TRACKING ---
        self.unlocked_endings = set()
        
        self._first_launch_check_done = False
        self.load_stats()
        

    def load_stats(self):
        """Load player statistics from the JSON file."""
        if not os.path.exists(STATS_FILE):
            print("📄 No existing stats file found. Creating new stats.")
            self.update_theme_unlocks() 
            return
            
        try:
            with open(STATS_FILE, 'r') as f:
                stats_data = json.load(f)
                self.high_score = int(stats_data.get('high_score', 0))
                self.high_score_prefix = stats_data.get('high_score_prefix', "")
                self.high_score_index = int(stats_data.get('high_score_index', 0))
                self.games_played = stats_data.get('games_played', 0)
                self.games_won = stats_data.get('games_won', 0)
                self.highest_cards_held = stats_data.get('highest_cards_held', 0)
                self.consecutive_losses = stats_data.get('consecutive_losses', 0)
                self.has_launched_before = stats_data.get('has_launched_before', False)
                self.has_wallpaper_dlc_unlocked = stats_data.get('has_wallpaper_dlc_unlocked', False)
                self.buffs_used = set(stats_data.get('buffs_used', []))
                self.bosses_defeated = set(stats_data.get('bosses_defeated', []))
                self.tutorial_completed_steps = set(stats_data.get('tutorial_completed_steps', []))
                self.pong_high_score = int(stats_data.get('pong_high_score', 0))
                
                # --- LOAD THEME & CHALLENGE DATA ---
                self.unlocked_themes = set(stats_data.get('unlocked_themes', ['Royal']))
                self.seen_unlocked_themes = set(stats_data.get('seen_unlocked_themes', ['Royal']))
                self.completed_challenges = set(stats_data.get('completed_challenges', []))
                self.unlocked_endings = set(stats_data.get('unlocked_endings', []))
                # --- END ---

                print(f"📊 Loaded stats: {self.games_played} games played, {len(self.completed_challenges)} challenges completed.")
                self.update_theme_unlocks() 
        except (json.JSONDecodeError, TypeError, ValueError) as e:
            print(f"⚠️ Stats file is corrupted or invalid: {e}. Resetting to defaults.")
            self.update_theme_unlocks()


    def set_wallpaper_dlc_unlocked(self):
        """Permanently marks the wallpaper DLC as unlocked in the stats file."""
        if not self.has_wallpaper_dlc_unlocked:
            print("🎉 Permanently unlocking wallpaper DLC in stats file.")
            self.has_wallpaper_dlc_unlocked = True
            self.save_stats()
            
                 
    def save_stats(self):
        """Saves the current stats to the JSON file."""
        try:
            stats_to_save = {
                'high_score': str(self.high_score),
                'high_score_prefix': self.high_score_prefix,
                'high_score_index': self.high_score_index,
                'games_played': self.games_played,
                'games_won': self.games_won,
                'highest_cards_held': self.highest_cards_held,
                'consecutive_losses': self.consecutive_losses,
                'has_launched_before': self.has_launched_before,
                'buffs_used': list(self.buffs_used),
                'bosses_defeated': list(self.bosses_defeated),
                'tutorial_completed_steps': list(self.tutorial_completed_steps),
                'pong_high_score': self.pong_high_score,
                
                # --- SAVE THEME & CHALLENGE DATA ---
                'unlocked_themes': list(self.unlocked_themes),
                'seen_unlocked_themes': list(self.seen_unlocked_themes),
                'has_wallpaper_dlc_unlocked': self.has_wallpaper_dlc_unlocked,
                'completed_challenges': list(self.completed_challenges),
                'unlocked_endings': list(self.unlocked_endings),
                # --- END ---
            }
            with open(STATS_FILE, 'w') as f:
                json.dump(stats_to_save, f, indent=4)
            print("💾 Stats saved successfully.")
        except IOError as e:
            print(f"❌ Could not save stats to file: {e}")

    def check_and_unlock_challenge_achievements(self):
       
        if not achievement_manager.is_ready():
            print("-> ⏳ Steam not ready. Cannot sync challenge achievements.")
            return

        print("🔍 Checking challenge status for achievements...")

        # Loop through the map linking Challenge IDs to Steam IDs defined at the top of stats.py
        for challenge_id, steam_ach_id in CHALLENGE_ACHIEVEMENT_MAP.items():
            
            # Check if this challenge ID is in our set of completed challenges
            if challenge_id in self.completed_challenges:
                
                # Check if Steam already has it unlocked to avoid spamming the API
                if not get_achievement_status(steam_ach_id):
                    print(f"🏆 Unlocking achievement for completed challenge: {challenge_id}")
                    achievement_manager.unlock(steam_ach_id)
    def complete_challenge(self, challenge_id):
        """Marks a challenge as completed and triggers its unique achievement."""
        if challenge_id not in self.completed_challenges:
            print(f"🎉 Challenge '{challenge_id}' COMPLETED!")
            self.completed_challenges.add(challenge_id)
            self.save_stats()
            
            # Unlock the specific achievement
            ach_id = CHALLENGE_ACHIEVEMENT_MAP.get(challenge_id)
            if ach_id:
                if achievement_manager.is_ready():
                    print(f"🏆 Unlocking Achievement for {challenge_id}...")
                    achievement_manager.unlock(ach_id)
                else:
                    print(f"-> ⏳ Steam not ready. Achievement for {challenge_id} queued for next launch.")
        else:
            print(f"Challenge '{challenge_id}' was already completed.")

    def get_completed_challenges_count(self):
        """Tool to note how many challenges have been completed."""
        return len(self.completed_challenges)
    # --- END NEW METHODS ---

    def update_theme_unlocks(self):
        """Checks all theme unlock conditions and updates the unlocked_themes set."""
        initial_unlocks = len(self.unlocked_themes)

        buff_tutorial_steps = {'use_buff', 'buff_gained'}
        if any(step in self.tutorial_completed_steps for step in buff_tutorial_steps):
            self.unlocked_themes.add('Ancient')

        if len(self.bosses_defeated) >= 2:
            self.unlocked_themes.add('Jungle')

        if self.high_score >= 8848:
             self.unlocked_themes.add('Frosty Heights')

        if self.high_score >= 384400:
            self.unlocked_themes.add('Synth')

        if 'post_boss_info' in self.tutorial_completed_steps:
            self.unlocked_themes.add('Matrix')
            self.unlocked_themes.add('The Matrix')
            self.unlocked_themes.add('Flower Bed')
            
        if len(self.bosses_defeated) >= 2 and len(self.buffs_used) >= 11:
            self.unlocked_themes.add('The Stage')
            
        if self.games_won >= 1:
            self.unlocked_themes.add('Mix')

        if len(self.unlocked_themes) > initial_unlocks:
            print(f"🎉 New themes unlocked! Total: {len(self.unlocked_themes)}")
            self.save_stats() 

    def get_newly_unlocked_themes(self):
        return sorted(list(self.unlocked_themes - self.seen_unlocked_themes))

    def mark_themes_as_seen(self, themes_seen):
        self.seen_unlocked_themes.update(themes_seen)
        print(f"Acknowledged themes: {themes_seen}. Saving status.")
        self.save_stats()
    
    def unlock_all_themes(self):
        """Unlocks all available themes/play styles."""
        if options and hasattr(options, 'PLAY_STYLES'):
            print("🔓 ADMIN: Unlocking all themes via Konami code.")
            for style in options.PLAY_STYLES:
                self.unlocked_themes.add(style)
            self.save_stats()
            return True
        else:
            print("❌ ADMIN: Could not unlock themes, 'options' module or PLAY_STYLES not found.")
            return False

    def check_retroactive_achievements(self):
        
        if not achievement_manager.is_ready():
            print("-> ⏳ Steam not ready for retroactive achievement check.")
            return

        print("🔍 Checking for retroactive achievements that should be unlocked...")

        try:
            # First launch
            if self.has_launched_before and not get_achievement_status(ACH_LAUNCH_GAME):
                achievement_manager.unlock(ACH_LAUNCH_GAME)

            # First loss
            if self.games_played > 0 and (self.games_played - self.games_won) > 0 and not get_achievement_status(ACH_FIRST_LOSS):
                achievement_manager.unlock(ACH_FIRST_LOSS)

            # 100 Consecutive losses
            if self.consecutive_losses >= 100 and not get_achievement_status(ACH_HUNDRED_CONSECUTIVE_LOSSES):
                achievement_manager.unlock(ACH_HUNDRED_CONSECUTIVE_LOSSES)

            # First win
            if self.games_won > 0 and not get_achievement_status(ACH_FIRST_WIN):
                achievement_manager.unlock(ACH_FIRST_WIN)

            # Ten wins
            if self.games_won >= 10 and not get_achievement_status(ACH_TEN_WINS):
                achievement_manager.unlock(ACH_TEN_WINS)

            # Hundred games
            if self.games_played >= 100 and not get_achievement_status(ACH_HUNDRED_GAMES):
                achievement_manager.unlock(ACH_HUNDRED_GAMES)

            # Thousand games
            if self.games_played >= 1000 and not get_achievement_status(ACH_THOUSAND_GAMES):
                achievement_manager.unlock(ACH_THOUSAND_GAMES)

            # All tutorials
            if 'finished' in self.tutorial_completed_steps and not get_achievement_status(ACH_ALL_TUTORIALS):
                achievement_manager.unlock(ACH_ALL_TUTORIALS)

            # High score achievements
            for score, ach_name in SCORE_ACHIEVEMENTS.items():
                if self.high_score >= score and not get_achievement_status(ach_name):
                    achievement_manager.unlock(ach_name)

            # All buffs
            if bf and hasattr(bf, 'BUFF_DATA'):
                total_buffs = len(bf.BUFF_DATA)
                if len(self.buffs_used) >= total_buffs and not get_achievement_status(ACH_ALL_BUFFS):
                    achievement_manager.unlock(ACH_ALL_BUFFS)

            # All bosses
            if bb and hasattr(bb, 'BOSS_DATA'):
                total_bosses = len(bb.BOSS_DATA)
                if len(self.bosses_defeated) >= total_bosses and not get_achievement_status(ACH_ALL_BOSSES):
                    achievement_manager.unlock(ACH_ALL_BOSSES)
            
            if len(self.high_score_prefix) >= 8 and "FORTIORI" in self.high_score_prefix:
              if not get_achievement_status(ACH_FULL_FORTIORI):
                achievement_manager.unlock(ACH_FULL_FORTIORI)

            # --- CHECK DATE ENDING ACHIEVEMENTS ---
            if 'ending_dumped' in self.unlocked_endings and not get_achievement_status(ACH_ENDING_DUMPED):
                achievement_manager.unlock(ACH_ENDING_DUMPED)
            if 'ending_pepper_spray' in self.unlocked_endings and not get_achievement_status(ACH_ENDING_PEPPER_SPRAY):
                achievement_manager.unlock(ACH_ENDING_PEPPER_SPRAY)
            if 'ending_secret' in self.unlocked_endings and not get_achievement_status(ACH_ENDING_SECRET):
                achievement_manager.unlock(ACH_ENDING_SECRET)

            REQUIRED_ENDINGS = {
                'ending_forever', 'ending_matrix', 'ending_stardom', 'ending_dumped',
                'ending_ancient', 'ending_pepper_spray', 'ending_secret', 'ending_chaotic'
            }
            if REQUIRED_ENDINGS.issubset(self.unlocked_endings) and not get_achievement_status(ACH_ALL_ENDINGS):
                achievement_manager.unlock(ACH_ALL_ENDINGS)


            # --- CHECK RETROACTIVE CHALLENGES ---
            for challenge_id in self.completed_challenges:
                ach_id = CHALLENGE_ACHIEVEMENT_MAP.get(challenge_id)
                if ach_id and not get_achievement_status(ach_id):
                    print(f"🏆 RETROACTIVE: Challenge {challenge_id} achievement should be unlocked!")
                    achievement_manager.unlock(ach_id)

        except Exception as e:
            print(f"❌ Error during retroactive achievement check: {e}")
            traceback.print_exc()

    def check_and_grant_startup_achievements(self):
        if self._first_launch_check_done or not achievement_manager.is_ready():
            return
            
        print("🔍 Checking startup achievements now that Steam is ready...")
        self._first_launch_check_done = True
        
        if not self.has_launched_before:
            print("🎯 First time launch detected. Triggering achievement.")
            achievement_manager.unlock(ACH_LAUNCH_GAME)
            self.has_launched_before = True
            self.save_stats()
        else:
            print("👋 Welcome back! (not first launch)")
        
        self.check_retroactive_achievements()

    def grant_first_launch_achievement(self):
        """Legacy method."""
        if not self.has_launched_before:
            print("🎯 First time launch detected. Will trigger achievement when Steam is ready.")
        else:
            print("👋 Welcome back! (not first launch)")

    def get_bosses_defeated_once_display(self):
        if bb and hasattr(bb, 'BOSS_DATA'):
            return f"{len(self.bosses_defeated)}/{len(bb.BOSS_DATA)}"
        return "0/0"

    def get_buffs_used_display(self):
        if bf and hasattr(bf, 'BUFF_DATA'):
            return f"{len(self.buffs_used)}/{len(bf.BUFF_DATA)}"
        return "0/0"

    def get_win_rate(self):
        if self.games_played == 0:
            return 0.0
        return (self.games_won / self.games_played) * 100

    def get_stats_summary(self):
        return {
            'games_played': self.games_played,
            'games_won': self.games_won,
            'win_rate': self.get_win_rate(),
            'high_score': self.high_score,
            'formatted_high_score': f"{self.high_score_prefix}{self.high_score}",
            'consecutive_losses': self.consecutive_losses,
            'highest_cards_held': self.highest_cards_held,
            'buffs_used_count': len(self.buffs_used),
            'bosses_defeated_count': len(self.bosses_defeated),
            'tutorial_progress': len(self.tutorial_completed_steps),
            'has_launched_before': self.has_launched_before,
            'has_launched_before': self.has_launched_before,
            'completed_challenges_count': len(self.completed_challenges), # Added summary item
            'unlocked_endings_count': len(self.unlocked_endings)
        }

    def unlock_ending(self, ending_id):
        """Unlocks a dating sim ending."""
        if ending_id not in self.unlocked_endings:
            print(f"💖 Ending unlocked: {ending_id}")
            self.unlocked_endings.add(ending_id)
            self.save_stats()
            
            # Check for specific ending achievements
            if ending_id == 'ending_dumped':
                if achievement_manager.is_ready() and not get_achievement_status(ACH_ENDING_DUMPED):
                    achievement_manager.unlock(ACH_ENDING_DUMPED)
            elif ending_id == 'ending_pepper_spray':
                if achievement_manager.is_ready() and not get_achievement_status(ACH_ENDING_PEPPER_SPRAY):
                    achievement_manager.unlock(ACH_ENDING_PEPPER_SPRAY)
            elif ending_id == 'ending_secret':
                if achievement_manager.is_ready() and not get_achievement_status(ACH_ENDING_SECRET):
                    achievement_manager.unlock(ACH_ENDING_SECRET)
            
            # Check for ALL ENDINGS achievement
            REQUIRED_ENDINGS = {
                'ending_forever', 'ending_matrix', 'ending_stardom', 'ending_dumped',
                'ending_ancient', 'ending_pepper_spray', 'ending_secret', 'ending_chaotic'
            }
            if REQUIRED_ENDINGS.issubset(self.unlocked_endings):
                 if achievement_manager.is_ready() and not get_achievement_status(ACH_ALL_ENDINGS):
                    print("🏆 Unlocking Achievement: ALL ENDINGS COLLECTED!")
                    achievement_manager.unlock(ACH_ALL_ENDINGS)


    def add_completed_tutorial_step(self, step_id):
        if step_id not in self.tutorial_completed_steps:
            print(f"🎓 Tutorial step '{step_id}' completed! Saving progress.")
            self.tutorial_completed_steps.add(step_id)
            if step_id == 'post_boss_info':
                if achievement_manager.is_ready():
                    achievement_manager.unlock(ACH_ALL_TUTORIALS)
                else:
                    achievement_manager.unlock(ACH_ALL_TUTORIALS) 
            self.save_stats()

    def update_on_game_end(self, final_score, final_prefix, final_index, won_game, max_cards_in_run, buffs_used_in_run, bosses_defeated_in_run):
        print(f"🎮 Game ended: Score={final_prefix}{final_score}, Won={won_game}, Max Cards={max_cards_in_run}")
        
        old_high_score = self.high_score
        old_games_won = self.games_won
        old_games_played = self.games_played
        old_buffs_count = len(self.buffs_used)
        old_bosses_count = len(self.bosses_defeated)
        
        self.games_played += 1
        if won_game:
            self.games_won += 1
            self.consecutive_losses = 0
            print(f"🏆 Victory! Total wins: {self.games_won}")
        else:
            self.consecutive_losses += 1
            print(f"💀 Loss. Consecutive losses: {self.consecutive_losses}")

        is_new_high_score = False
        if len(final_prefix) > len(self.high_score_prefix):
            is_new_high_score = True
        elif len(final_prefix) == len(self.high_score_prefix) and final_score > self.high_score:
            is_new_high_score = True

        if is_new_high_score:
            print(f"🎯 New high score! {self.high_score_prefix}{self.high_score} -> {final_prefix}{final_score}")
            self.high_score = final_score
            self.high_score_prefix = final_prefix
            self.high_score_index = final_index
            
        self.highest_cards_held = max(self.highest_cards_held, max_cards_in_run)
        
        old_buff_count = len(self.buffs_used)
        old_boss_count = len(self.bosses_defeated)
        
        self.buffs_used.update(buffs_used_in_run)
        self.bosses_defeated.update(set(bosses_defeated_in_run))
        
        self._check_all_achievements(old_high_score, old_games_won, won_game, old_buffs_count, old_bosses_count, old_games_played)
        self.update_theme_unlocks()
        self.save_stats()

    
    def update_pong_score(self, final_score):
        old_pong_high_score = self.pong_high_score
        
        if final_score > self.pong_high_score:
            self.pong_high_score = final_score
            print(f"🏓 New Pong high score! {old_pong_high_score} -> {self.pong_high_score}")
            self.save_stats()

        if not achievement_manager.is_ready():
            print("-> ⏳ Steam not ready, Pong achievements will be queued.")

        if old_pong_high_score < 5 <= final_score:
            achievement_manager.unlock(ACH_PONG_5)
        if old_pong_high_score < 10 <= final_score:
            achievement_manager.unlock(ACH_PONG_10)
        if old_pong_high_score < 15 <= final_score:
            achievement_manager.unlock(ACH_PONG_15)

    def _check_all_achievements(self, old_high_score, old_games_won, won_game, old_buffs_count, old_bosses_count, old_games_played):
        print("🔍 Checking for achievement unlocks...")
        
        if not achievement_manager.is_ready():
            print("-> ⏳ Steam not ready, achievements will be queued.")

        if len(self.high_score_prefix) >= 8:
            # Optionally check if it specifically contains the full string
            if "FORTIORI" in self.high_score_prefix:
                achievement_manager.unlock(ACH_FULL_FORTIORI)

        if won_game:
            if old_games_won == 0: 
                achievement_manager.unlock(ACH_FIRST_WIN)
            if self.games_won == 10:
                achievement_manager.unlock(ACH_TEN_WINS)
        else:
            if old_games_played - self.games_won == 1 and old_games_played > old_games_won :
                achievement_manager.unlock(ACH_FIRST_LOSS)
            if self.consecutive_losses == 100:
                achievement_manager.unlock(ACH_HUNDRED_CONSECUTIVE_LOSSES)
        
        if self.games_played == 100:
            achievement_manager.unlock(ACH_HUNDRED_GAMES)
        if self.games_played == 1000:
            achievement_manager.unlock(ACH_THOUSAND_GAMES)

        if bf and hasattr(bf, 'BUFF_DATA'):
            total_buffs = len(bf.BUFF_DATA)
            if old_buffs_count < total_buffs <= len(self.buffs_used):
                achievement_manager.unlock(ACH_ALL_BUFFS)
        
        if bb and hasattr(bb, 'BOSS_DATA'):
            total_bosses = len(bb.BOSS_DATA)
            if old_bosses_count < total_bosses <= len(self.bosses_defeated):
                achievement_manager.unlock(ACH_ALL_BOSSES)

        if self.high_score > old_high_score:
            for score, ach_name in SCORE_ACHIEVEMENTS.items():
                if old_high_score < score <= self.high_score:
                    achievement_manager.unlock(ach_name)
        
        print("🔍 Achievement check complete.")

player_stats = PlayerStats()