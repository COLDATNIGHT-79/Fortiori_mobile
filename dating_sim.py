import pygame
import math
from localization import t as _t
import os
import json
import random
import config
import options
from asset_manager import assets
from sound_manager import sound_manager
from stats import player_stats
from background import SkyBackground

WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
GOLD = (255, 215, 0)
TEXT_BOX_BG = (20, 20, 30) # Opaque
CHOICE_BG = (40, 40, 60) # Opaque
CHOICE_HOVER = (70, 70, 110) # Opaque
CHOICE_BORDER = (255, 215, 0) # Gold Border

EMOTIONS = ['neutral', 'happy', 'angry', 'sad', 'surprised', 'love']

THEME_ORDER = ['Ancient', 'Royal', 'Synthwave', 'The Matrix', 'Frosty Heights', 'The Stage', 'Jungle', 'Flower Bed']
CORRECT_PATH = ['Ancient', 'Royal', 'Frosty Heights', 'Jungle', 'Flower Bed']

SCORE_THRESHOLDS = {
    'Ancient': 1000,
    'Royal': 1000,
    'Synthwave': 1000,
    'The Matrix': 1010,
    'Frosty Heights': 200000,
    'The Stage': 10000,
    'Jungle': 67000,
    'Flower Bed': 1000000,
}

PLAY_STYLE_MAP = {
    'Ancient': 'Ancient',
    'Royal': 'Royal',
    'Synthwave': 'Synth',
    'The Matrix': 'The Matrix',
    'Frosty Heights': 'Frosty Heights',
    'The Stage': 'The Stage',
    'Jungle': 'Jungle',
    'Flower Bed': 'Flower Bed',
}

EPILOGUE_DATA = {
    'ending_forever': [
        "Iori and you continued to play Fortiori every evening, side by side.",
        "She would laugh when you lose all your cards from one debuff, and you would laugh when she would crash the game.",
        "The cards are now a reminder of the best times of your life.",
        "And so you found someone, finally."
    ],
    'ending_matrix': [
        "Iori dissolved from flesh to copy.",
        "An idealistic image of a person, fictional.",
        "You keep a copy of her hoping to find a reversal one day,",
        "or maybe just some thing to have to talk to."
    ],
    'ending_stardom': [
        "Iori's first single topped every chart within a week.",
        "She dedicated the album to Reformed Gamer Dolly Maximus.",
        "She uses her fame money to gift you 64GBs of DDR6 5000MHz Ram.",
        "You two live happily ever after."
    ],
    'ending_dumped': [
        "bruh",
        "you have to be trying to get this ending",
        "because if not....",
        "XDXDXDXDXDXDXXDXDXDXDXD"
    ],
    'ending_ancient': [
        "The ancient ruins revealed a hidden chamber, just for the two of you.",
        "Iori deciphered the old carvings they told the story of two adventurers who chose each other.",
        "You built a life among the stones, playing cards by torchlight.",
        "The name-less fort. you renamed them after your love, Fort Iori."
    ],
    'ending_pepper_spray': [
        "You defended yourself against a hostile stranger who planned to drug and kidnap you.",
        "Investigation led Authorities to an underground organ trafficking ring.",
        "By not falling for woman, you saved thousands of lives.",
        "You become the face of Male Self Defense."
    ],
    'ending_secret': [
        "Iori finally told you the truth she wasn't just a random girl who liked cards.",
        "She was the daughter of the the guy who made Fortiori.",
        "She'd been searching for someone to co develop fortiori 2 with.",
        "Your understanding of the game impressed her.",
        "The headlines read: 'Fortiori 2: Innocent Blessing.'"
    ],
    'ending_chaotic': [
        "The monkey theft incident which is too hard for me to draw made you a friend.",
        "you two would start bonding over video games like fortiori and BRAZILIAN DRUG DEALER 5: DEMONS FROM HELL HAVE SET UP A BEURACRACY WITH UNITED NATIONS AND FILES A CLASS ACTION LAWSUIT AGAINST ME SO I ASK FOR A DUST FILTER FOR A HOOVER MAX EXTRACT PRESSURE PRO MODEL 60.",
        "Iori would sometimes act racist to the waiters of the cafes you guys would meet at, just to see your reaction.",
        "Or maybe she actually was.",
        "But you didn't care because you had a hot gf now."
    ],
}


STORY_DATA = {
    'start': {
        'speaker': 'Iori',
        'emotion': 'neutral',
        'text': "Hi sorry to bother you i saw you from across the cafe, are you playing the hit game fortiori on your laptop ?",
        'choices': [
            {'text': "yeah. What's it to you?", 'next': 'start_confident', 'affection': 2},
            {'text': "Oh, uhm h-m , yeah i just started playing it", 'next': 'start_humble', 'affection': 3},
            {'text': "*ignore*", 'next': 'start_suspicious', 'affection': 0},
        ]
    },

    'pepper_spray': {
        'speaker': 'Iori',
        'emotion': 'angry',
        'text': "DID YOU JUST-- MY EYES!! WHAT IS WRONG WITH YOU?! I was trying to be FRIENDLY!",
        'type': 'ending',
        'ending_id': 'ending_pepper_spray',
    },

    'start_confident': {
        'speaker': 'Iori',
        'emotion': 'surprised',
        'text': "Oh it is just that its such a niche game but i have so many theories about it i was looking to find someone i can discuss them with",
        'choices': [
            {'text': "How crazy , i was looking for some help too cuz how hard this game is.", 'next': 'intro_chemistry', 'affection': 2},
            {'text': "Go on.", 'next': 'intro_chemistry', 'affection': 0},
            {'text': "And why would a pretty girl like you talk to me?", 'next': 'intro_selfburn', 'affection': 5},
            {'text': "*Reach for pepper spray*", 'next': 'pepper_spray', 'affection': -99},
        ]
    },

    'start_humble': {
        'speaker': 'Iori',
        'emotion': 'happy',
        'text': "New? that's adorable Let me help you out, we should start out with going somewhere old!",
        'choices': [
            {'text': "o-ok", 'next': 'intro_chemistry', 'affection': 2},
            {'text': "oo-ok", 'next': 'intro_chemistry', 'affection': 3},
        ]
    },

    'start_suspicious': {
        'speaker': 'Iori',
        'emotion': 'angry',
        'text': "...weird I dont see any headphones on your head so your obviosly listneing to me, listen I need your help with something and only a fortiori player can do it.",
        'choices': [
            {'text': "what help, I am kinda busy so make it quick", 'next': 'intro_suspicious_warmup', 'affection': 1},
            {'text': "can you go away", 'next': 'intro_loner', 'affection': -1},
        ]
    },
    'intro_suspicious_warmup': {
        'speaker': 'Iori',
        'emotion': 'happy',
        'text': "The deal is if you play fortiori with me i will be very happy, please, i will take your silence as a yes.",
        'next': 'intro_chemistry',
    },
    'intro_loner': {
        'speaker': 'Iori',
        'emotion': 'sad',
        'text': "I was thinking we could have gone away on a little adventure, not every day i come across some one who shares the same interests as me.",
        'choices': [
            {'text': "Ok keep going.", 'next': 'intro_chemistry', 'affection': 1},
            {'text': "I said no. Leave me alone.", 'next': 'intro_loner_2', 'affection': -2},
            {'text': "*Reach for pepper spray*", 'next': 'pepper_spray', 'affection': -99},
        ]
    },
    'intro_loner_2': {
        'speaker': 'Iori',
        'emotion': 'neutral',
        'text': "*She stares at you silently for five seconds, then pulls out a copy of Monster Hunt : Universe Deluxe Edition* I will give you this if you go with me please",
        'next': 'intro_chemistry',
    },

    'intro_selfburn': {
        'speaker': 'Iori',
        'emotion': 'surprised',
        'text': "Pre- you think I- *blushes* , I want to talk to you because I can see how good people are from a distance. You have already passed on that now. ",
        'next': 'intro_chemistry',
    },

    'intro_chemistry': {
        'speaker': 'Iori',
        'emotion': 'happy',
        'text': "So here's the deal ,I know some AMAZING places around here. Ancient ruins, royal, Some high mountains... pick a spot and we'll see if you're as good as they say.",
        'choices': [
            {'text': "Ancient ruins? That sounds incredible!", 'next': 'ancient_date', 'affection': 3, 'theme': 'Ancient'},
            {'text': "Take me to the Royal!", 'next': 'royal_date', 'affection': 1, 'theme': 'Royal'},
            {'text': "Synthwave arcade? Say no more!", 'next': 'synth_date', 'affection': 0, 'theme': 'Synthwave'},
            {'text': "The Matrix simulation sounds... interesting.", 'next': 'matrix_date', 'affection': -1, 'theme': 'The Matrix', 'condition': 'not_visited_matrix'},
        ]
    },

    'ancient_date': {
        'speaker': 'Iori',
        'emotion': 'surprised',
        'text': "Oh wow... these ruins are breathtaking! Look at those carvings on the walls and they're thousands of years old! I can't believe people used to live here.",
        'next': 'ancient_date_2',
    },
    'ancient_date_2': {
        'speaker': 'Iori',
        'emotion': 'happy',
        'text': "Hey, check this out there's an old card altar! The engravings show two players having a duel. It's like they KNEW we'd come here. Ready to make history?",
        'choices': [
            {'text': "Spoiler Alert, the guy won.", 'next': 'ancient_date_3', 'affection': 1},
            {'text': "If you lose I will be asking for a favor", 'next': 'ancient_date_3', 'affection': 3},
            {'text': "ima be honest this place sucks", 'next': 'ancient_curse', 'affection': 0},
        ]
    },
    'ancient_curse': {
        'speaker': 'Iori',
        'emotion': 'neutral',
        'text': "True, also it was your idea, I am-",
        'next': 'ancient_date_3',
    },
    'ancient_date_3': {
        'speaker': 'Iori',
        'emotion': 'love',
        'text': "Wait... do you hear that? The wind through the ruins sounds almost like music. *She closes her eyes and smiles.* Okay, I'm way too into this. Let's play already!",
        'next': 'gameplay_ancient',
    },
    'gameplay_ancient': {
        'type': 'gameplay',
        'theme': 'Ancient',
        'win_node': 'ancient_win',
        'lose_node': 'ancient_lose',
    },
    'ancient_win': {
        'speaker': 'Iori',
        'emotion': 'love',
        'text': "Hey atleast now I know you know the basics of Fortiori.",
        'choices': [
            {'text': "Didn't knew this date would be tutorial for a game.", 'next': 'ancient_win_2', 'affection': 2},
            {'text': "There are alot of things I wish to know about you to.", 'next': 'ancient_win_2', 'affection': 3},
        ]
    },
    'ancient_win_2': {
        'speaker': 'Iori',
        'emotion': 'happy',
        'text': "*She's genuinely beaming.* You know what? Most people I meet just want to talk about themselves. You..ahh let's pick a premium spot next!",
        'next': 'check_ending',
    },
    'ancient_lose': {
        'speaker': 'Iori',
        'emotion': 'sad',
        'text': "Aw don't worry, I saw you misclick that- are you ok?",
        'choices': [
            {'text': "I lost on purpose to get the bad ending lololol", 'next': 'ancient_lose_2', 'affection': 0},
            {'text': "Just sad this might make you hate me", 'next': 'ancient_lose_2', 'affection': 1},
        ]
    },
    'ancient_lose_2': {
        'speaker': 'Iori',
        'emotion': 'happy',
        'text': "*She laughs.* nah, I don't hate you for that. Even I lost my first few games, where to next?",
        'next': 'check_ending',
    },

    'royal_date': {
        'speaker': 'Iori',
        'emotion': 'happy',
        'text': "It is named royal but it is just a mountain, strange right?",
        'next': 'royal_date_2',
    },
    'royal_date_2': {
        'speaker': 'Iori',
        'emotion': 'neutral',
        'text': "Apparently these place was supposed to have a castle but the developer found a mountain more calm for players first game but never bothered to change the name.",
        'choices': [
            {'text': "I thought the Calm i felt was you being around me, but that makes sense too", 'next': 'royal_date_3', 'affection': 3},
            {'text': "Apparently it is getting kinda boring, i want to play :(", 'next': 'royal_date_3', 'affection': 1},
            {'text': "Was he going to call the castle Fort Iori? ", 'next': 'royal_date_joke', 'affection': 2},
        ]
    },
    'royal_date_joke': {
        'speaker': 'Iori',
        'emotion': 'happy',
        'text': "*She snorts.* hahaha, I would like a fort on my name , if you ever inherit a ancient castle can you please name it that-",
        'next': 'royal_date_3',
    },
    'royal_date_3': {
        'speaker': 'Iori',
        'emotion': 'surprised',
        'text': "*Whispers* The music is picking pace, it is time to start playing, Do your best!",
        'next': 'gameplay_royal',
    },
    'gameplay_royal': {
        'type': 'gameplay',
        'theme': 'Royal',
        'win_node': 'royal_win',
        'lose_node': 'royal_lose',
    },
    'royal_win': {
        'speaker': 'Iori',
        'emotion': 'love',
        'text': "W- YOU WON!",
        'choices': [
            {'text': "We Won", 'next': 'royal_win_2', 'affection': 3},
            {'text': "*smile*", 'next': 'royal_win_2', 'affection': 1},
        ]
    },
    'royal_win_2': {
        'speaker': 'Iori',
        'emotion': 'happy',
        'text': "*She grabs your arm excitedly.* That felt… balanced. Like we were in sync. I heard there's a place high up in Frosty Heights where everything feels quiet and clear. Maybe clarity should be next?",
        'next': 'check_ending',
    },
    'royal_lose': {
        'speaker': 'Iori',
        'emotion': 'angry',
        'text': "WE WERE RIGHT THERE MAN.",
        'choices': [
            {'text': "That place had no wi-fi anyways.", 'next': 'royal_lose_2', 'affection': 1},
            {'text': "It's the fault of working under class.", 'next': 'royal_lose_2', 'affection': 2},
        ]
    },
    'royal_lose_2': {
        'speaker': 'Iori',
        'emotion': 'neutral',
        'text': "*She exhales.* You're right. Let's go somewhere less sucky",
        'next': 'check_ending',
    },

    'synth_date': {
        'speaker': 'Iori',
        'emotion': 'surprised',
        'text': "WHOA! Neon lights everywhere! Feel that bass? This place is like a retro dream! I didn't know you had taste.",
        'choices': [
            {'text': "I have excellent taste. Exhibit A: inviting you.", 'next': 'synth_date_2', 'affection': 3},
            {'text': "I just picked randomly, not gonna lie.", 'next': 'synth_date_honest', 'affection': 1},
        ]
    },
    'synth_date_honest': {
        'speaker': 'Iori',
        'emotion': 'happy',
        'text': "I like honest people.",
        'next': 'synth_date_2',
    },
    'synth_date_2': {
        'speaker': 'Iori',
        'emotion': 'happy',
        'text': "Ok bepop, game's starting, please maintain that swag!",
        'choices': [
            {'text': "*start doing a weird gesture*", 'next': 'synth_date_3', 'affection': 1},
            {'text': "Only if you cheer for me", 'next': 'synth_date_3', 'affection': 2},
        ]
    },
    'synth_date_3': {
        'speaker': 'Iori',
        'emotion': 'love',
        'text': "Huh I know this song! Something stupid like I Lo *She looks at you sideways.* ...Ahh the gameplay is starting!",
        'next': 'gameplay_synth',
    },
    'gameplay_synth': {
        'type': 'gameplay',
        'theme': 'Synthwave',
        'win_node': 'synth_win',
        'lose_node': 'synth_lose',
    },
    'synth_win': {
        'speaker': 'Iori',
        'emotion': 'happy',
        'text': "You really understood the game really fast huh",
        'choices': [
            {'text': "Just Following your lead!", 'next': 'synth_win_2', 'affection': 3},
            {'text': "sure I did", 'next': 'synth_win_2', 'affection': 1},
        ]
    },
    'synth_win_2': {
        'speaker': 'Iori',
        'emotion': 'love',
        'text': "*She looks away but you catch a smile.* ...you keep saying stuff like that. It's making it really hard to pretend I'm not having the time of my life.",
        'next': 'check_ending',
    },
    'synth_lose': {
        'speaker': 'Iori',
        'emotion': 'sad',
        'text': "WE WERE RIGHT THERE- oops this was meant for royal, where you wanna loose next loser.",
        'next': 'check_ending',
    },

    'matrix_date': {
        'speaker': 'Iori',
        'emotion': 'neutral',
        'text': "Everything is... green and digital. It's beautiful but eerie. Like being inside a dream. *She touches a wall code ripples outward.* Okay, that was COOL.",
        'choices': [
            {'text': "Beautiful AND eerie? Like you.", 'next': 'matrix_date_2', 'affection': 2},
            {'text': "This place gives me the creeps.", 'next': 'matrix_date_creepy', 'affection': -1},
        ]
    },
    'matrix_date_creepy': {
        'speaker': 'Iori',
        'emotion': 'neutral',
        'text': "Creepy? *She tilts her head.* I think it's fascinating. The code flows like water, like poetry....you don't see it, do you? That's okay. Just play the cards.",
        'next': 'matrix_date_3',
    },
    'matrix_date_2': {
        'speaker': 'Iori',
        'emotion': 'surprised',
        'text': "Did you just *She actually blushes.* Okay, SMOOTH. I'll give you that one. But can you back it up with cards? Let's find out.",
        'next': 'matrix_date_3',
    },
    'matrix_date_3': {
        'speaker': 'Iori',
        'emotion': 'surprised',
        'text': "Wait the code is forming into cards! This place is ALIVE. It wants to test us. *Her eyes widen.* I can almost read the patterns...",
        'next': 'gameplay_matrix',
    },
    'gameplay_matrix': {
        'type': 'gameplay',
        'theme': 'The Matrix',
        'win_node': 'matrix_win',
        'lose_node': 'matrix_lose',
    },
    'matrix_win': {
        'speaker': 'Iori',
        'emotion': 'surprised',
        'text': "You broke through the code! That was incredible... *She's staring at her hands.* I felt something. Like the simulation was reacting to US. Did you feel it too?",
        'choices': [
            {'text': "I felt something... but I think it was just you.", 'next': 'matrix_win_2', 'affection': 2},
            {'text': "Yeah, this place is connected to us somehow.", 'next': 'matrix_win_2', 'affection': 1},
        ]
    },
    'matrix_win_2': {
        'speaker': 'Iori',
        'emotion': 'neutral',
        'text': "...interesting. *She looks at you with an expression you can't quite read.* I want to come back here. But for now... where should we go next?",
        'next': 'check_ending',
    },
    'matrix_lose': {
        'speaker': 'Iori',
        'emotion': 'neutral',
        'text': "The simulation reset. I feel strange... like the code is whispering to me. *She looks distant for a moment.* Sorry. I just... let's move on.",
        'next': 'check_ending',
    },

    'frosty_date': {
        'speaker': 'Iori',
        'emotion': 'surprised',
        'text': "As much as i look hot this short skirt sucks at being warm *She shivers dramatically.* But okay... the view from this peak is worth hypothermia. Maybe.",
        'choices': [
            {'text': "*Offer your pants*", 'next': 'frosty_jacket', 'affection': 4},
            {'text': "It seems it is coldatnight here", 'next': 'frosty_tough', 'affection': 0},
        ]
    },
    'frosty_jacket': {
        'speaker': 'Iori',
        'emotion': 'love',
        'text': "*She tries your pants and hands them back at you* ...okay, that was really sweet but my things are thicker! ",
        'next': 'frosty_date_2',
    },
    'frosty_tough': {
        'speaker': 'Iori',
        'emotion': 'angry',
        'text': "coldatnight, oh only i you knew",
        'next': 'frosty_date_2',
    },
    'frosty_date_2': {
        'speaker': 'Iori',
        'emotion': 'love',
        'text': "Oh look a cozy cabin with a card table by the fireplace. Hot cocoa and cards? This is literally the most romantic thing that's ever happened to me. Don't spoil it by saying something stupid like-.",
        'next': 'gameplay_frosty',
    },
    'gameplay_frosty': {
        'type': 'gameplay',
        'theme': 'Frosty Heights',
        'win_node': 'frosty_win',
        'lose_node': 'frosty_lose',
    },
    'frosty_win': {
        'speaker': 'Iori',
        'emotion': 'love',
        'text': "You won by the warm firelight... *She's staring into the flames.* I could stay here forever. But part of me wants something wild next. Somewhere alive. The jungle maybe…?",
        'next': 'check_ending',
    },
    'frosty_lose': {
        'speaker': 'Iori',
        'emotion': 'sad',
        'text': "You lost... but the cocoa is warm and the fire is nice. *She leans against your shoulder.* ...don't move. I'm cold and you're warm and I'm not acknowledging this.",
        'next': 'check_ending',
    },

    'jungle_date': {
        'speaker': 'Iori',
        'emotion': 'happy',
        'text': "Listen to those birds! And the trees are ENORMOUS! Nature is wi-- oh. OH. Is that a monkey? It's staring at us!",
        'next': 'jungle_date_2',
    },
    'jungle_date_2': {
        'speaker': 'Iori',
        'emotion': 'surprised',
        'text': "There's a clearing with an ancient stone tablet... it's a card challenge of the wild! The monkey is watching. I think it wants to judge our performance.",
        'choices': [
            {'text': "I think he is staring at you like I am", 'next': 'jungle_date_3', 'affection': 2},
            {'text': "That is not a monkey that's a- never mind", 'next': 'jungle_monkey', 'affection': 1},
        ]
    },
    'jungle_monkey': {
        'speaker': 'Iori',
        'emotion': 'happy',
        'text': "*The man starts clapping.* Looks like a monkey to me, anyways",
        'next': 'jungle_date_3',
    },
    'jungle_date_3': {
        'speaker': 'Iori',
        'emotion': 'neutral',
        'text': "The jungle feels alive around us. Every rustle could be a mystery, every shadow an adventure. *She takes a deep breath.* I love this. Let's play!",
        'next': 'gameplay_jungle',
    },
    'gameplay_jungle': {
        'type': 'gameplay',
        'theme': 'Jungle',
        'win_node': 'jungle_win',
        'lose_node': 'jungle_lose',
    },
    'jungle_win': {
        'speaker': 'Iori',
        'emotion': 'happy',
        'text': "The jungle spirits approve! Even the monkey is doing a little dance! You were INCREDIBLE out there. After chaos like this… I kind of want something beautiful next. Somewhere peaceful. Like the Flower Bed gardens.",
        'next': 'check_ending',
    },
    'jungle_lose': {
        'speaker': 'Iori',
        'emotion': 'angry',
        'text': "A MONKEY STOLE YOUR CARDS MID-GAME! I want to be mad but I also can't stop laughing! Your face was *wheezing* oh my god, your FACE!",
        'next': 'check_ending',
    },

    'stage_date': {
        'speaker': 'Iori',
        'emotion': 'surprised',
        'text': "The spotlight! The curtains! *She gasps.* I always dreamed of performing on a stage like this!",
        'choices': [
            {'text': "It is kinda empty, you can try ig", 'next': 'stage_gotcha', 'affection': 2},
            {'text': "ok", 'next': 'stage_date_2', 'affection': 1},
        ]
    },
    'stage_gotcha': {
        'speaker': 'Iori',
        'emotion': 'happy',
        'text': "I oh, you act- wa- you know what, the show tonight is ours!",
        'next': 'stage_date_2',
    },
    'stage_date_2': {
        'speaker': 'Iori',
        'emotion': 'happy',
        'text': "The show tonight is a card performance! You play, I'll sing. We'll be the weirdest duo they've ever seen. And honestly? I think they'll LOVE it.",
        'next': 'gameplay_stage',
    },
    'gameplay_stage': {
        'type': 'gameplay',
        'theme': 'The Stage',
        'win_node': 'stage_win',
        'lose_node': 'stage_lose',
    },
    'stage_win': {
        'speaker': 'Iori',
        'emotion': 'love',
        'text': "STANDING OVATION! Your cards and my voice we're unstoppable! The crowd is SCREAMING! *She grabs both your hands.* Tell me you felt that too!",
        'choices': [
            {'text': "That was incredible. YOU were incredible.", 'next': 'stage_win_2', 'affection': 3},
            {'text': "Best performance of my life!", 'next': 'stage_win_2', 'affection': 2},
        ]
    },
    'stage_win_2': {
        'speaker': 'Iori',
        'emotion': 'love',
        'text': "*Her eyes are shining.* No one's ever... *She clears her throat.* Ahem. Good show. Very professional. I'm totally not about to cry. NEXT LOCATION!",
        'next': 'check_ending',
    },
    'stage_lose': {
        'speaker': 'Iori',
        'emotion': 'sad',
        'text': "you played so bad i forgot to song.",
        'choices': [
            {'text': "and  i couldn't play because you weren't singing!", 'next': 'stage_lose_2', 'affection': 3},
            {'text': "ok", 'next': 'stage_lose_2', 'affection': 1},
        ]
    },
    'stage_lose_2': {
        'speaker': 'Iori',
        'emotion': 'happy',
        'text': "*She smiles softly.* You really mean that, don't you? Okay, I'm good. Where to next?",
        'next': 'check_ending',
    },

    'matrix_deep': {
        'speaker': 'Iori',
        'emotion': 'neutral',
        'text': "Back in the code... *She's different here. Calmer. More focused.* I can hear the patterns more clearly now. They're beautiful, like music made of numbers.",
        'choices': [
            {'text': "You seem different here. More... yourself.", 'next': 'matrix_deep_self', 'affection': 1},
            {'text': "This place is changing you, Iori. I'm worried.", 'next': 'matrix_deep_worry', 'affection': 0},
        ]
    },
    'matrix_deep_self': {
        'speaker': 'Iori',
        'emotion': 'surprised',
        'text': "...you noticed that? *She looks surprised, then softens.* No one's ever said that before. Maybe you're right. Maybe this is where I belong.",
        'next': 'matrix_deep_2',
    },
    'matrix_deep_worry': {
        'speaker': 'Iori',
        'emotion': 'neutral',
        'text': "Changing? *She pauses.* Or maybe I'm finally becoming who I was meant to be. The code doesn't judge. It just... is. But I appreciate you caring.",
        'next': 'matrix_deep_2',
    },
    'matrix_deep_2': {
        'speaker': 'Iori',
        'emotion': 'surprised',
        'text': "The system is generating an advanced challenge. I can feel it pulling at us. One more game here. *She takes your hand.* Together?",
        'next': 'gameplay_matrix_deep',
    },
    'gameplay_matrix_deep': {
        'type': 'gameplay',
        'theme': 'The Matrix',
        'win_node': 'matrix_deep_win',
        'lose_node': 'matrix_deep_lose',
    },
    'matrix_deep_win': {
        'speaker': 'Iori',
        'emotion': 'neutral',
        'text': "You won... but I'm not sure I want to leave anymore. The code... it feels like home. *She looks at you.* Is it selfish to want both? You AND this?",
        'next': 'check_ending',
    },
    'matrix_deep_lose': {
        'speaker': 'Iori',
        'emotion': 'neutral',
        'text': "We're trapped deeper. I can feel the data wrapping around us like a blanket. *She's not scared. She's serene.* I think the code is trying to keep us safe.",
        'next': 'check_ending',
    },

    'between_dates_1': {
        'speaker': 'Iori',
        'emotion': 'neutral',
        'text': "*Walking back.* Hey, can I ask you something? ... Why did you agree to this? The dates, the adventures. Most people think I'm too much.",
        'choices': [
            {'text': "Because you're the most interesting person I've met.", 'next': 'between_sincere', 'affection': 3},
            {'text': "Honestly? I was bored and you were there.", 'next': 'between_honest', 'affection': -1},
            {'text': "Actually... who ARE you, really? You seem to know a lot about cards.", 'next': 'between_suspicious', 'affection': 0},
        ]
    },
    'between_sincere': {
        'speaker': 'Iori',
        'emotion': 'love',
        'text': "*She stops walking.* ...okay, you can't just SAY things like that. My heart is doing things. Abnormal things. Medically concerning things.",
        'next': 'pick_third',
    },
    'between_honest': {
        'speaker': 'Iori',
        'emotion': 'angry',
        'text': "You were BORED?! I *She takes a breath.* Okay. At least you're honest. But you stayed, right? So maybe I'm not THAT boring.",
        'choices': [
            {'text': "You're definitely not boring. That came out wrong.", 'next': 'between_recovery', 'affection': 2},
            {'text': "I mean, the card games are fun at least.", 'next': 'between_cold', 'affection': -1},
        ]
    },
    'between_recovery': {
        'speaker': 'Iori',
        'emotion': 'happy',
        'text': "*She elbows you playfully.* Nice save. I'll allow it. This time. Come on, one more adventure make it a good one.",
        'next': 'pick_third',
    },
    'between_cold': {
        'speaker': 'Iori',
        'emotion': 'sad',
        'text': "*She's quiet for a moment.* ...right. The card games. Sure. Let's just... pick the next place.",
        'next': 'pick_third',
    },
    'between_suspicious': {
        'speaker': 'Iori',
        'emotion': 'surprised',
        'text': "*She flinches.* What? I'm just a girl who likes cards! What's with the interrogation? *She's definitely hiding something.* ...let's just pick the next spot. Please?",
        'next': 'pick_third',
    },

    'pick_third': {
        'speaker': 'Iori',
        'emotion': 'happy',
        'text': "Last stop! Make this one count, okay? I want to remember this day forever. ...too dramatic? I don't care. Pick!",
        'choices': [
            {'text': "The Flower Bed gardens!", 'next': 'flower_date', 'affection': 3, 'theme': 'Flower Bed'},
            {'text': "Deep jungle expedition!", 'next': 'jungle_final', 'affection': 1, 'theme': 'Jungle'},
            {'text': "One more show at The Stage!", 'next': 'stage_final', 'affection': 0, 'theme': 'The Stage'},
            {'text': "The deepest layer of The Matrix.", 'next': 'matrix_final', 'affection': -3, 'theme': 'The Matrix'},
        ]
    },

    'flower_date': {
        'speaker': 'Iori',
        'emotion': 'love',
        'text': "Oh my... *She goes completely silent for five seconds.* Fields of flowers. Roses, lilies, sunflowers, cherry blossoms... this is... this is paradise.",
        'next': 'flower_date_2',
    },
    'flower_date_2': {
        'speaker': 'Iori',
        'emotion': 'love',
        'text': "*She picks a flower and tucks it behind her ear.* There's a beautiful garden table under the cherry blossom tree. One last game... and then I have something to tell you.",
        'choices': [
            {'text': "I'll win this one for us. For everything.", 'next': 'flower_date_3', 'affection': 3},
            {'text': "Win or lose, this has been the best day of my life.", 'next': 'flower_date_3', 'affection': 4},
            {'text': "What do you want to tell me?", 'next': 'flower_tease', 'affection': 2},
        ]
    },
    'flower_tease': {
        'speaker': 'Iori',
        'emotion': 'happy',
        'text': "*She puts a finger to your lips.* After. Cards first. Confessions later. That's how it works. ...probably. I've never done this before.",
        'next': 'flower_date_3',
    },
    'flower_date_3': {
        'speaker': 'Iori',
        'emotion': 'love',
        'text': "Cherry blossoms are falling on the cards. It's like something out of a movie. *She looks at you with warm eyes.* Let's make this one count.",
        'next': 'gameplay_flower',
    },
    'gameplay_flower': {
        'type': 'gameplay',
        'theme': 'Flower Bed',
        'win_node': 'flower_win',
        'lose_node': 'flower_lose',
    },
    'flower_win': {
        'speaker': 'Iori',
        'emotion': 'love',
        'text': "That was beautiful... just like today. Just like you. *She takes a hand.* I never want this to end. Tell me it doesn't have to end.",
        'next': 'check_ending',
    },
    'flower_lose': {
        'speaker': 'Iori',
        'emotion': 'happy',
        'text': "You lost... but the petals are still falling, and I'm still here. *She smiles.* Winning isn't everything. Being here with you... that's everything.",
        'next': 'check_ending',
    },

    'jungle_final': {
        'speaker': 'Iori',
        'emotion': 'happy',
        'text': "The deep jungle! Where even GPS fears to tread! *She pushes through vines.* The monkey from before is back. I think he FOLLOWED us!",
        'next': 'jungle_final_2',
    },
    'jungle_final_2': {
        'speaker': 'Iori',
        'emotion': 'neutral',
        'text': "One last wild card game in the heart of the ancient jungle. The monkey is sitting on a rock like a tiny judge. *She laughs.* Give it everything!",
        'choices': [
            {'text': "For adventure! For us! For the monkey!", 'next': 'jungle_final_3', 'affection': 2},
            {'text': "Let's make this the game of a lifetime.", 'next': 'jungle_final_3', 'affection': 1},
        ]
    },
    'jungle_final_3': {
        'speaker': 'Iori',
        'emotion': 'happy',
        'text': "The whole jungle seems to be watching. Fireflies are gathering. Even the monkey looks serious. *She whispers.* This is it. Our moment.",
        'next': 'gameplay_jungle_final',
    },
    'gameplay_jungle_final': {
        'type': 'gameplay',
        'theme': 'Jungle',
        'win_node': 'jungle_final_win',
        'lose_node': 'jungle_final_lose',
    },
    'jungle_final_win': {
        'speaker': 'Iori',
        'emotion': 'happy',
        'text': "The jungle crowned us champions! The monkey gave you a tiny leaf crown! *She's tearing up from laughing.* This is the happiest disaster I've ever experienced.",
        'next': 'check_ending',
    },
    'jungle_final_lose': {
        'speaker': 'Iori',
        'emotion': 'sad',
        'text': "The monkey stole your cards again! And... my flower. That little thief! *She's trying not to laugh.* We got lost and robbed by a monkey. Together.",
        'next': 'check_ending',
    },

    'stage_final': {
        'speaker': 'Iori',
        'emotion': 'surprised',
        'text': "The grand finale! The biggest crowd yet! *Her hands are shaking.* There's a talent scout in the audience. This could change everything for me.",
        'next': 'stage_final_2',
    },
    'stage_final_2': {
        'speaker': 'Iori',
        'emotion': 'happy',
        'text': "If we nail this... I might get a record deal. But I'm not sure I want it if it means... *She looks at you.* Let's just play. One last time.",
        'choices': [
            {'text': "Let's give them a show they'll never forget!", 'next': 'stage_final_3', 'affection': 1},
            {'text': "I'm playing for you, not the crowd.", 'next': 'stage_final_3', 'affection': 3},
        ]
    },
    'stage_final_3': {
        'speaker': 'Iori',
        'emotion': 'love',
        'text': "*She squeezes your hand.* ...I know. That's what makes this so hard. Okay. Lights up. Cards out. Let's be legendary.",
        'next': 'gameplay_stage_final',
    },
    'gameplay_stage_final': {
        'type': 'gameplay',
        'theme': 'The Stage',
        'win_node': 'stage_final_win',
        'lose_node': 'stage_final_lose',
    },
    'stage_final_win': {
        'speaker': 'Iori',
        'emotion': 'love',
        'text': "A PERFECT SHOW! The scout is offering me a contract! A world tour! But... *Her voice cracks.* That means leaving. Leaving everything. Leaving you.",
        'next': 'check_ending',
    },
    'stage_final_lose': {
        'speaker': 'Iori',
        'emotion': 'sad',
        'text': "The show flopped. The scout walked out. *She's quiet for a long time.* Maybe it wasn't meant to be. The stardom, I mean. Not us. ...right?",
        'next': 'check_ending',
    },

    'matrix_final': {
        'speaker': 'Iori',
        'emotion': 'neutral',
        'text': "The deepest layer. The core of the simulation. *Code streams around her like auroras.* I can see everything. Every variable, every possibility. It's... magnificent.",
        'next': 'matrix_final_2',
    },
    'matrix_final_2': {
        'speaker': 'Iori',
        'emotion': 'neutral',
        'text': "One final challenge. If you win, we choose our own fate. If you lose... the code takes me. Forever. *She looks peaceful.* I'm okay with either outcome.",
        'choices': [
            {'text': "I won't let the code take you!", 'next': 'matrix_final_3', 'affection': 2},
            {'text': "Maybe the code knows best...", 'next': 'matrix_final_3', 'affection': -2},
        ]
    },
    'matrix_final_3': {
        'speaker': 'Iori',
        'emotion': 'surprised',
        'text': "*She meets your eyes one last time.* Whatever happens... thank you. For seeing me. For choosing to be here. Now... play.",
        'next': 'gameplay_matrix_final',
    },
    'gameplay_matrix_final': {
        'type': 'gameplay',
        'theme': 'The Matrix',
        'win_node': 'matrix_final_win',
        'lose_node': 'matrix_final_lose',
    },
    'matrix_final_win': {
        'speaker': 'Iori',
        'emotion': 'surprised',
        'text': "You broke the final barrier! Reality floods back in. *She gasps.* I can still hear the code, faintly. It's a part of me now. But so are you.",
        'next': 'check_ending',
    },
    'matrix_final_lose': {
        'speaker': 'Iori',
        'emotion': 'neutral',
        'text': "The code has spoken. *She's glowing, literally and data streams wrapped around her.* It's beautiful. I see my path now. All zeros and ones... and you.",
        'next': 'check_ending',
    },

    'ending_forever': {
        'speaker': 'Iori',
        'emotion': 'love',
        'text': "You know what? Forget the world. Forget everything except this. Let's play Fortiori together... forever and ever. You sheltered me, laughed with me, and never once tried to change me. Deal?",
        'type': 'ending',
        'ending_id': 'ending_forever',
    },
    'ending_matrix': {
        'speaker': 'Iori',
        'emotion': 'neutral',
        'text': "The code isn't a prison it's freedom. I can feel every possibility, every timeline. In all of them, I'm grateful we met. Goodbye... or maybe just a different kind of hello.",
        'type': 'ending',
        'ending_id': 'ending_matrix',
    },
    'ending_stardom': {
        'speaker': 'Iori',
        'emotion': 'sad',
        'text': "The record label called. World tour, sold-out shows, everything I dreamed of. But none of my dreams had someone like you in them before. I'll come back. I promise. Wait for me?",
        'type': 'ending',
        'ending_id': 'ending_stardom',
    },
    'ending_dumped': {
        'speaker': 'Iori',
        'emotion': 'angry',
        'text': "I tried. I REALLY tried. But you couldn't win, you were rude half the time, and you took me to the SAME PLACE twice. I deserve better. We're done. Lose my number.",
        'type': 'ending',
        'ending_id': 'ending_dumped',
    },
    'ending_ancient': {
        'speaker': 'Iori',
        'emotion': 'surprised',
        'text': "These ancient carvings... look! They show two adventurers who chose to stay together through every challenge. The ruins were telling our story this whole time. It was always us.",
        'type': 'ending',
        'ending_id': 'ending_ancient',
    },
    'ending_secret': {
        'speaker': 'Iori',
        'emotion': 'love',
        'text': "You figured it out, didn't you? I'm not just some random girl. My father was the Fortiori World Champion. I've been searching for someone worthy... someone like you. Will you play with me? For real this time?",
        'type': 'ending',
        'ending_id': 'ending_secret',
    },
    'ending_chaotic': {
        'speaker': 'Iori',
        'emotion': 'happy',
        'text': "This has been an absolute DISASTER and I loved every second of it! Monkey theft, boo-ing crowds, getting kicked out of the palace and through it ALL you were right there being ridiculous with me. Never change.",
        'type': 'ending',
        'ending_id': 'ending_chaotic',
    },

    'hub_node': {
        'speaker': 'Iori',
        'emotion': 'happy',
        'text': "Where to next?",
    },

    'check_ending': {
        'type': 'ending_check',
    },

    'ancient_revisit': {
        'speaker': 'Iori',
        'emotion': 'happy',
        'text': "Back to the ruins! It feels... familiar now. Less like history, more like our spot. Ready for another round among the stones?",
        'next': 'gameplay_ancient',
    },
    'royal_revisit': {
        'speaker': 'Iori',
        'emotion': 'neutral',
        'text': "Returning to the mountain. The air is still clear here. Let's see if the 'royal' luck is on our side this time.",
        'next': 'gameplay_royal',
    },
    'synth_revisit': {
        'speaker': 'Iori',
        'emotion': 'happy',
        'text': "The neon lights again! I never get tired of this vibe. Let's match the beat!",
        'next': 'gameplay_synth',
    },
    'frosty_revisit': {
        'speaker': 'Iori',
        'emotion': 'neutral',
        'text': "Back to the cold... brr! Good thing the cabin is still here. Cards by the fire, round two?",
        'next': 'gameplay_frosty',
    },
    'flower_revisit': {
        'speaker': 'Iori',
        'emotion': 'love',
        'text': "The garden... it's even more beautiful the second time. I could stay here forever.",
        'next': 'gameplay_flower',
    },
    'jungle_revisit': {
        'speaker': 'Iori',
        'emotion': 'surprised',
        'text': "The monkey is back! I think it recognizes us. Run or play? ...Play!",
        'next': 'gameplay_jungle',
    },
}

class DatingScene:
    def __init__(self, screen_w, screen_h):
        self.screen_w = screen_w
        self.screen_h = screen_h
        self.affection = 5
        self.themes_visited = []
        self.ending_notification = None
        self.ending_notification_timer = 0
        self.affection_popup = None
        self.affection_popup_timer = 0
        self.wins = 0
        self.losses = 0
        self.current_node_id = 'start'
        self.state = 'dialogue'

        self.char_images = {}
        self.ending_images = {}
        self.all_endings = ['ending_forever', 'ending_matrix', 'ending_stardom', 'ending_dumped',
                            'ending_ancient', 'ending_pepper_spray', 'ending_secret', 'ending_chaotic']
        try:
            from stats import player_stats as ps
            self.unlocked_endings = set(ps.unlocked_endings)
        except:
            self.unlocked_endings = set()
            
        self.selected_ending_id = None
        self.gallery_enlarged_id = None

        self.full_text = ""
        self.typewriter_text = ""
        self.typewriter_index = 0
        self.typewriter_speed = 100
        self.typewriter_timer = 0
        self.text_complete = False

        self.choice_rects = []
        self.hovered_choice = -1

        self.fade_alpha = 255
        self.fading_in = True
        self.fading_out = False
        self.next_node_after_fade = None

        self.gameplay_theme = None
        
        self.showcase_timer = 0
        self.showcase_ui_alpha = 255
        self.showcase_btn_alpha = 0
        self.showcase_phase = 'fade_ui'
        
        self.ui_particles = []
        self.time_offset = 0
        self.gameplay_win_node = None
        self.gameplay_lose_node = None
        self.transition_timer = 0
        self.transition_min_time = 1500

        self.final_fade_timer = 0
        self.final_fade_duration = 2000

        self.active = False
        self._card_game_snapshot = None
        
        self.background = SkyBackground(screen_w, screen_h, is_chill_mode=True, theme_name='Royal')
        self.background.set_state({
            'target_weather': 'clear',
            'night_intensity': 1.0
        })
        
        self._prev_theme_name = options.game_settings.get('active_theme', 'Royal')

        self.heart_particles = []
        self._heart_surf_cache = {}
        self.quit_confirm = False
        self._silhouette_cache = {}
        self._silhouette_cache_theme = None
        
        sound_manager.set_theme('Royal')
        self._load_assets()

    def _load_assets(self):
        emotions = ['neutral', 'happy', 'sad', 'angry', 'surprised', 'love']
        for em in emotions:
            img = assets.get_dating_image(f'char_{em}.png')
            if img.get_size() == (64, 64):
                img = assets.get_dating_image(f'girl_{em}.png')
            if img.get_size() != (64, 64):
                 self.char_images[em] = img

        if 'neutral' not in self.char_images:
            s = pygame.Surface((200, 400), pygame.SRCALPHA)
            s.fill((200, 150, 200, 255))
            self.char_images['neutral'] = s

        for eid in self.all_endings:
            img = assets.get_dating_image(f'{eid}.png')
            if img.get_size() != (64, 64):
                self.ending_images[eid] = img

    def reset(self):
        self.affection = 5
        self.themes_visited = []
        self.wins = 0
        self.losses = 0
        self.current_node_id = 'start'
        self.state = 'dialogue'
        self.selected_ending_id = None
        self.gallery_enlarged_id = None
        self.full_text = ""
        self.typewriter_text = ""
        self.typewriter_index = 0
        self.text_complete = False
        self.active = True
        self.choice_rects = []
        self.hovered_choice = -1
        self.fade_alpha = 255
        self.fading_in = True
        self.fading_out = False
        self.next_node_after_fade = None
        self.gameplay_theme = None
        self.transition_timer = 0
        self.final_fade_timer = 0
        self.quit_confirm = False
        self._card_game_snapshot = None
        self._silhouette_cache = {}
        self._silhouette_cache_theme = None
        self.ending_notification = None
        self.ending_notification_timer = 0
        self.affection_popup = None
        self.affection_popup_timer = 0
        self.showcase_timer = 0
        self.showcase_ui_alpha = 255
        self.showcase_btn_alpha = 0
        self.showcase_phase = 'fade_ui'
        self.ui_particles = []
        self.time_offset = 0

        sound_manager.set_theme('Royal')
        self._start_node('start')

    def save_dating_state(self, card_game_state=None):
        data = {
            'current_node_id': self.current_node_id,
            'affection': self.affection,
            'themes_visited': self.themes_visited,
            'wins': self.wins,
            'losses': self.losses,
            'unlocked_endings': list(self.unlocked_endings),
        }
        if card_game_state:
            data['card_game_snapshot'] = card_game_state
        try:
            with open('dating_save.json', 'w') as f:
                json.dump(data, f)
            return True
        except:
            return False

    def delete_dating_save(self):
        for f in ['dating_save.json', 'dating_run.json']:
            try:
                if os.path.exists(f):
                    os.remove(f)
            except:
                pass

    def _init_menu_buttons(self):
        # FIX: Check if save state has changed to rebuild the menu cache
        has_save = os.path.exists('dating_save.json')
        if hasattr(self, '_menu_buttons') and getattr(self, '_last_has_save', None) == has_save:
            return
        self._last_has_save = has_save

        try:
            font = assets.fonts.get('font')
        except:
            font = assets.fonts.get('small')

        nice_names = {
            'continue': _t('ui.continue') + ' Date',
            'start': 'New Date',
            'gallery': 'Ending Gallery',
            'back': _t('ui.main_menu')
        }

        button_keys = ['continue', 'start', 'gallery', 'back'] if has_save else ['start', 'gallery', 'back']
        
        padding = 40  
        gap = 25      
        btn_h = 55    
        
        button_widths = {}
        total_content_width = 0
        for key in button_keys:
            text_w = font.size(nice_names.get(key, key))[0]
            w = text_w + padding
            button_widths[key] = w
            total_content_width += w
            
        total_width_with_gaps = total_content_width + (gap * (len(button_keys) - 1))
        
        current_x = (self.screen_w - total_width_with_gaps) // 2
        y = int(self.screen_h * 0.6)

        self._menu_buttons = {}
        for key in button_keys:
            w = button_widths[key]
            self._menu_buttons[key] = pygame.Rect(current_x, y, w, btn_h)
            current_x += w + gap

        self._menu_hover = None
        self._gallery_open = False
        self._gallery_scroll = 0

    def load_dating_state(self):
        try:
            with open('dating_save.json', 'r') as f:
                data = json.load(f)
            self.current_node_id = data.get('current_node_id', 'start')
            self.affection = data.get('affection', 5)
            self.themes_visited = data.get('themes_visited', [])
            self.wins = data.get('wins', 0)
            self.losses = data.get('losses', 0)
            self.unlocked_endings = set(data.get('unlocked_endings', []))
            self._card_game_snapshot = data.get('card_game_snapshot', None)
            
            # FIX: Ensure state, fade transparency, and background theme are properly restored to prevent blank screens
            self.state = 'dialogue'
            self.fading_in = True
            self.fading_out = False
            self.fade_alpha = 255
            
            if self.themes_visited:
                self.background.change_theme(target_theme=self.themes_visited[-1])
            else:
                self.background.change_theme(target_theme='Royal')
            
            self._start_node(self.current_node_id)
            self.active = True
            return True
        except:
            return False
        
    def _start_node(self, node_id):
        self.current_node_id = node_id
        
        if node_id == 'hub_node':
            self.speaker_emotion = 'happy'
            self.state = 'dialogue'
            self.text_to_display = "Where to next?"
            self.choices = self._generate_dynamic_choices()
            self._init_choice_rects()
            
            self.full_text = self.text_to_display
            self.typewriter_text = ""
            self.typewriter_index = 0
            self.typewriter_timer = 0
            self.text_complete = False
            return

        if node_id == 'check_ending':
            ending = self._determine_ending()
            if ending:
                self._start_node(ending)
            else:
                self._start_node('hub_node')
            return

        node = STORY_DATA.get(node_id)
        if not node:
            return

        if node.get('theme'):
            self.themes_visited.append(node['theme'])

        self.speaker_emotion = node.get('emotion', 'neutral')
        self.text_to_display = node.get('text', "")
        self.choices = self._get_available_choices(node)
        self._init_choice_rects()

        new_theme = node.get('theme')
        if new_theme:
            self.background.change_theme(target_theme=new_theme)

        node_type = node.get('type', '')

        self.full_text = node.get('text', '')
        self.typewriter_text = ""
        self.typewriter_index = 0
        self.typewriter_timer = 0
        self.text_complete = False

        if node_type == 'ending_check':
            ending_id = self._determine_ending()
            if ending_id:
                self._start_node(ending_id)
            else:
                self._start_node('hub_node') 
            return

        if node_type == 'gameplay':
            self.state = 'gameplay_transition'
            self.gameplay_theme = node.get('theme', 'Royal')
            self.gameplay_win_node = node.get('win_node')
            self.gameplay_lose_node = node.get('lose_node')
            self.transition_timer = 0
            self.fading_in = True
            self.fading_out = False
            self.fade_alpha = 255  

            self._gameplay_config = {
                'mode': 'bossless',
                'play_style': PLAY_STYLE_MAP.get(node.get('theme', 'Royal'), 'Royal'),
                'win_node': node.get('win_node'),
                'lose_node': node.get('lose_node')
            }
            return

        if node_type == 'ending':
            self.state = 'ending'
            self.selected_ending_id = node.get('ending_id')
            try:
                from stats import player_stats as ps
                ps.unlock_ending(self.selected_ending_id)
            except:
                pass
            self.unlocked_endings.add(self.selected_ending_id)
            nice_names = {
                'ending_forever': _t("ui.ending_together", default='Together'),
                'ending_matrix': _t("ui.ending_image", default='Image'),
                'ending_stardom': _t("ui.ending_famous", default='Famous'),
                'ending_dumped': _t("ui.ending_lol", default='LOLOLOL'),
                'ending_ancient': _t("ui.ending_fort_iori", default='Fort Iori'),
                'ending_pepper_spray': _t("ui.ending_equality", default='Equality'),
                'ending_secret': _t("ui.ending_iam", default='I am'),
                'ending_chaotic': _t("ui.ending_chaos", default='Chaos'),
            }

            name = nice_names.get(self.selected_ending_id, self.selected_ending_id)
            count = len(self.unlocked_endings)
            total = len(self.all_endings)
            self.ending_notification = _t("ui.ending_unlocked", default='"{name}" unlocked!  {count}/{total} endings', name=name, count=count, total=total)
            self.ending_notification_timer = 4000
            self.choice_rects = []
            self.hovered_choice = -1
            return

    def _determine_ending(self):
        themes = self.themes_visited
        matrix_count = themes.count('The Matrix')
        stage_count = themes.count('The Stage')
        ancient_count = themes.count('Ancient')

 
        if self.affection <= 0 or self.losses >= 4:
            return 'ending_dumped'

        ALL_THEMES = ['Ancient', 'Royal', 'Synthwave', 'The Matrix',
                      'Frosty Heights', 'The Stage', 'Jungle', 'Flower Bed']
        theme_counts = {t: themes.count(t) for t in ALL_THEMES}
        
        if all(count == 1 for count in theme_counts.values()) and self.wins >= len(ALL_THEMES):
            return 'ending_secret'

        if matrix_count >= 2:
            return 'ending_matrix'
        if stage_count >= 2 and self.wins >= 2:
            return 'ending_stardom'
        if ancient_count >= 2 and self.wins >= 2 and self.affection >= 12:
            return 'ending_ancient' 

        # 4. Canon Ending ("Together") 
        # By checking if themes exactly equals CORRECT_PATH, it guarantees 
        # they started at Ancient, went in exact order, and visited exactly once.
        if themes == CORRECT_PATH and self.affection >= 15:
            return 'ending_forever'

        # 5. Chaotic Ending (6+ places, Jungle included, AT LEAST 1 loss and 1 win)
        if len(themes) >= 6 and 'Jungle' in themes and self.losses >= 1 and self.wins >= 1:
            return 'ending_chaotic'

        return None
    def select_choice(self, index):
        if not self.choices or index < 0 or index >= len(self.choices):
            return

        choice = self.choices[index]
        aff_change = choice.get('affection', 0)
        self.affection += aff_change
        if aff_change != 0:
            sign = '+' if aff_change > 0 else ''
            self.affection_popup = f'{sign}{aff_change} \u2764'
            self.affection_popup_timer = 1500

        if 'theme' in choice:
        
            self.background.change_theme(target_theme=choice['theme'])

        self._start_node(choice['next'])
        return None

    def handle_events(self, event, mouse_pos):
        if self.quit_confirm:
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                self.spawn_click_effect(*mouse_pos)
                box_w, box_h = 400, 200
                box_rect = pygame.Rect((self.screen_w - box_w)//2, (self.screen_h - box_h)//2, box_w, box_h)
                yes_rect = pygame.Rect(box_rect.x + 50, box_rect.bottom - 70, 120, 50)
                no_rect = pygame.Rect(box_rect.right - 170, box_rect.bottom - 70, 120, 50)
                if yes_rect.collidepoint(mouse_pos):
                    sound_manager.play_sfx('ui_click')
                    self.quit_confirm = False
                    self.save_dating_state()
                    return {'action': 'back_to_menu'}
                elif no_rect.collidepoint(mouse_pos):
                    sound_manager.play_sfx('ui_click')
                    self.quit_confirm = False
            return None

        if self.state == 'done':
            self.delete_dating_save()
            self.active = False
            return {'action': 'back_to_menu'}

        if self.fading_in or self.fading_out:
            return None

        if self.state == 'ending':
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                self.spawn_click_effect(*mouse_pos)
                if self.text_complete:
                    ending_data = EPILOGUE_DATA.get(self.selected_ending_id, [])
                    if ending_data:
                        self.state = 'epilogue'
                        self.epilogue_lines = ending_data
                        self.epilogue_index = 0
                        self.full_text = self.epilogue_lines[0]
                        self.typewriter_text = ""
                        self.typewriter_index = 0
                        self.typewriter_timer = 0
                        self.text_complete = False
                    else:
                        self.state = 'fade_out_final'
                        self.final_fade_timer = 0
                else:
                    self.typewriter_text = self.full_text
                    self.typewriter_index = len(self.full_text)
                    self.text_complete = True
            return None

        if self.state == 'ending_showcase':
            if self.showcase_phase == 'wait_click' and event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                self.spawn_click_effect(*mouse_pos)
                try:
                    font = assets.fonts.get('font')
                except:
                    font = assets.fonts.get('small')
                
                btn_text = font.render(_t("ui.click_to_exit", default="Click to exit"), True, WHITE) 
                btn_w = btn_text.get_width() + 40
                btn_h = btn_text.get_height() + 20
                btn_rect = pygame.Rect((self.screen_w - btn_w) // 2, self.screen_h - 80, btn_w, btn_h)

                if btn_rect.collidepoint(mouse_pos):
                    sound_manager.play_sfx('ui_click')
                    self.state = 'fade_out_final'
                    self.final_fade_timer = 0
            return None

        if self.state == 'epilogue':
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                self.spawn_click_effect(*mouse_pos)
                if not self.text_complete:
                    self.typewriter_text = self.full_text
                    self.typewriter_index = len(self.full_text)
                    self.text_complete = True
                else:
                    self.epilogue_index += 1
                    if self.epilogue_index < len(self.epilogue_lines):
                        self.full_text = self.epilogue_lines[self.epilogue_index]
                        self.typewriter_text = ""
                        self.typewriter_index = 0
                        self.typewriter_timer = 0
                        self.text_complete = False
                    else:
                        self.state = 'ending_showcase'
                        self.showcase_timer = 0
                        self.showcase_ui_alpha = 255
                        self.showcase_btn_alpha = 0
                        self.showcase_phase = 'fade_ui'
            return None

        if self.state == 'gameplay_transition':
            if self.transition_timer >= self.transition_min_time:
                if event.type == pygame.MOUSEBUTTONDOWN or (event.type == pygame.KEYDOWN):
                    if event.type == pygame.MOUSEBUTTONDOWN:
                        self.spawn_click_effect(*mouse_pos)
                    
                    sound_manager.play_sfx('ui_click') 
                    
                    base_threshold = SCORE_THRESHOLDS.get(self.gameplay_theme, 1000)
                    scaling_factor = max(1, 2 ** (len(set(self.themes_visited)) - 1))
                    threshold = base_threshold * scaling_factor

                    return {
                        'action': 'start_game',
                        'game_config': {
                            'theme': self.gameplay_theme,
                            'score_threshold': threshold,
                            'win_node': self.gameplay_win_node,
                            'lose_node': self.gameplay_lose_node,
                            'dating_mode': True,
                            'mode': 'bossless',
                            'play_style': PLAY_STYLE_MAP.get(self.gameplay_theme, 'Royal'),
                        }
                    }
            return None

        if self.state == 'dialogue':
            node = STORY_DATA.get(self.current_node_id)
            if not node:
                return None

            quit_btn_rect = pygame.Rect(20, 20, 50, 50)
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if quit_btn_rect.collidepoint(mouse_pos):
                    self.spawn_click_effect(*mouse_pos)
                    sound_manager.play_sfx('ui_click')
                    self.quit_confirm = True
                    return None

            if event.type == pygame.MOUSEMOTION:
                if self.text_complete and self.choices:
                    for i, rect in enumerate(self.choice_rects):
                        if rect.collidepoint(mouse_pos):
                            if self.hovered_choice != i:
                                sound_manager.play_sfx('ui_hover')
                            self.hovered_choice = i

            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                self.spawn_click_effect(*mouse_pos)
                if not self.text_complete:
                    self.typewriter_text = self.full_text
                    self.typewriter_index = len(self.full_text)
                    self.text_complete = True
                elif self.text_complete and self.choices:
                    for i, rect in enumerate(self.choice_rects):
                        if rect.collidepoint(mouse_pos):
                            sound_manager.play_sfx('ui_click')
                            self.select_choice(i)
                            return None
                elif 'next' in node and self.text_complete:
                    self._start_node(node['next'])
                    return None

        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.quit_confirm = True

        return None

    def _generate_dynamic_choices(self):
        ALL_THEMES = ['Ancient', 'Royal', 'Synthwave', 'The Matrix', 'Frosty Heights', 'The Stage', 'Jungle', 'Flower Bed']
        SPECIAL_REVISIT_THEMES = ['The Matrix', 'The Stage', 'Ancient']

        visited_counts = {t: self.themes_visited.count(t) for t in ALL_THEMES}
        unvisited = [t for t in ALL_THEMES if visited_counts[t] == 0]
        visited_special = [t for t in SPECIAL_REVISIT_THEMES if visited_counts[t] > 0]
        
        choices = []

        next_correct = None
        for t in CORRECT_PATH:
            if t not in self.themes_visited:
                next_correct = t
                break
        
        if next_correct:
            choices.append({
                'text': f"Follow the path: {next_correct}", 
                'next': self._get_start_node_id(next_correct),
                'theme': next_correct
            })
            if next_correct in unvisited:
                unvisited.remove(next_correct)

        slot1_theme = None
        if visited_special:
            slot1_theme = max(visited_special, key=lambda t: visited_counts[t]) 
        
        if slot1_theme:
            choices.append({
                'text': f"Return to {slot1_theme}...", 
                'next': self._get_revisit_node_id(slot1_theme),
                'theme': slot1_theme
            })
        else:
            if unvisited:
                t = unvisited.pop(random.randint(0, len(unvisited)-1))
                choices.append({
                    'text': f"Visit {t}!", 
                    'next': self._get_start_node_id(t),
                    'theme': t
                })

        while len(choices) < 4 and unvisited:
            t = unvisited.pop(random.randint(0, len(unvisited)-1))
            choices.append({
                'text': f"Explore {t}", 
                'next': self._get_start_node_id(t),
                'theme': t
            })

        if len(choices) < 4:
            picked = [c['theme'] for c in choices]
            remaining_special = [t for t in SPECIAL_REVISIT_THEMES if t not in picked]
            
            for t in remaining_special:
                if len(choices) >= 4: break
                choices.append({
                    'text': f"Go back to {t}", 
                    'next': self._get_revisit_node_id(t),
                    'theme': t
                })

        random.shuffle(choices)
        return choices

    def _get_start_node_id(self, theme):
        map_data = {
            'Ancient': 'ancient_date', 'Royal': 'royal_date', 'Synthwave': 'synth_date',
            'The Matrix': 'matrix_date', 'Frosty Heights': 'frosty_date', 'The Stage': 'stage_date',
            'Jungle': 'jungle_date', 'Flower Bed': 'flower_date'
        }
        return map_data.get(theme, 'start')

    def _get_revisit_node_id(self, theme):
        map_data = {
            'The Matrix': 'matrix_deep', 
            'The Stage': 'stage_final',   
            'Ancient': 'ancient_revisit', 
            'Royal': 'royal_revisit',
            'Synthwave': 'synth_revisit',
            'Frosty Heights': 'frosty_revisit',
            'Jungle': 'jungle_final', 
            'Flower Bed': 'flower_revisit'
        }
        return map_data.get(theme, 'hub_node')

    def report_game_result(self, won, score, win_node_id, lose_node_id):
        if won:
            self.wins += 1
            self._start_node(win_node_id)
        else:
            self.losses += 1
            self._start_node(lose_node_id)
        self.state = 'dialogue'
        self.active = True
        self.fading_in = True
        self.fading_out = False
        self.fade_alpha = 255

    def update(self, dt):
        dt = min(dt, 100) 
        if not self.active:
            return

        self.background.update(dt, 0, False, True, 0, 99, 0, False)

        if self.state == 'gameplay_transition':
            self.transition_timer += dt

        if self.state == 'ending_showcase':
            self.showcase_timer += dt
            if self.showcase_phase == 'fade_ui':
                self.showcase_ui_alpha = max(0, 255 - int(self.showcase_timer / 1000 * 255))
                if self.showcase_ui_alpha <= 0:
                    self.showcase_phase = 'delay'
                    self.showcase_timer = 0
            elif self.showcase_phase == 'delay':
                if self.showcase_timer >= 1000:
                    self.showcase_phase = 'show_btn'
                    self.showcase_timer = 0
            elif self.showcase_phase == 'show_btn':
                self.showcase_btn_alpha = min(255, int(self.showcase_timer / 500 * 255))
                if self.showcase_btn_alpha >= 255:
                    self.showcase_phase = 'wait_click'

        if self.state == 'fade_out_final':
            self.final_fade_timer += dt
            if self.final_fade_timer >= self.final_fade_duration:
                self.state = 'done'
                self.delete_dating_save()
                self.refresh_menu_buttons()

        if self.fading_in:
            self.fade_alpha = max(0, self.fade_alpha - dt * 0.4)
            if self.fade_alpha <= 0:
                self.fading_in = False
                self.fade_alpha = 0

        if self.fading_out:
            self.fade_alpha = min(255, self.fade_alpha + dt * 0.5)
            if self.fade_alpha >= 255:
                self.fading_out = False
                if self.next_node_after_fade:
                    self._start_node(self.next_node_after_fade)
                    self.next_node_after_fade = None

        if self.ending_notification_timer > 0:
            self.ending_notification_timer -= dt
            if self.ending_notification_timer <= 0:
                self.ending_notification = None

        if self.affection_popup_timer > 0:
            self.affection_popup_timer -= dt
            if self.affection_popup_timer <= 0:
                self.affection_popup = None

        if not self.text_complete and self.state in ('dialogue', 'ending', 'epilogue'):
            self.typewriter_timer += dt
            chars_to_add = int(self.typewriter_timer / self.typewriter_speed)
            if chars_to_add > 0:
                self.typewriter_timer -= chars_to_add * self.typewriter_speed
                end_idx = min(self.typewriter_index + chars_to_add, len(self.full_text))
                self.typewriter_text = self.full_text[:end_idx]
                self.typewriter_index = end_idx
                if self.typewriter_index >= len(self.full_text):
                    self.text_complete = True

    def update_menu(self, dt):
        self.background.update_for_menu(dt)

        if random.random() < 0.05:
            self.heart_particles.append({
                'x': random.randint(0, self.screen_w),
                'y': self.screen_h + 10,
                'speed': random.uniform(0.5, 1.5),
                'size': random.randint(10, 20),
                'color': (255, 100 + random.randint(0, 100), 100 + random.randint(0, 100))
            })

        for p in self.heart_particles[:]:
            p['y'] -= p['speed'] * dt * 0.1
            p['x'] += math.sin(p['y'] * 0.01) * 0.5
            if p['y'] < -20:
                self.heart_particles.remove(p)

        self.time_offset += dt
        mx, my = pygame.mouse.get_pos()
        if self.state != 'gameplay_transition':  
            if random.random() < 0.3:  
                self.ui_particles.append({
                    'x': mx, 'y': my,
                    'vx': random.uniform(-0.5, 0.5),
                    'vy': random.uniform(-1, -0.5),
                    'life': random.uniform(500, 1000),
                    'max_life': 1000,
                    'size': random.randint(3, 6),
                    'color': (255, 100 + random.randint(0, 50), 150 + random.randint(0, 50))
                })

        for p in self.ui_particles[:]:
            p['x'] += p['vx'] * dt * 0.1
            p['y'] += p['vy'] * dt * 0.1
            p['life'] -= dt
            if p['life'] <= 0:
                self.ui_particles.remove(p)

    def spawn_click_effect(self, x, y):
        for _ in range(10):
            self.ui_particles.append({
                'x': x, 'y': y,
                'vx': random.uniform(-3, 3),
                'vy': random.uniform(-3, 3),
                'life': random.uniform(400, 800),
                'max_life': 800,
                'size': random.randint(4, 8),
                'color': (255, random.randint(50, 150), random.randint(150, 255))
            })

    def draw(self, surface, dt):
        if not self.active:
            return

        self.update(dt)
        node = STORY_DATA.get(self.current_node_id)
        if not node:
            return

        self.background.draw(surface, 0)
        
        for p in self.ui_particles:
            alpha = int((p['life'] / p['max_life']) * 255)
            self._draw_heart(surface, p['x'], p['y'], p['size'], (*p['color'], alpha))

        if self.state == 'fade_out_final':
            fade_progress = min(1.0, self.final_fade_timer / self.final_fade_duration)
            fade_surf = pygame.Surface((self.screen_w, self.screen_h))
            fade_surf.fill(BLACK)
            fade_surf.set_alpha(int(255 * fade_progress))
            surface.blit(fade_surf, (0, 0))
            return

        if self.state == 'ending_showcase':
            ending_img = self.ending_images.get(self.selected_ending_id)
            if ending_img:
                scaled = pygame.transform.smoothscale(ending_img, (self.screen_w, self.screen_h))
                surface.blit(scaled, (0, 0))

            try:
                font = assets.fonts.get('font') or pygame.font.SysFont('Arial', 24)
            except:
                font = pygame.font.SysFont('Arial', 24)

            if self.showcase_phase in ('show_btn', 'wait_click'):
                btn_text = font.render(_t("ui.click_to_exit", default="Click to exit"), True, WHITE)
                btn_w = btn_text.get_width() + 40
                btn_h = btn_text.get_height() + 20
                btn_rect = pygame.Rect((self.screen_w - btn_w) // 2, self.screen_h - 80, btn_w, btn_h)

                btn_surf = pygame.Surface((btn_w, btn_h), pygame.SRCALPHA)
                btn_surf.fill((20, 20, 30, min(self.showcase_btn_alpha, 200)))
                pygame.draw.rect(btn_surf, (*GOLD, self.showcase_btn_alpha), btn_surf.get_rect(), 2, border_radius=8)
                surface.blit(btn_surf, btn_rect)

                btn_text.set_alpha(self.showcase_btn_alpha)
                txt_rect = btn_text.get_rect(center=btn_rect.center)
                surface.blit(btn_text, txt_rect)
            return

        if self.state == 'epilogue':
            ending_img = self.ending_images.get(self.selected_ending_id)
            if ending_img:
                scaled = pygame.transform.smoothscale(ending_img, (self.screen_w, self.screen_h))
                surface.blit(scaled, (0, 0))

            try:
                font = assets.fonts.get('font') or pygame.font.SysFont('Arial', 24)
            except:
                font = pygame.font.SysFont('Arial', 24)

            box_w = self.screen_w - 160
            box_h = 120
            box_x = 80
            box_y = self.screen_h - box_h - 60

            box_surf = pygame.Surface((box_w, box_h), pygame.SRCALPHA)
            box_surf.fill((10, 10, 20, 200))
            pygame.draw.rect(box_surf, GOLD, box_surf.get_rect(), 2, border_radius=10)
            surface.blit(box_surf, (box_x, box_y))

            words = self.typewriter_text.split(' ')
            lines = []
            current_line = ""
            max_text_w = box_w - 60
            for word in words:
                test = current_line + (" " if current_line else "") + word
                if font.size(test)[0] > max_text_w and current_line:
                    lines.append(current_line)
                    current_line = word
                else:
                    current_line = test
            if current_line:
                lines.append(current_line)

            line_h = font.get_height() + 4
            text_y = box_y + (box_h - len(lines) * line_h) // 2
            for i, line in enumerate(lines):
                txt = font.render(line, True, WHITE)
                txt_rect = txt.get_rect(center=(self.screen_w // 2, text_y + i * line_h + line_h // 2))
                surface.blit(txt, txt_rect)

            if self.text_complete:
                hint_font = assets.fonts.get('small') or pygame.font.SysFont('Arial', 16)
                pulse = int(abs(math.sin(pygame.time.get_ticks() * 0.004)) * 200 + 55)
                hint = hint_font.render(_t("ui.click_to_continue_ellipsis", default="Click to continue..."), True, (pulse, pulse, pulse))
                hint_rect = hint.get_rect(center=(self.screen_w // 2, box_y + box_h + 25))
                surface.blit(hint, hint_rect)

            if self.fade_alpha > 0:
                fade_surf = pygame.Surface((self.screen_w, self.screen_h), pygame.SRCALPHA)
                fade_surf.fill((0, 0, 0, int(self.fade_alpha)))
                surface.blit(fade_surf, (0, 0))
            return

        if self.state == 'ending' and self.selected_ending_id:
            ending_img = self.ending_images.get(self.selected_ending_id)
            if ending_img:
                scaled = pygame.transform.smoothscale(ending_img, (self.screen_w, self.screen_h))
                surface.blit(scaled, (0, 0))

            self._draw_text_box(surface, node, show_choices=False)

            try:
                font = assets.fonts.get('font') or pygame.font.SysFont('Arial', 24)
            except:
                font = pygame.font.SysFont('Arial', 24)

            if self.text_complete:
                pulse = int(abs(math.sin(pygame.time.get_ticks() * 0.004)) * 200 + 55)
                hint = font.render(_t("ui.click_to_continue_ellipsis", default="Click to continue..."), True, (pulse, pulse, pulse))
                hint_rect = hint.get_rect(center=(self.screen_w // 2, self.screen_h - 30))
                surface.blit(hint, hint_rect)

        elif self.state == 'gameplay_transition':
            try:
                font_large = assets.fonts.get('large') or pygame.font.SysFont('Arial', 48)
                font = assets.fonts.get('font') or pygame.font.SysFont('Arial', 24)
            except:
                font_large = pygame.font.SysFont('Arial', 48)
                font = pygame.font.SysFont('Arial', 24)

            theme_text = self.gameplay_theme
            base_threshold = SCORE_THRESHOLDS.get(self.gameplay_theme, 1000)
            scaling_factor = max(1, 2 ** (len(set(self.themes_visited)) - 1))
            threshold = base_threshold * scaling_factor

            title = font_large.render(_t("ui.time_to_play", default="Time to Play: {theme_text}", theme_text=theme_text), True, GOLD)
            title_rect = title.get_rect(center=(self.screen_w // 2, self.screen_h // 2 - 40))
            surface.blit(title, title_rect)

            sub = font.render(_t("ui.impress_iori", default="Score at least {threshold} to impress Iori!", threshold=f"{threshold:,}"), True, WHITE)
            sub_rect = sub.get_rect(center=(self.screen_w // 2, self.screen_h // 2 + 20))
            surface.blit(sub, sub_rect)

            if self.transition_timer >= self.transition_min_time:
                hint = font.render(_t("ui.click_to_start", default="Click or press any key to start!"), True, (200, 200, 200))
                hint_rect = hint.get_rect(center=(self.screen_w // 2, self.screen_h // 2 + 80))
                pulse = int(abs(math.sin(pygame.time.get_ticks() * 0.003)) * 255)
                hint.set_alpha(pulse)
                surface.blit(hint, hint_rect)

        else:
            emotion = node.get('emotion', 'neutral')
            char_img = self.char_images.get(emotion, self.char_images.get('neutral'))

            target_h = int(self.screen_h * 0.7)
            aspect = char_img.get_width() / char_img.get_height()
            target_w = int(target_h * aspect)
            scaled_char = pygame.transform.smoothscale(char_img, (target_w, target_h))

            char_x = self.screen_w // 2 - target_w // 2
            char_y = self.screen_h - target_h - 180
            surface.blit(scaled_char, (char_x, char_y))

            has_choices = bool(self.choices) and self.text_complete
            self._draw_text_box(surface, node, show_choices=has_choices)

        if self.state not in ('epilogue', 'fade_out_final'):
            self._draw_affection_bar(surface)

            quit_btn_rect = pygame.Rect(20, 20, 50, 50)
            mouse_pos = pygame.mouse.get_pos()
            is_hovered = quit_btn_rect.collidepoint(mouse_pos)
            
            arrow_color = (100, 150, 255) if is_hovered else (60, 100, 200)
            
            cx, cy = quit_btn_rect.centerx, quit_btn_rect.centery
            w, h = quit_btn_rect.width, quit_btn_rect.height
            
            tip = (cx - w * 0.2, cy)
            top = (cx + w * 0.1, cy - h * 0.3)
            bot = (cx + w * 0.1, cy + h * 0.3)
            pygame.draw.polygon(surface, arrow_color, [tip, top, bot])
            
            body_rect = pygame.Rect(cx + w * 0.1, cy - h * 0.12, w * 0.25, h * 0.24)
            pygame.draw.rect(surface, arrow_color, body_rect)
            
            if is_hovered:
                pygame.draw.rect(surface, (200, 200, 255), quit_btn_rect, 1, border_radius=5)

        self._draw_notifications(surface)

        if self.fade_alpha > 0:
            fade_surf = pygame.Surface((self.screen_w, self.screen_h), pygame.SRCALPHA)
            fade_surf.fill((0, 0, 0, int(self.fade_alpha)))
            surface.blit(fade_surf, (0, 0))

        if self.quit_confirm:
            overlay = pygame.Surface((self.screen_w, self.screen_h), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 200))
            surface.blit(overlay, (0, 0))

            box_w, box_h = 400, 200
            box_rect = pygame.Rect((self.screen_w - box_w)//2, (self.screen_h - box_h)//2, box_w, box_h)
            pygame.draw.rect(surface, (30, 30, 40), box_rect, border_radius=10)
            pygame.draw.rect(surface, WHITE, box_rect, 2, border_radius=10)

            try:
                font = assets.fonts.get('font') or pygame.font.SysFont('Arial', 24)
            except:
                font = pygame.font.SysFont('Arial', 24)

            txt = font.render(_t("ui.return_to_menu_q", default="Return to menu?"), True, WHITE)
            surface.blit(txt, txt.get_rect(center=(self.screen_w//2, box_rect.y + 50)))

            yes_rect = pygame.Rect(box_rect.x + 50, box_rect.bottom - 70, 120, 50)
            no_rect = pygame.Rect(box_rect.right - 170, box_rect.bottom - 70, 120, 50)

            pygame.draw.rect(surface, (50, 150, 50), yes_rect, border_radius=5)
            pygame.draw.rect(surface, (150, 50, 50), no_rect, border_radius=5)

            yes_txt = font.render(_t("ui.yes", default="Yes"), True, WHITE)
            no_txt = font.render(_t("ui.no", default="No"), True, WHITE)

            surface.blit(yes_txt, yes_txt.get_rect(center=yes_rect.center))
            surface.blit(no_txt, no_txt.get_rect(center=no_rect.center))

    def _draw_text_box(self, surface, node, show_choices=False):
        try:
            font = assets.fonts.get('font') or pygame.font.SysFont('Arial', 24)
            font_small = assets.fonts.get('small') or pygame.font.SysFont('Arial', 18)
            font_name = assets.fonts.get('font') or pygame.font.SysFont('Arial', 24)
        except:
            font = pygame.font.SysFont('Arial', 24)
            font_small = pygame.font.SysFont('Arial', 18)
            font_name = pygame.font.SysFont('Arial', 24)

        box_h = 180
        box_y = self.screen_h - box_h - 20
        box_x = 40
        box_w = self.screen_w - 80

        box_surf = pygame.Surface((box_w, box_h))
        box_surf.fill(TEXT_BOX_BG)
        pygame.draw.rect(box_surf, GOLD, box_surf.get_rect(), 2) 
        surface.blit(box_surf, (box_x, box_y))

        speaker = node.get('speaker', '')
        if speaker:
            name_text = _t(f"ui.{speaker.lower()}_name", default=speaker)
            name_surf = font_name.render(name_text, True, GOLD)
            name_bg = pygame.Surface((name_surf.get_width() + 20, name_surf.get_height() + 10))
            name_bg.fill((40, 40, 50)) 
            pygame.draw.rect(name_bg, GOLD, name_bg.get_rect(), 2)
            surface.blit(name_bg, (box_x + 15, box_y - name_bg.get_height() + 5))
            surface.blit(name_surf, (box_x + 25, box_y - name_bg.get_height() + 10))

        text_x = box_x + 20
        text_y = box_y + 20
        max_text_w = box_w - 40

        words = self.typewriter_text.split(' ')
        lines = []
        current_line = ""
        for word in words:
            test = current_line + (" " if current_line else "") + word
            test_w = font.size(test)[0]
            if test_w > max_text_w and current_line:
                lines.append(current_line)
                current_line = word
            else:
                current_line = test
        if current_line:
            lines.append(current_line)

        line_h = font.get_height() + 4
        for i, line in enumerate(lines[:5]):
            import menu
            txt = menu.get_cached_text_surf(line, font, WHITE)
            shadow = menu.get_cached_text_surf(line, font, (0, 0, 0))
            surface.blit(shadow, (text_x + 1, text_y + i * line_h + 1))
            surface.blit(txt, (text_x, text_y + i * line_h))

        if not self.text_complete:
            cursor_x = text_x
            if lines:
                cursor_x += font.size(lines[-1])[0]
            cursor_y = text_y + (len(lines) - 1) * line_h
            if int(pygame.time.get_ticks() / 400) % 2 == 0:
                pygame.draw.rect(surface, WHITE, (cursor_x + 2, cursor_y, 3, line_h))

        if self.text_complete and not show_choices and 'next' in node:
            arrow_pulse = abs(math.sin(pygame.time.get_ticks() * 0.005))
            arrow_color = (int(200 * arrow_pulse + 55), int(200 * arrow_pulse + 55), int(200 * arrow_pulse + 55))
            import localization
            hint_text = font_small.render(localization.t("ui.click_to_continue", default=" Click to continue"), True, arrow_color)
            hx = box_x + box_w - hint_text.get_width() - 30
            hy = box_y + box_h - 30
            surface.blit(hint_text, (hx + 12, hy))
            tri_cx = hx + 6
            tri_cy = hy + hint_text.get_height() // 2
            tri_size = 5
            pygame.draw.polygon(surface, arrow_color, [
                (tri_cx - tri_size, tri_cy - tri_size),
                (tri_cx + tri_size, tri_cy - tri_size),
                (tri_cx, tri_cy + tri_size)
            ])

        if show_choices and self.choices:
            choices = self.choices
            self.choice_rects = []
            choice_w = box_w - 60
            choice_h = 45
            choice_spacing = 8
            total_h = len(choices) * (choice_h + choice_spacing)
            start_y = box_y - total_h - 75

            for i, choice in enumerate(choices):
                bob_offset = math.sin(self.time_offset * 0.005 + i) * 3
                cy = start_y + i * (choice_h + choice_spacing)
                
                rect = pygame.Rect(box_x + 30, cy + bob_offset, choice_w, choice_h)
                self.choice_rects.append(rect)

                is_hovered = (i == self.hovered_choice)
                bg_color = CHOICE_HOVER if is_hovered else CHOICE_BG
                border_color = GOLD if is_hovered else CHOICE_BORDER

                draw_rect = rect.inflate(4, 4) if is_hovered else rect

                import menu
                choice_surf = pygame.Surface((draw_rect.width, draw_rect.height)) 
                choice_surf.fill((60, 60, 80) if is_hovered else (40, 40, 60))
                pygame.draw.rect(choice_surf, border_color, choice_surf.get_rect(), 2)
                surface.blit(choice_surf, draw_rect.topleft)

                choice_text = menu.get_cached_text_surf(choice['text'], font_small, WHITE if not is_hovered else GOLD)
                text_rect = choice_text.get_rect(midleft=(draw_rect.x + 20, draw_rect.centery))
                surface.blit(choice_text, text_rect)

                if is_hovered:
                    glow = pygame.Surface((draw_rect.width + 6, draw_rect.height + 6), pygame.SRCALPHA)
                    pygame.draw.rect(glow, (*GOLD, 40), glow.get_rect(), border_radius=8)
                    surface.blit(glow, (draw_rect.x - 3, draw_rect.y - 3))

    def _draw_silhouettes(self, surface, theme_name):
        if self._silhouette_cache_theme == theme_name and self._silhouette_cache.get('surf'):
            surface.blit(self._silhouette_cache['surf'], (0, 0))
            return

        theme = options.THEME_DATA.get(theme_name, options.THEME_DATA['Royal'])
        sil_params = theme.get('silhouette_params', {})
        if not sil_params:
            return

        sil_surf = pygame.Surface((self.screen_w, self.screen_h), pygame.SRCALPHA)
        layers = sil_params.get('layers', 3)
        base_color = sil_params.get('color', (0, 0, 0))

        def get_param(key, layer_idx, default):
            val = sil_params.get(key, default)
            if isinstance(val, list):
                return val[min(layer_idx, len(val) - 1)]
            return val

        for layer_i in range(layers):
            by_param = get_param('base_y', layer_i, 0.55 + (layer_i + 1) / layers * 0.15)
            base_y = int(self.screen_h * by_param)

            amp = get_param('amplitude', layer_i, 30)
            freq = get_param('frequency', layer_i, 0.01)
            spike = get_param('spikiness', layer_i, 0)

            alpha = int(40 + ((layer_i + 1) / layers) * 60)

            points = [(0, self.screen_h)]
            for x in range(0, self.screen_w + 1, 4):
                y_val = base_y + math.sin(x * freq + layer_i * 2.0) * amp
                if spike > 0:
                    y_val += math.sin(x * freq * 3 + layer_i) * spike * 8
                points.append((x, int(y_val)))
            points.append((self.screen_w, self.screen_h))

            color_with_alpha = (*base_color[:3], alpha)
            pygame.draw.polygon(sil_surf, color_with_alpha, points)

        self._silhouette_cache = {'surf': sil_surf}
        self._silhouette_cache_theme = theme_name
        surface.blit(sil_surf, (0, 0))

    def _draw_affection_bar(self, surface):
        bar_w = 180
        bar_h = 16
        heart_size = 8
        heart_margin = 6
        heart_x = self.screen_w - bar_w - 20 - heart_size * 2 - heart_margin
        bar_x = self.screen_w - bar_w - 20
        bar_y = 22

        bg = pygame.Surface((bar_w + 4, bar_h + 4), pygame.SRCALPHA)
        bg.fill((0, 0, 0, 150))
        surface.blit(bg, (bar_x - 2, bar_y - 2))

        pygame.draw.rect(surface, (60, 60, 80), (bar_x, bar_y, bar_w, bar_h), border_radius=3)

        fill_ratio = max(0, min(1, self.affection / 20.0))
        fill_w = int(bar_w * fill_ratio)

        if fill_ratio > 0.6:
            fill_color = (255, 100, 150)
        elif fill_ratio > 0.3:
            fill_color = (255, 200, 100)
        else:
            fill_color = (200, 60, 60)

        if fill_w > 0:
            pygame.draw.rect(surface, fill_color, (bar_x, bar_y, fill_w, bar_h), border_radius=3)

        pygame.draw.rect(surface, (180, 160, 100), (bar_x, bar_y, bar_w, bar_h), 2, border_radius=3)

        heart_y = bar_y + bar_h // 2
        hs = heart_size
        pulse = 1.0 + abs(math.sin(pygame.time.get_ticks() * 0.004)) * 0.15
        
        self._draw_heart(surface, heart_x + hs, heart_y, hs * pulse * 2, (255, 80, 120)) 

    def _draw_heart(self, surface, x, y, size, color):
        size_bucket = int(round(size / 2.0) * 2)
        if size_bucket < 2: size_bucket = 2
        
        cache_key = (size_bucket, color)
        
        if cache_key in self._heart_surf_cache:
            heart_surf = self._heart_surf_cache[cache_key]
        else:
            surf_size = int(size_bucket * 2.2) 
            heart_surf = pygame.Surface((surf_size, surf_size), pygame.SRCALPHA)
            
            cx, cy = surf_size // 2, surf_size // 2
            radius = size_bucket / 3.0
            offset_x = radius * 0.9
            offset_y = radius * 0.5
            
            c1 = (cx - offset_x, cy - offset_y)
            c2 = (cx + offset_x, cy - offset_y)
            tip = (cx, cy + size_bucket * 0.6)
            
            pygame.draw.circle(heart_surf, color, (int(c1[0]), int(c1[1])), int(radius))
            pygame.draw.circle(heart_surf, color, (int(c2[0]), int(c2[1])), int(radius))
            
            poly_points = [
                (c1[0] - radius * 0.9, c1[1] + radius*0.3),
                (c2[0] + radius * 0.9, c2[1] + radius*0.3),
                (tip[0], tip[1])
            ]
            pygame.draw.polygon(heart_surf, color, poly_points)
            
            self._heart_surf_cache[cache_key] = heart_surf
        
        dest_rect = heart_surf.get_rect(center=(x, y))
        surface.blit(heart_surf, dest_rect)

    def _get_available_choices(self, node):
        available = []
        for choice in node.get('choices', []):
            if choice.get('condition') == 'not_visited_matrix':
               if 'The Matrix' in self.themes_visited:
                   continue
               if options.game_settings.get('active_theme') == 'The Matrix':
                   continue
            available.append(choice)
        return available

    def _init_choice_rects(self):
        self.choice_rects = []
        if not self.choices:
            return

        choice_count = len(self.choices)
        btn_width = 800
        btn_height = 80
        spacing = 20
        total_height = choice_count * btn_height + (choice_count - 1) * spacing
        
        start_x = (self.screen_w - btn_width) // 2
        start_y = self.screen_h - total_height - 100 
        
        for i in range(choice_count):
            rect = pygame.Rect(start_x, start_y + i * (btn_height + spacing), btn_width, btn_height)
            self.choice_rects.append(rect)

    def _draw_notifications(self, surface):
        try:
            font = assets.fonts.get('font') or pygame.font.SysFont('Arial', 24)
            font_small = assets.fonts.get('small') or pygame.font.SysFont('Arial', 16)
        except:
            font = pygame.font.SysFont('Arial', 24)
            font_small = pygame.font.SysFont('Arial', 16)

        if self.ending_notification and self.ending_notification_timer > 0:
            alpha = min(255, int(self.ending_notification_timer / 500 * 255))
            alpha = min(alpha, 255)
            notif_surf = font.render(self.ending_notification, True, GOLD)
            notif_bg = pygame.Surface((notif_surf.get_width() + 40, notif_surf.get_height() + 20), pygame.SRCALPHA)
            notif_bg.fill((20, 20, 30, min(alpha, 220)))
            pygame.draw.rect(notif_bg, (*GOLD, min(alpha, 200)), notif_bg.get_rect(), 2, border_radius=8)
            bg_rect = notif_bg.get_rect(center=(self.screen_w // 2, 70))
            surface.blit(notif_bg, bg_rect)
            notif_rect = notif_surf.get_rect(center=bg_rect.center)
            notif_surf.set_alpha(alpha)
            surface.blit(notif_surf, notif_rect)

        if self.affection_popup and self.affection_popup_timer > 0:
            alpha = min(255, int(self.affection_popup_timer / 300 * 255))
            alpha = min(alpha, 255)
            y_offset = int((1500 - self.affection_popup_timer) / 1500 * 30)
            color = (100, 255, 150) if '\u2764' in self.affection_popup and '+' in self.affection_popup else (255, 100, 100)
            popup_surf = font_small.render(self.affection_popup, True, color)
            popup_surf.set_alpha(alpha)
            popup_rect = popup_surf.get_rect(center=(self.screen_w - 110, 55 - y_offset))
            surface.blit(popup_surf, popup_rect)

  
    def refresh_menu_buttons(self):
        if hasattr(self, '_menu_buttons'):
            del self._menu_buttons
        self._init_menu_buttons()

    def get_menu_choices(self):
        self._init_menu_buttons()
        return [type('Mock', (object,), {'rect': r, 'name': n}) for n, r in self._menu_buttons.items()]

    def handle_menu_events(self, event, mouse_pos):
        if not hasattr(self, '_gallery_open') or not hasattr(self, '_menu_buttons'):
            self._init_menu_buttons()

        if self._gallery_open:
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                self.spawn_click_effect(*mouse_pos)
                if self.gallery_enlarged_id:
                    back_rect = pygame.Rect(40, 40, 120, 50)
                    if back_rect.collidepoint(mouse_pos):
                        self.gallery_enlarged_id = None
                    return None

                all_endings = self.all_endings
                cols = 2
                thumb_w, thumb_h = 250, 170
                gap = 30
                grid_w = cols * thumb_w + (cols - 1) * gap
                start_x = (self.screen_w - grid_w) // 2
                start_y = 110
                label_gap = 30

                for i, eid in enumerate(all_endings):
                    row = i // cols
                    col = i % cols
                    tx = start_x + col * (thumb_w + gap)
                    
                    bob_offset = math.sin(self.time_offset * 0.005 + i) * 3
                    
                    ty = start_y + row * (thumb_h + label_gap + gap) - self._gallery_scroll + bob_offset
                    r = pygame.Rect(tx, ty, thumb_w, thumb_h)
                    if r.collidepoint(mouse_pos):
                        if eid in self.unlocked_endings:
                            self.gallery_enlarged_id = eid
                        return None

                back_rect = pygame.Rect(40, 40, 120, 50)
                if back_rect.collidepoint(mouse_pos):
                    self._gallery_open = False
                    self.gallery_enlarged_id = None

            if event.type == pygame.MOUSEWHEEL:
                self._gallery_scroll -= event.y * 30
                self._gallery_scroll = max(0, self._gallery_scroll)
            return None

        if event.type == pygame.MOUSEMOTION:
            self._menu_hover = None
            for name, rect in self._menu_buttons.items():
                if rect.collidepoint(mouse_pos):
                    self._menu_hover = name

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self.spawn_click_effect(*mouse_pos)
            if self._menu_hover == 'continue':
                if self.load_dating_state():
                    return {'action': 'resume_dating'}
            elif self._menu_hover == 'start':
                return {'action': 'start_dating'}
            elif self._menu_hover == 'gallery':
                self._gallery_open = True
            elif self._menu_hover == 'back':
                return {'action': 'back_to_menu'}
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            return {'action': 'back_to_menu'}

        return None

    def draw_menu(self, surface, dt):
        self._init_menu_buttons()
        self.background.update_for_menu(dt)
        self.background.draw(surface, 0)

        try:
            font = assets.fonts.get('large') or pygame.font.SysFont('Arial', 48)
            font_small = assets.fonts.get('font') or pygame.font.SysFont('Arial', 24)
        except:
            font = pygame.font.SysFont('Arial', 48)
            font_small = pygame.font.SysFont('Arial', 24)

        title = font.render(_t("ui.date_iori", default="Date Iori"), True, GOLD)
        title_rect = title.get_rect(center=(self.screen_w // 2, int(self.screen_h * 0.4)))
        shadow = font.render(_t("ui.date_iori", default="Date Iori"), True, (0, 0, 0))
        surface.blit(shadow, (title_rect.x + 2, title_rect.y + 2))
        surface.blit(title, title_rect)

        for p in self.heart_particles:
            hs = p.get('size', 10)
            self._draw_heart(surface, p['x'], p['y'], hs, p['color'])

        if self._gallery_open:
            self._draw_gallery(surface, font_small, font_small)
            return

        nice_names = {
            'continue': _t("ui.dating_continue", default='Continue Date'),
            'start': _t("ui.dating_new", default='New Date'),
            'gallery': _t("ui.dating_gallery", default='Gallery'),
            'back': _t("ui.back", default='Back'),
        }

        for i, (name, rect) in enumerate(self._menu_buttons.items()):
            is_hovered = (self._menu_hover == name)
            bg_color = CHOICE_HOVER if is_hovered else CHOICE_BG
            border_color = GOLD if is_hovered else CHOICE_BORDER

            bob_offset = math.sin(self.time_offset * 0.005 + i) * 3
            draw_rect = rect.move(0, bob_offset)

            if is_hovered:
                draw_rect = draw_rect.inflate(4, 4)

            btn_surf = pygame.Surface((draw_rect.width, draw_rect.height))
            btn_surf.fill(bg_color)
            pygame.draw.rect(btn_surf, border_color, btn_surf.get_rect(), 2)
            surface.blit(btn_surf, draw_rect.topleft)

            label = font_small.render(nice_names.get(name, name.title()), True, GOLD if is_hovered else WHITE)
            label_rect = label.get_rect(center=draw_rect.center)
            surface.blit(label, label_rect)

            if is_hovered:
                glow = pygame.Surface((draw_rect.width + 6, draw_rect.height + 6), pygame.SRCALPHA)
                pygame.draw.rect(glow, (*GOLD, 40), glow.get_rect(), border_radius=10)
                surface.blit(glow, (draw_rect.x - 3, draw_rect.y - 3))

    def _draw_gallery(self, surface, font, font_small):
        overlay = pygame.Surface((self.screen_w, self.screen_h), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        surface.blit(overlay, (0, 0))

        try:
            from stats import player_stats as ps
            self.unlocked_endings = set(ps.unlocked_endings)
        except:
            pass

        unlocked_count = len(self.unlocked_endings)
        total_count = len(self.all_endings)
        title = font.render(_t("ui.ending_gallery_count", default="Ending Gallery  {unlocked}/{total}", unlocked=unlocked_count, total=total_count), True, GOLD)
        title_rect = title.get_rect(center=(self.screen_w // 2, 60))
        surface.blit(title, title_rect)

        all_endings = self.all_endings
        nice_names = {
                'ending_forever': _t("ui.ending_together", default='Together'),
                'ending_matrix': _t("ui.ending_image", default='Image'),
                'ending_stardom': _t("ui.ending_famous", default='Famous'),
                'ending_dumped': _t("ui.ending_lol", default='LOLOLOL'),
                'ending_ancient': _t("ui.ending_fort_iori", default='Fort Iori'),
                'ending_pepper_spray': _t("ui.ending_equality", default='Equality'),
                'ending_secret': _t("ui.ending_iam", default='I am'),
                'ending_chaotic': _t("ui.ending_chaos", default='Chaos'),
            }

        cols = 2
        thumb_w, thumb_h = 250, 170
        gap = 30
        grid_w = cols * thumb_w + (cols - 1) * gap
        start_x = (self.screen_w - grid_w) // 2
        start_y = 110
        label_gap = 30

        for i, eid in enumerate(all_endings):
            row = i // cols
            col = i % cols
            tx = start_x + col * (thumb_w + gap)
            
            bob_offset = math.sin(self.time_offset * 0.005 + i) * 3
            ty = start_y + row * (thumb_h + label_gap + gap) - self._gallery_scroll + bob_offset

            unlocked = eid in self.unlocked_endings
            rect = pygame.Rect(tx, ty, thumb_w, thumb_h)
            
            mx, my = pygame.mouse.get_pos()
            is_hovered = rect.collidepoint(mx, my) and self._gallery_open
            
            draw_rect = rect.inflate(6, 6) if is_hovered else rect

            if unlocked:
                img = self.ending_images.get(eid)
                if img:
                    iw, ih = img.get_size()
                    scale = min(thumb_w / iw, thumb_h / ih)
                    nw, nh = int(iw * scale), int(ih * scale)
                    
                    scale_rect = pygame.Rect(0, 0, nw, nh)
                    scale_rect.center = draw_rect.center
                    
                    pygame.draw.rect(surface, (20, 20, 30), draw_rect, border_radius=8)
                    scaled = pygame.transform.smoothscale(img, (scale_rect.width, scale_rect.height)) 
                    surface.blit(scaled, scale_rect)
                else:
                    pygame.draw.rect(surface, (60, 40, 80), draw_rect, border_radius=8)
                pygame.draw.rect(surface, GOLD, draw_rect, 2, border_radius=8)

                name = nice_names.get(eid, eid)
                name_text = font_small.render(name, True, WHITE if not is_hovered else GOLD)
                name_rect = name_text.get_rect(center=(draw_rect.centerx, draw_rect.bottom + 15))
                surface.blit(name_text, name_rect)
            else:
                pygame.draw.rect(surface, (25, 25, 35), draw_rect, border_radius=8)
                pygame.draw.rect(surface, (60, 60, 70), draw_rect, 2, border_radius=8)

                lock_x = draw_rect.centerx
                lock_y = draw_rect.centery
                ls = 12
                pygame.draw.rect(surface, (80, 80, 90), (lock_x - ls, lock_y - ls // 2, ls * 2, int(ls * 1.5)), border_radius=3)
                pygame.draw.arc(surface, (80, 80, 90), (lock_x - ls // 2, lock_y - ls * 2, ls, ls), 0, math.pi, 3)

                locked_text = font_small.render("???", True, (70, 70, 80))
                locked_rect = locked_text.get_rect(center=(draw_rect.centerx, draw_rect.bottom + 15))
                surface.blit(locked_text, locked_rect)

        if self.gallery_enlarged_id:
            big_overlay = pygame.Surface((self.screen_w, self.screen_h), pygame.SRCALPHA)
            big_overlay.fill((0, 0, 0, 220))
            surface.blit(big_overlay, (0, 0))

            img = self.ending_images.get(self.gallery_enlarged_id)
            if img:
                iw, ih = img.get_size()
                scale = min((self.screen_w - 100) / iw, (self.screen_h - 150) / ih)
                nw, nh = int(iw * scale), int(ih * scale)
                scaled = pygame.transform.smoothscale(img, (nw, nh))
                img_rect = scaled.get_rect(center=(self.screen_w // 2, self.screen_h // 2 - 20))
                surface.blit(scaled, img_rect)
                pygame.draw.rect(surface, GOLD, img_rect, 3, border_radius=4)

            eid_name = nice_names.get(self.gallery_enlarged_id, self.gallery_enlarged_id)
            eid_text = font.render(eid_name, True, GOLD)
            eid_rect = eid_text.get_rect(center=(self.screen_w // 2, self.screen_h - 60))
            surface.blit(eid_text, eid_rect)

        back_rect = pygame.Rect(40, 40, 120, 50)
        pygame.draw.rect(surface, (20, 20, 30), back_rect, border_radius=8)
        pygame.draw.rect(surface, WHITE, back_rect, 2, border_radius=8)
        b_txt = font.render(_t("ui.back", default="Back"), True, WHITE)
        b_rect = b_txt.get_rect(center=back_rect.center)
        surface.blit(b_txt, b_rect)

        if not self.gallery_enlarged_id:
            hint = font_small.render(_t("ui.click_ending_to_enlarge", default="Click ending to enlarge"), True, (180, 180, 180))
            hint_rect = hint.get_rect(center=(self.screen_w // 2, self.screen_h - 40))
            surface.blit(hint, hint_rect)