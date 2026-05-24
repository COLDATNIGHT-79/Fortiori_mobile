import pygame
import options

# --- Global caches (auto-resized) ---
_cache = {}
_bloom_cache = {}

def clear_filter_cache():
    """Call when resolution changes or filter is toggled."""
    global _cache, _bloom_cache
    _cache.clear()
    _bloom_cache.clear()

def _get(size, alpha=True):
    key = (size, alpha)
    if key not in _cache:
        flags = pygame.SRCALPHA if alpha else 0
        _cache[key] = pygame.Surface(size, flags)
    return _cache[key]

def _get_bloom(size):
    if size not in _bloom_cache:
        _bloom_cache[size] = pygame.Surface(size, pygame.SRCALPHA)
    return _bloom_cache[size]

def apply_filter_optimized(surface, filter_name):
    """Final version — clean and simple filters."""
    if filter_name == 'none':
        return

    w, h = surface.get_size()

    # ==============================================================
    # 1. BLACK & WHITE — Perfect grayscale via 8-bit palette
    # ==============================================================
    if filter_name == 'black_and_white':
        bw = pygame.Surface((w, h), 0, 8)
        bw.set_palette([(i, i, i, 255) for i in range(256)])
        bw.blit(surface, (0, 0))        # auto-dithered conversion
        surface.blit(bw, (0, 0))        # back to RGB
        return

    # ==============================================================
    # 2. VIBRANT — Bright, colorful, punchy look
    # ==============================================================
    if filter_name == 'vibrant':
        # Perf tuning: reduce heavy operations resolution by this factor.
        # 1 = full-res (highest quality), 2 = half, 4 = quarter (fastest)
        downscale_factor = options.game_settings.get('filter_quality', 2)
        try:
            downscale_factor = max(1, int(downscale_factor))
        except Exception:
            downscale_factor = 2

        cache = _get((w, h), alpha=False)   # full-res cached copy (existing)
        temp = _get((w, h), alpha=True)     # full-res temp (existing)
        cache.blit(surface, (0, 0))         # save original into cache

        # If downscaling, process on a smaller surface and upscale result
        if downscale_factor > 1:
            sw = max(1, w // downscale_factor)
            sh = max(1, h // downscale_factor)

            # Small cached surfaces - reuses cache storage to avoid alloc spam
            small_cache = _get((sw, sh), alpha=False)
            small_temp = _get((sw, sh), alpha=True)

            # Create low-res copy
            pygame.transform.smoothscale(cache, (sw, sh), small_cache)

            # Grayscale the small copy
            # .copy() here is cheap because small_cache is small
            small_gray = pygame.transform.grayscale(small_cache.copy())

            # Extract color-only (small)
            small_temp.fill((0, 0, 0, 0))
            small_temp.blit(small_cache, (0, 0))
            small_temp.blit(small_gray, (0, 0), special_flags=pygame.BLEND_RGB_SUB)

            # Boost saturation on the small surface by additive blend
            # alpha chosen to emulate ~40% boost (tweakable)
            boost_small = _get((sw, sh))
            boost_small.fill((0, 0, 0))
            boost_small.blit(small_temp, (0, 0))
            boost_small.set_alpha(96)  # lower alpha on smaller surface to avoid clipping when upscaled

            # Upscale boost back to full res and composite
            boost_full = _get((w, h), alpha=True)
            pygame.transform.smoothscale(boost_small, (w, h), boost_full)
            surface.blit(boost_full, (0, 0), special_flags=pygame.BLEND_ADD)

            # Slight brightness lift (cheap): small add at full-res to avoid large ops
            bright = _get((w, h))
            bright.fill((18, 18, 18))  # ~7% brightness lift
            surface.blit(bright, (0, 0), special_flags=pygame.BLEND_ADD)

            return

        # Full-res fallback (downscale_factor == 1) - similar to original but reuses cached temps
        gray = pygame.transform.grayscale(cache.copy())
        temp.fill((0, 0, 0, 0))
        temp.blit(cache, (0, 0))
        temp.blit(gray, (0, 0), special_flags=pygame.BLEND_RGB_SUB)

        boost = _get((w, h))
        boost.blit(temp, (0, 0))
        boost.set_alpha(102)  # 40% blend as original
        surface.blit(boost, (0, 0), special_flags=pygame.BLEND_ADD)

        # slight brightness lift
        bright = _get((w, h))
        bright.fill((26, 26, 26))
        surface.blit(bright, (0, 0), special_flags=pygame.BLEND_ADD)

        return

    # ==============================================================
    # 3. VINTAGE — Warm sepia
    # ==============================================================
    if filter_name == 'vintage':
        cache = _get((w, h))
        cache.fill((255, 235, 180))
        surface.blit(cache, (0, 0), special_flags=pygame.BLEND_MULT)
        return