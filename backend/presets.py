"""Theme prompt templates plus a freeform prompt builder.

The builder only templates strings, so it costs nothing extra to use.
"""

THEME_PRESETS = {
    "fantasy_battle": "An epic orchestral battle theme with heroic brass fanfare, thundering percussion, and soaring strings, instrumental.",
    "dungeon_horror": "A dark ambient dungeon exploration theme with dissonant strings, sparse piano, and a tense atmosphere, instrumental.",
    "retro_platformer": "An upbeat 8-bit chiptune platformer theme with a playful square wave lead and arpeggios, instrumental.",
    "scifi_exploration": "A spacious synthwave sci-fi exploration theme with ambient pads and arpeggiated synth, curious and instrumental.",
    "peaceful_town": "A cozy acoustic folk town theme with warm strings and gentle woodwinds, relaxed and instrumental.",
}


def build_prompt(genre: str, instruments: list[str], mood: str | None = None) -> str:
    instruments_str = ", ".join(instruments)
    mood_str = f", {mood} mood" if mood else ""
    return f"A {genre} track featuring {instruments_str}{mood_str}, instrumental."