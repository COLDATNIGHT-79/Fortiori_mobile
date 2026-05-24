"""
Localization module for Fortiori.
Provides translation loading and lookup via t() function,
plus language-aware font path resolution.
"""
import json
import os
import sys

# --- Module State ---
_current_language = 'en'
_translations = {}
_fallback_translations = {}  # English fallback

SUPPORTED_LANGUAGES = ['en', 'ja', 'ru', 'de', 'fr', 'hi']

LANGUAGE_DISPLAY_NAMES = {
    'en': 'English',
    'ja': '日本語',
    'ru': 'Русский',
    'de': 'Deutsch',
    'fr': 'Français',
    'hi': 'हिन्दी',
}

# Font file mapping per language
# For English: alagard (pixel) / Lato (readable)
# For non-English: language-specific pixel font + Noto Sans readable
# Hindi has no pixel font, so both use NotoSansDevanagari
_FONT_FILES = {
    'en': {
        'pixel': 'alagard.ttf',
        'readable': 'Lato.ttf',
    },
    'ja': {
        'pixel': 'DotGothic16-Regular.ttf',
        'readable': 'NotoSansJP-Regular.ttf',
    },
    'ru': {
        'pixel': 'PressStart2P-Regular.ttf',
        'readable': 'NotoSans-Regular.ttf',
    },
    'de': {
        'pixel': 'PressStart2P-Regular.ttf',
        'readable': 'NotoSans-Regular.ttf',
    },
    'fr': {
        'pixel': 'PressStart2P-Regular.ttf',
        'readable': 'NotoSans-Regular.ttf',
    },
    'hi': {
        'pixel': 'NotoSansDevanagari-Regular.ttf',
        'readable': 'NotoSansDevanagari-Regular.ttf',
    },
}


def _get_lang_dir():
    """Get absolute path to the lang/ directory."""
    try:
        base = sys._MEIPASS
    except AttributeError:
        base = os.path.abspath(os.path.dirname(__file__))
    return os.path.join(base, 'lang')



def _load_json(lang_code):
    """Load a translation JSON file."""
    path = os.path.join(_get_lang_dir(), f'{lang_code}.json')
    try:
        with open(path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError) as e:
        print(f"⚠️ Could not load language file '{lang_code}.json': {e}")
        return {}


def _flatten_dict(d, parent_key='', sep='.'):
    """Flatten nested dict into dot-separated keys."""
    items = {}
    for k, v in d.items():
        new_key = f"{parent_key}{sep}{k}" if parent_key else k
        if isinstance(v, dict):
            items.update(_flatten_dict(v, new_key, sep))
        else:
            items[new_key] = v
    return items


def load_language(lang_code):
    """Load a language and its English fallback."""
    global _current_language, _translations, _fallback_translations
    
    if lang_code not in SUPPORTED_LANGUAGES:
        print(f"⚠️ Unsupported language '{lang_code}', falling back to English.")
        lang_code = 'en'
    
    _current_language = lang_code
    
    # Always load English as fallback
    if not _fallback_translations:
        raw_en = _load_json('en')
        _fallback_translations = _flatten_dict(raw_en)
    
    if lang_code == 'en':
        _translations = _fallback_translations
    else:
        raw = _load_json(lang_code)
        _translations = _flatten_dict(raw)
    
    try:
        import buffs, debuff, bosses, options
        for k in buffs.BUFF_DATA:
            buffs.BUFF_DATA[k]['name'] = _translations.get(f"buff.{k}.name") or _fallback_translations.get(f"buff.{k}.name", buffs.BUFF_DATA[k].get('name', k))
            buffs.BUFF_DATA[k]['description'] = _translations.get(f"buff.{k}.desc") or _fallback_translations.get(f"buff.{k}.desc", buffs.BUFF_DATA[k].get('description', ''))
        for k in debuff.DEBUFF_DATA:
            debuff.DEBUFF_DATA[k]['name'] = _translations.get(f"debuff.{k}.name") or _fallback_translations.get(f"debuff.{k}.name", debuff.DEBUFF_DATA[k].get('name', k))
            debuff.DEBUFF_DATA[k]['description'] = _translations.get(f"debuff.{k}.desc") or _fallback_translations.get(f"debuff.{k}.desc", debuff.DEBUFF_DATA[k].get('description', ''))
        for k in bosses.BOSS_DATA:
            bosses.BOSS_DATA[k]['name'] = _translations.get(f"boss.{k}.name") or _fallback_translations.get(f"boss.{k}.name", bosses.BOSS_DATA[k].get('name', k))
            bosses.BOSS_DATA[k]['description'] = _translations.get(f"boss.{k}.desc") or _fallback_translations.get(f"boss.{k}.desc", bosses.BOSS_DATA[k].get('description', ''))
            if 'gimmick' in bosses.BOSS_DATA[k]:
                bosses.BOSS_DATA[k]['gimmick'] = _translations.get(f"boss.{k}.gimmick") or _fallback_translations.get(f"boss.{k}.gimmick", '')
        
        for k in options.PLAY_STYLE_DATA:
            options.PLAY_STYLE_DATA[k]['description'] = _translations.get(f"play_styles.{k}_desc") or _fallback_translations.get(f"play_styles.{k}_desc", options.PLAY_STYLE_DATA[k].get('description', ''))

        for k in options.CHALLENGES_DATA:
            options.CHALLENGES_DATA[k]['name'] = _translations.get(f"challenges.{k}.name") or _fallback_translations.get(f"challenges.{k}.name", options.CHALLENGES_DATA[k].get('name', ''))
            options.CHALLENGES_DATA[k]['description'] = _translations.get(f"challenges.{k}.desc") or _fallback_translations.get(f"challenges.{k}.desc", options.CHALLENGES_DATA[k].get('description', ''))

        import dating_sim
        for k in dating_sim.STORY_DATA:
            if 'text' in dating_sim.STORY_DATA[k]:
                dating_sim.STORY_DATA[k]['text'] = _translations.get(f"story.{k}.text") or _fallback_translations.get(f"story.{k}.text", dating_sim.STORY_DATA[k]['text'])
            if 'choices' in dating_sim.STORY_DATA[k]:
                translated_choices = _translations.get(f"story.{k}.choices") or _fallback_translations.get(f"story.{k}.choices", [])
                for i, choice in enumerate(dating_sim.STORY_DATA[k]['choices']):
                    if translated_choices and i < len(translated_choices):
                        t_choice = translated_choices[i]
                        if isinstance(t_choice, dict):
                            dating_sim.STORY_DATA[k]['choices'][i]['text'] = t_choice.get('text', choice['text'])
                        else:
                            dating_sim.STORY_DATA[k]['choices'][i]['text'] = str(t_choice)
        
        for k in dating_sim.EPILOGUE_DATA:
            for i, line in enumerate(dating_sim.EPILOGUE_DATA[k]):
                dating_sim.EPILOGUE_DATA[k][i] = _translations.get(f"epilogue.{k}.{i}") or _fallback_translations.get(f"epilogue.{k}.{i}", line)
                
    except Exception as e:
        import traceback
        print("Failed to translate game data dicts:")
        traceback.print_exc()
        
    print(f"🌐 Language loaded: {LANGUAGE_DISPLAY_NAMES.get(lang_code, lang_code)} ({len(_translations)} strings)")


def t(key, **kwargs):
    """
    Get translated string for the given dot-separated key.
    Falls back to English, then to the key itself.
    Supports format kwargs: t("ui.score_label", score=100) 
    """
    text = _translations.get(key)
    if text is None:
        text = _fallback_translations.get(key)
    if text is None:
        return key  # Return the key itself as last resort
    
    if kwargs:
        try:
            text = text.format(**kwargs)
        except (KeyError, IndexError):
            pass  # If formatting fails, return unformatted text
    
    return text


def get_current_language():
    """Returns current language code."""
    return _current_language


def get_available_languages():
    """Returns list of supported language codes."""
    return list(SUPPORTED_LANGUAGES)


def get_font_paths():
    """
    Returns (pixel_font_filename, readable_font_filename) for the current language.
    For non-English, both return the same Noto Sans variant.
    """
    lang_fonts = _FONT_FILES.get(_current_language, _FONT_FILES['en'])
    return lang_fonts['pixel'], lang_fonts['readable']


def get_font_file_path(font_type='pixel'):
    """
    Returns the absolute path to a font file for the current language.
    font_type: 'pixel' or 'readable'
    For non-English languages, both return the same Noto Sans file.
    """
    lang_fonts = _FONT_FILES.get(_current_language, _FONT_FILES['en'])
    filename = lang_fonts.get(font_type, lang_fonts['pixel'])
    
    # Return just the filename (asset_manager will look in cache)
    return filename


def is_readability_available():
    """
    Returns True for all languages except Hindi (which only uses Noto Sans).
    """
    return _current_language != 'hi'
