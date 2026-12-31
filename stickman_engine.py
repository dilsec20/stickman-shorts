"""Programmatic 1080x1920 cinematic stickman Shorts renderer (narrated & visual-only modes)."""

from __future__ import annotations

import importlib
import math
import os
import shutil
import subprocess
import tempfile
import wave
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

WIDTH = 1080
HEIGHT = 1920
FPS = 30

THEMES: dict[str, dict[str, tuple[int, int, int]]] = {
    "dark_gold": {
        "bg_top": (12, 14, 20),
        "bg_bottom": (26, 23, 20),
        "glow": (255, 198, 72),
        "accent": (255, 210, 88),
        "stick": (248, 250, 255),
        "npc": (106, 114, 128),
        "ground": (24, 26, 34),
    },
    "storm_blue": {
        "bg_top": (10, 15, 26),
        "bg_bottom": (18, 26, 42),
        "glow": (96, 186, 255),
        "accent": (126, 214, 255),
        "stick": (246, 250, 255),
        "npc": (98, 108, 124),
        "ground": (20, 28, 42),
    },
    "ember_red": {
        "bg_top": (18, 11, 14),
        "bg_bottom": (32, 16, 18),
        "glow": (255, 92, 68),
        "accent": (255, 120, 82),
        "stick": (250, 246, 246),
        "npc": (104, 100, 110),
        "ground": (30, 18, 22),
    },
    "dawn_amber": {
        "bg_top": (16, 19, 32),
        "bg_bottom": (48, 32, 24),
        "glow": (255, 188, 96),
        "accent": (255, 216, 124),
        "stick": (252, 250, 246),
        "npc": (110, 114, 126),
        "ground": (32, 26, 24),
    },
    "midnight_indigo": {
        "bg_top": (11, 14, 34),
        "bg_bottom": (24, 22, 46),
        "glow": (132, 148, 255),
        "accent": (162, 178, 255),
        "stick": (246, 248, 255),
        "npc": (102, 108, 132),
        "ground": (22, 24, 42),
    },
    "rainy_slate": {
        "bg_top": (14, 18, 24),
        "bg_bottom": (28, 34, 42),
        "glow": (150, 182, 214),
        "accent": (212, 228, 244),
        "stick": (242, 246, 252),
        "npc": (94, 102, 114),
        "ground": (22, 26, 32),
    },
    "warm_classroom": {
        "bg_top": (22, 20, 18),
        "bg_bottom": (38, 34, 28),
        "glow": (245, 198, 118),
        "accent": (255, 214, 130),
        "stick": (250, 248, 244),
        "npc": (118, 114, 108),
        "ground": (34, 30, 26),
    },
    # Vibrant 3D-toon colorful palettes
    "studio_teal": {
        "bg_top": (20, 112, 122),
        "bg_bottom": (14, 72, 86),
        "glow": (255, 224, 102),
        "accent": (255, 212, 72),
        "stick": (255, 236, 214),
        "npc": (132, 178, 214),
        "ground": (196, 112, 48),
        "outfit": (245, 166, 35),
        "scarf": (16, 185, 129),
        "rug": (225, 92, 68),
    },
    "sunny_sky": {
        "bg_top": (54, 166, 236),
        "bg_bottom": (116, 206, 248),
        "glow": (255, 236, 130),
        "accent": (255, 214, 58),
        "stick": (255, 238, 218),
        "npc": (116, 152, 198),
        "ground": (52, 168, 86),
        "outfit": (249, 115, 22),
        "scarf": (59, 130, 246),
        "rug": (250, 204, 21),
    },
    "sunset_coral": {
        "bg_top": (114, 48, 136),
        "bg_bottom": (236, 112, 84),
        "glow": (255, 214, 118),
        "accent": (255, 224, 96),
        "stick": (255, 236, 216),
        "npc": (168, 146, 208),
        "ground": (162, 82, 54),
        "outfit": (236, 72, 153),
        "scarf": (34, 211, 238),
        "rug": (245, 158, 11),
    },
    "cyber_neon": {
        "bg_top": (20, 30, 78),
        "bg_bottom": (44, 26, 102),
        "glow": (56, 249, 255),
        "accent": (56, 249, 255),
        "stick": (248, 242, 230),
        "npc": (146, 164, 224),
        "ground": (40, 48, 102),
        "outfit": (168, 85, 247),
        "scarf": (34, 211, 238),
        "rug": (236, 72, 153),
    },
    "emerald_park": {
        "bg_top": (26, 128, 96),
        "bg_bottom": (18, 84, 70),
        "glow": (250, 224, 112),
        "accent": (255, 216, 74),
        "stick": (255, 238, 216),
        "npc": (128, 178, 158),
        "ground": (182, 116, 56),
        "outfit": (14, 165, 233),
        "scarf": (244, 63, 94),
        "rug": (245, 158, 11),
    },
}

COLORFUL_THEMES = {"studio_teal", "sunny_sky", "sunset_coral", "cyber_neon", "emerald_park"}

_NAMED_COLORS: dict[str, tuple[int, int, int]] = {
    "orange": (245, 158, 11),
    "amber": (251, 191, 36),
    "gold": (250, 204, 21),
    "yellow": (254, 224, 72),
    "teal": (20, 184, 166),
    "cyan": (56, 249, 255),
    "blue": (59, 130, 246),
    "navy": (30, 58, 138),
    "purple": (168, 85, 247),
    "pink": (236, 72, 153),
    "red": (239, 68, 68),
    "coral": (249, 115, 22),
    "green": (34, 197, 94),
    "emerald": (16, 185, 129),
    "white": (248, 250, 255),
    "cream": (255, 236, 214),
    "slate": (71, 85, 105),
}


def _parse_color(value: Any, fallback: tuple[int, int, int]) -> tuple[int, int, int]:
    """Parse hex, RGB sequence, or named color safely, returning fallback on bad input."""
    if isinstance(value, (tuple, list)) and len(value) >= 3:
        try:
            return tuple(max(0, min(255, int(value[i]))) for i in range(3))  # type: ignore[return-value]
        except (TypeError, ValueError):
            return fallback
    if isinstance(value, str):
        s = value.strip().lower()
        if s in _NAMED_COLORS:
            return _NAMED_COLORS[s]
        if s.startswith("#") and len(s) in (4, 7):
            try:
                hx = s[1:]
                if len(hx) == 3:
                    hx = "".join(c * 2 for c in hx)
                return (int(hx[0:2], 16), int(hx[2:4], 16), int(hx[4:6], 16))
            except ValueError:
                return fallback
    return fallback


def _shade_color(col: tuple[int, int, int], factor: float) -> tuple[int, int, int]:
    """Scale RGB brightness cleanly while preserving saturation toward highlights."""
    if factor > 1.0:
        blend = min(1.0, (factor - 1.0) * 0.72)
        return (
            min(255, int(round(col[0] + (255 - col[0]) * blend))),
            min(255, int(round(col[1] + (255 - col[1]) * blend))),
            min(255, int(round(col[2] + (255 - col[2]) * blend))),
        )
    return (
        max(0, min(255, int(round(col[0] * factor)))),
        max(0, min(255, int(round(col[1] * factor)))),
        max(0, min(255, int(round(col[2] * factor)))),
    )


def _draw_3d_sphere(
    draw: ImageDraw.ImageDraw,
    cx: float,
    cy: float,
    r: float,
    base_col: tuple[int, int, int],
    outline_col: tuple[int, int, int],
    outline_w: int = 3,
) -> None:
    """Draw a multi-step 3D-shaded sphere (shadow rim + body gradient + soft specular dome)."""
    dark_col = _shade_color(base_col, 0.68)
    lit_col = _shade_color(base_col, 1.18)
    spec_col = _shade_color(base_col, 1.55)
    draw.ellipse([cx - r - outline_w, cy - r - outline_w, cx + r + outline_w, cy + r + outline_w], fill=outline_col)
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=dark_col)
    draw.ellipse([cx - r * 0.96, cy - r * 0.96, cx + r * 0.78, cy + r * 0.78], fill=base_col)
    draw.ellipse([cx - r * 0.84, cy - r * 0.86, cx + r * 0.38, cy + r * 0.34], fill=lit_col)
    draw.ellipse([cx - r * 0.66, cy - r * 0.70, cx - r * 0.14, cy - r * 0.24], fill=spec_col)


@dataclass
class SceneSpec:
    narration: str = ""
    action: str = "walk"
    prop: str = "none"
    theme: str = "dark_gold"
    style: str = ""  # "" inherits story.style, or "classic" / "cartoon_3d"
    camera: str = ""  # "", "wide", "close_up", "medium", "zoom_in", "zoom_out"
    backdrop: str = "none"  # "none", "cozy_room", "sunny_meadow", "tech_office", "stage_spotlight"
    hero_outfit: dict[str, Any] | None = None
    extra_characters: list[dict[str, Any]] = field(default_factory=list)
    chart: dict[str, Any] | None = None
    caption: str = ""
    subtitle: str = ""
    min_duration: float = 3.2
    duration: float = 4.2
    second_character: bool = False
    hero_gender: str = "man"
    second_gender: str = "man"
    hero_emotion: str = "none"
    second_emotion: str = "none"
    second_action: str = "think"
    second_speech_bubble: str = ""
    dof_blur: bool = False
    transition: str = "crossfade"  # "crossfade" or "blink"
    crowd_count: int = 0
    label: str = ""
    speech_bubble: str = ""
    weather: str = "none"
    split_screen: dict[str, Any] | None = None
    vertical_split: dict[str, Any] | None = None
    multi_track: list[dict[str, Any]] | None = None
    counter: dict[str, Any] | None = None
    quote_card: dict[str, Any] | None = None
    thermometer: dict[str, Any] | None = None


@dataclass
class StorySpec:
    id: str
    title: str
    hook: str = ""
    description: str = ""
    tags: list[str] = field(default_factory=lambda: ["motivation", "stickman", "shorts"])
    scenes: list[SceneSpec] = field(default_factory=list)
    voice: str = "en-US-AndrewNeural"
    voice_rate: str = "+0%"
    mode: str = "narrated"  # "narrated" or "visual"
    style: str = "classic"  # "classic" or "cartoon_3d"
    music_style: str = "auto"  # "auto", "drone", "sad_piano", "tension_tick", "dark_pulse", "uplifting_dawn", "heartbreak_comeback"
    watermark: str = "@StickMindShorts"
    show_progress_bar: bool = False
    metadata: dict[str, Any] = field(default_factory=dict)


def _find_font_path(bold: bool = True, serif_italic: bool = False) -> str | None:
    if serif_italic:
        candidates = [
            "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Italic.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSerif-Italic.ttf",
            "C:/Windows/Fonts/georgiai.ttf",
            "C:/Windows/Fonts/timesi.ttf",
        ]
    elif bold:
        candidates = [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
            "C:/Windows/Fonts/arialbd.ttf",
            "C:/Windows/Fonts/segoeuib.ttf",
        ]
    else:
        candidates = [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
            "C:/Windows/Fonts/arial.ttf",
            "C:/Windows/Fonts/segoeui.ttf",
        ]
    for path in candidates:
        if os.path.exists(path):
            return path
    return None


FontType = ImageFont.FreeTypeFont | ImageFont.ImageFont


def load_font(size: int, bold: bool = True, serif_italic: bool = False) -> FontType:
    path = _find_font_path(bold=bold, serif_italic=serif_italic)
    if path:
        return ImageFont.truetype(path, size=size)
    return ImageFont.load_default()


def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def _ease_in_out(t: float) -> float:
    t = _clamp(t, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _clamp(val: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, val))


def _joint(origin: tuple[float, float], angle_deg: float, length: float) -> tuple[float, float]:
    rad = math.radians(angle_deg)
    return (origin[0] + math.sin(rad) * length, origin[1] + math.cos(rad) * length)


def build_background_cache(theme_name: str, width: int = WIDTH, height: int = HEIGHT) -> Image.Image:
    """Create a cached gradient + spotlight background for any target resolution."""
    theme = THEMES.get(theme_name, THEMES["dark_gold"])
    y = np.linspace(0.0, 1.0, height, dtype=np.float32)[:, None]
    top = np.array(theme["bg_top"], dtype=np.float32)
    bot = np.array(theme["bg_bottom"], dtype=np.float32)
    grad = top * (1.0 - y[..., None]) + bot * y[..., None]

    yy, xx = np.mgrid[0:height, 0:width].astype(np.float32)
    dx = (xx - width * 0.5) / (width * 0.55)
    dy = (yy - height * 0.44) / (height * 0.36)
    dist2 = dx * dx + dy * dy
    spot = np.exp(-dist2 * 1.45)[..., None] * 0.24
    glow = np.array(theme["glow"], dtype=np.float32)
    img_arr = np.clip(grad + glow * spot, 0, 255)

    vx = (xx - width * 0.5) / (width * 0.6)
    vy = (yy - height * 0.5) / (height * 0.6)
    vig = np.clip(1.0 - 0.40 * (vx * vx + vy * vy), 0.42, 1.0)[..., None]
    img_arr = np.clip(img_arr * vig, 0, 255).astype(np.uint8)
    return Image.fromarray(img_arr, mode="RGB")


def _compute_pose(action: str, t_sec: float, progress: float, scale: float, facing: int) -> dict[str, float]:
    """Return joint angles and vertical bob for a given action at comfortable 1.0x pace."""
    cycle = t_sec * 4.5
    pose: dict[str, float] = {
        "bob": 0.0,
        "torso_lean": 8.0 * facing,
        "head_tilt": 0.0,
        "hip_l": 12.0,
        "knee_l": 8.0,
        "hip_r": -12.0,
        "knee_r": 8.0,
        "sh_l": -20.0,
        "elb_l": -25.0,
        "sh_r": 25.0,
        "elb_r": -25.0,
        "foot_l": 0.0,
        "foot_r": 0.0,
        "crouch": 0.0,
    }

    if action == "walk":
        s_l, c_l = math.sin(cycle), math.cos(cycle)
        s_r, c_r = -s_l, -c_l
        pose["bob"] = abs(c_l) * 9.0 * scale
        pose["torso_lean"] = (7.5 + 2.8 * math.cos(2.0 * cycle)) * facing
        pose["head_tilt"] = (-2.0 + 3.2 * math.sin(2.0 * cycle - 0.5)) * facing
        pose["hip_l"] = (3.0 + 28.0 * s_l + 3.0 * math.sin(2.0 * cycle)) * facing
        pose["knee_l"] = -(5.0 + 6.0 * max(0.0, s_l) + 40.0 * max(0.0, c_l) + 14.0 * max(0.0, -s_l)) * facing
        pose["hip_r"] = (3.0 + 28.0 * s_r + 3.0 * math.sin(2.0 * (cycle + math.pi))) * facing
        pose["knee_r"] = -(5.0 + 6.0 * max(0.0, s_r) + 40.0 * max(0.0, c_r) + 14.0 * max(0.0, -s_r)) * facing
        pose["sh_l"] = (-4.0 - 28.0 * s_l) * facing
        pose["elb_l"] = (26.0 + 18.0 * max(0.0, -s_l) - 10.0 * max(0.0, s_l)) * facing
        pose["sh_r"] = (-4.0 - 28.0 * s_r) * facing
        pose["elb_r"] = (26.0 + 18.0 * max(0.0, -s_r) - 10.0 * max(0.0, s_r)) * facing
        pose["foot_l"] = -13.0 * s_l + 10.0 * max(0.0, c_l) + 6.0 * max(0.0, -s_l)
        pose["foot_r"] = -13.0 * s_r + 10.0 * max(0.0, c_r) + 6.0 * max(0.0, -s_r)
    elif action == "step_up":
        cs = t_sec * 4.8
        s_l, c_l = math.sin(cs), math.cos(cs)
        s_r, c_r = -s_l, -c_l
        pose["bob"] = abs(c_l) * 10.0 * scale
        pose["torso_lean"] = (15.5 + 3.0 * math.cos(2.0 * cs)) * facing
        pose["head_tilt"] = (-5.5 + 3.0 * math.sin(2.0 * cs - 0.4)) * facing
        pose["hip_l"] = (15.0 + 30.0 * s_l) * facing
        pose["knee_l"] = -(12.0 + 46.0 * max(0.0, c_l) + 16.0 * max(0.0, -s_l)) * facing
        pose["hip_r"] = (15.0 + 30.0 * s_r) * facing
        pose["knee_r"] = -(12.0 + 46.0 * max(0.0, c_r) + 16.0 * max(0.0, -s_r)) * facing
        pose["sh_l"] = (-2.0 - 32.0 * s_l) * facing
        pose["elb_l"] = (34.0 + 20.0 * max(0.0, -s_l) - 8.0 * max(0.0, s_l)) * facing
        pose["sh_r"] = (-2.0 - 32.0 * s_r) * facing
        pose["elb_r"] = (34.0 + 20.0 * max(0.0, -s_r) - 8.0 * max(0.0, s_r)) * facing
        pose["foot_l"] = -10.0 * s_l + 12.0 * max(0.0, c_l) + 8.0 * max(0.0, -s_l)
        pose["foot_r"] = -10.0 * s_r + 12.0 * max(0.0, c_r) + 8.0 * max(0.0, -s_r)
    elif action == "run":
        c2 = t_sec * 7.8
        s_l, c_l = math.sin(c2), math.cos(c2)
        s_r, c_r = -s_l, -c_l
        pose["bob"] = abs(c_l) * 15.0 * scale
        pose["torso_lean"] = (19.0 + 3.5 * math.cos(2.0 * c2)) * facing
        pose["head_tilt"] = (-5.0 + 3.0 * math.sin(2.0 * c2 - 0.5)) * facing
        pose["hip_l"] = (6.0 + 38.0 * s_l) * facing
        pose["knee_l"] = -(14.0 + 54.0 * max(0.0, c_l) + 20.0 * max(0.0, -s_l)) * facing
        pose["hip_r"] = (6.0 + 38.0 * s_r) * facing
        pose["knee_r"] = -(14.0 + 54.0 * max(0.0, c_r) + 20.0 * max(0.0, -s_r)) * facing
        pose["sh_l"] = (-44.0 * s_l) * facing
        pose["elb_l"] = (68.0 + 18.0 * max(0.0, -s_l) - 12.0 * max(0.0, s_l)) * facing
        pose["sh_r"] = (-44.0 * s_r) * facing
        pose["elb_r"] = (68.0 + 18.0 * max(0.0, -s_r) - 12.0 * max(0.0, s_r)) * facing
        pose["foot_l"] = -14.0 * s_l + 14.0 * max(0.0, c_l) + 12.0 * max(0.0, -s_l)
        pose["foot_r"] = -14.0 * s_r + 14.0 * max(0.0, c_r) + 12.0 * max(0.0, -s_r)
    elif action == "dig":
        swing = math.sin(t_sec * 3.8)
        pose["bob"] = (1.0 - abs(swing)) * 8.0 * scale
        pose["torso_lean"] = (22.0 + 18.0 * swing) * facing
        pose["hip_l"] = 18.0 * facing
        pose["knee_l"] = -18.0 * facing
        pose["hip_r"] = -16.0 * facing
        pose["knee_r"] = -8.0 * facing
        pose["sh_r"] = (78.0 - 66.0 * swing) * facing
        pose["elb_r"] = 28.0 * facing
        pose["sh_l"] = (62.0 - 54.0 * swing) * facing
        pose["elb_l"] = 34.0 * facing
    elif action == "carry":
        s = math.sin(t_sec * 3.2)
        pose["bob"] = abs(math.cos(t_sec * 3.2)) * 7.0 * scale
        pose["torso_lean"] = 32.0 * facing
        pose["head_tilt"] = 14.0 * facing
        pose["hip_l"] = 22.0 * s * facing
        pose["knee_l"] = -20.0 * facing
        pose["hip_r"] = -22.0 * s * facing
        pose["knee_r"] = -15.0 * facing
        pose["sh_l"] = 135.0 * facing
        pose["elb_l"] = 35.0 * facing
        pose["sh_r"] = 120.0 * facing
        pose["elb_r"] = 45.0 * facing
    elif action == "climb":
        s = math.sin(t_sec * 4.0)
        pose["bob"] = abs(s) * 10.0 * scale
        pose["torso_lean"] = 26.0 * facing
        pose["hip_l"] = (38.0 + 24.0 * s) * facing
        pose["knee_l"] = -48.0 * facing
        pose["hip_r"] = (38.0 - 24.0 * s) * facing
        pose["knee_r"] = -48.0 * facing
        pose["sh_l"] = (98.0 + 36.0 * s) * facing
        pose["elb_l"] = 40.0 * facing
        pose["sh_r"] = (98.0 - 36.0 * s) * facing
        pose["elb_r"] = 40.0 * facing
    elif action == "sharpen":
        s = math.sin(t_sec * 4.8)
        pose["torso_lean"] = 28.0 * facing
        pose["crouch"] = 22.0 * scale
        pose["hip_l"] = 42.0 * facing
        pose["knee_l"] = -65.0 * facing
        pose["hip_r"] = -22.0 * facing
        pose["knee_r"] = -38.0 * facing
        pose["sh_r"] = (58.0 + 18.0 * s) * facing
        pose["elb_r"] = 45.0 * facing
        pose["sh_l"] = 46.0 * facing
        pose["elb_l"] = 52.0 * facing
    elif action == "think":
        pose["bob"] = math.sin(t_sec * 2.2) * 3.0 * scale
        pose["torso_lean"] = 4.0 * facing
        pose["head_tilt"] = 8.0 * facing
        pose["hip_l"] = 10.0 * facing
        pose["knee_l"] = -4.0 * facing
        pose["hip_r"] = -10.0 * facing
        pose["knee_r"] = -4.0 * facing
        pose["sh_l"] = -14.0 * facing
        pose["elb_l"] = 12.0 * facing
        pose["sh_r"] = 48.0 * facing
        pose["elb_r"] = 112.0 * facing
    elif action == "bow":
        pose["bob"] = math.sin(t_sec * 1.8) * 2.0 * scale
        pose["torso_lean"] = 34.0 * facing
        pose["head_tilt"] = 38.0 * facing
        pose["hip_l"] = 10.0 * facing
        pose["knee_l"] = -6.0 * facing
        pose["hip_r"] = -10.0 * facing
        pose["knee_r"] = -6.0 * facing
        pose["sh_l"] = -12.0 * facing
        pose["elb_l"] = -12.0 * facing
        pose["sh_r"] = 10.0 * facing
        pose["elb_r"] = -14.0 * facing
    elif action == "kneel":
        pose["bob"] = math.sin(t_sec * 2.0) * 1.5 * scale
        pose["crouch"] = 28.0 * scale
        pose["torso_lean"] = 14.0 * facing
        pose["head_tilt"] = 16.0 * facing
        pose["hip_l"] = 60.0 * facing
        pose["knee_l"] = -68.0 * facing
        pose["hip_r"] = -16.0 * facing
        pose["knee_r"] = -58.0 * facing
        pose["sh_l"] = 20.0 * facing
        pose["elb_l"] = -26.0 * facing
        pose["sh_r"] = 30.0 * facing
        pose["elb_r"] = -32.0 * facing
    if action == "study":
        wave = math.sin(t_sec * 2.8)
        pose["bob"] = math.sin(t_sec * 1.8) * 3.0 * scale
        pose["crouch"] = 6.0 * scale
        pose["torso_lean"] = (14.0 + math.sin(t_sec * 1.5) * 3.0) * facing
        pose["head_tilt"] = (12.0 + math.sin(t_sec * 1.9) * 5.0) * facing
        pose["hip_l"] = (14.0 + math.sin(t_sec * 1.4) * 3.0) * facing
        pose["knee_l"] = -10.0 * facing
        pose["hip_r"] = (-12.0 - math.sin(t_sec * 1.4) * 3.0) * facing
        pose["knee_r"] = -6.0 * facing
        pose["sh_l"] = (42.0 + math.sin(t_sec * 1.6) * 8.0) * facing
        pose["elb_l"] = 34.0 * facing
        pose["sh_r"] = (50.0 + wave * 14.0) * facing
        pose["elb_r"] = (42.0 + math.cos(t_sec * 2.8) * 12.0) * facing
    elif action == "pull_blindfold":
        pull = _ease_in_out(min(1.0, progress * 1.45))
        sway = math.sin(t_sec * 2.0) * 4.0
        pose["bob"] = abs(math.sin(t_sec * 2.0)) * 3.5 * scale
        pose["torso_lean"] = (6.0 - 8.0 * pull + sway * 0.4) * facing
        pose["head_tilt"] = (-10.0 * pull + sway * 0.6) * facing
        pose["sh_r"] = (85.0 + 55.0 * pull + sway * 1.5) * facing
        pose["elb_r"] = (95.0 - 45.0 * pull) * facing
        pose["sh_l"] = (-20.0 + sway) * facing
        pose["elb_l"] = -20.0 * facing
    elif action == "breakthrough":
        punch = _ease_in_out(min(1.0, progress * 1.25))
        pulse = math.sin(t_sec * 3.2) * 6.0
        pose["bob"] = abs(math.sin(t_sec * 2.6)) * 6.0 * scale
        pose["torso_lean"] = (24.0 * punch + pulse * 0.3) * facing
        pose["hip_l"] = 34.0 * facing
        pose["knee_l"] = -28.0 * facing
        pose["hip_r"] = -28.0 * facing
        pose["knee_r"] = -6.0 * facing
        pose["sh_r"] = (96.0 * punch + pulse * 1.4) * facing
        pose["elb_r"] = (10.0 + pulse) * facing
        pose["sh_l"] = (-36.0 - pulse) * facing
        pose["elb_l"] = -24.0 * facing
    elif action in ("celebrate", "stand_tall"):
        hop = abs(math.sin(t_sec * 3.0))
        sway = math.sin(t_sec * 2.4)
        lift = 130.0 if action == "celebrate" else 28.0
        pose["bob"] = (hop * 18.0 if action == "celebrate" else (0.5 + 0.5 * sway) * 5.0) * scale
        pose["torso_lean"] = (-3.0 + sway * 4.5) * facing
        pose["head_tilt"] = (-6.0 + sway * 4.0) * facing
        pose["hip_l"] = (12.0 + (hop * 10.0 if action == "celebrate" else sway * 3.0)) * facing
        pose["knee_l"] = (-14.0 - (hop * 20.0 if action == "celebrate" else 2.0)) * facing
        pose["hip_r"] = (-10.0 + (hop * 10.0 if action == "celebrate" else -sway * 3.0)) * facing
        pose["knee_r"] = (-12.0 - (hop * 20.0 if action == "celebrate" else 2.0)) * facing
        # Keep back shoulder opening backward-up and front shoulder opening forward-up so arms frame the head cleanly
        pose["sh_l"] = -(lift + math.sin(t_sec * 3.4) * (12.0 if action == "celebrate" else 6.0)) * facing
        pose["elb_l"] = (-22.0 if action == "celebrate" else 14.0) * facing
        pose["sh_r"] = (lift + math.sin(t_sec * 3.4 + 0.5) * (12.0 if action == "celebrate" else 6.0)) * facing
        pose["elb_r"] = (22.0 if action == "celebrate" else -14.0) * facing
    elif action == "jump_reach":
        tuck = math.sin(t_sec * 4.0) * 4.0
        pose["bob"] = 4.0 * scale
        pose["torso_lean"] = 18.0 * facing
        pose["head_tilt"] = -16.0 * facing
        pose["hip_r"] = (48.0 + tuck) * facing
        pose["knee_r"] = -64.0 * facing
        pose["hip_l"] = (-18.0 - tuck) * facing
        pose["knee_l"] = -42.0 * facing
        pose["sh_r"] = 152.0 * facing
        pose["elb_r"] = 12.0 * facing
        pose["sh_l"] = -38.0 * facing
        pose["elb_l"] = 30.0 * facing
        pose["foot_r"] = 14.0
        pose["foot_l"] = 34.0
    elif action == "fall":
        drop = _ease_in_out(progress)
        wobble = math.sin(t_sec * 5.8) * 6.5
        pose["bob"] = abs(math.sin(t_sec * 4.6)) * 8.0 * scale
        pose["crouch"] = (8.0 + 14.0 * drop) * scale
        pose["torso_lean"] = (-4.0 + wobble * 0.7) * facing
        pose["head_tilt"] = (-6.0 + math.sin(t_sec * 5.0) * 7.0) * facing
        pose["hip_l"] = (20.0 + math.sin(t_sec * 4.4) * 10.0) * facing
        pose["knee_l"] = (-18.0 - 16.0 * drop) * facing
        pose["hip_r"] = (-16.0 - math.sin(t_sec * 4.4) * 8.0) * facing
        pose["knee_r"] = (-10.0 - 12.0 * drop) * facing
        pose["sh_l"] = -(118.0 + wobble * 3.8) * facing
        pose["elb_l"] = (22.0 + math.sin(t_sec * 5.0) * 14.0) * facing
        pose["sh_r"] = (114.0 + wobble * 3.8) * facing
        pose["elb_r"] = -(22.0 + math.sin(t_sec * 5.0) * 14.0) * facing
    elif action == "bed_phone":
        scroll = math.sin(t_sec * 3.0)
        breath = math.sin(t_sec * 1.8)
        pose["bob"] = breath * 3.0 * scale
        pose["crouch"] = 54.0 * scale
        pose["torso_lean"] = (-58.0 + breath * 2.5) * facing
        pose["head_tilt"] = (22.0 + math.sin(t_sec * 1.4) * 5.0) * facing
        pose["hip_l"] = (84.0 + math.sin(t_sec * 1.2) * 4.0) * facing
        pose["knee_l"] = (-18.0 + math.sin(t_sec * 1.2) * 8.0) * facing
        pose["hip_r"] = 76.0 * facing
        pose["knee_r"] = (-26.0 + math.cos(t_sec * 1.2) * 6.0) * facing
        pose["sh_l"] = (82.0 + breath * 4.0) * facing
        pose["elb_l"] = (48.0 + breath * 5.0) * facing
        pose["sh_r"] = (88.0 + scroll * 8.0) * facing
        pose["elb_r"] = (42.0 + scroll * 14.0) * facing
    elif action == "pull_up":
        pull = 0.5 + 0.5 * math.sin(t_sec * 2.8)
        pose["bob"] = (110.0 + 52.0 * pull) * scale
        pose["torso_lean"] = 2.0 * facing
        pose["hip_l"] = 14.0 * facing
        pose["knee_l"] = -32.0 * facing
        pose["hip_r"] = -14.0 * facing
        pose["knee_r"] = -32.0 * facing
        pose["sh_l"] = 162.0 - 36.0 * pull
        pose["elb_l"] = -28.0 * pull
        pose["sh_r"] = -(162.0 - 36.0 * pull)
        pose["elb_r"] = 28.0 * pull
    elif action == "give_umbrella":
        pose["torso_lean"] = 14.0 * facing
        pose["head_tilt"] = 6.0 * facing
        pose["hip_l"] = 12.0 * facing
        pose["knee_l"] = -6.0 * facing
        pose["hip_r"] = -12.0 * facing
        pose["knee_r"] = -6.0 * facing
        pose["sh_r"] = 86.0 * facing
        pose["elb_r"] = 18.0 * facing
        pose["sh_l"] = -18.0 * facing
        pose["elb_l"] = -18.0 * facing
    elif action == "walk_away_sad":
        cw = t_sec * 3.1
        s_l, c_l = math.sin(cw), math.cos(cw)
        s_r, c_r = -s_l, -c_l
        pose["bob"] = abs(c_l) * 4.5 * scale
        pose["torso_lean"] = (16.0 + 2.2 * math.cos(2.0 * cw)) * facing
        pose["head_tilt"] = (18.0 + 3.0 * math.sin(2.0 * cw - 0.3)) * facing
        pose["hip_l"] = (2.0 + 20.0 * s_l) * facing
        pose["knee_l"] = -(6.0 + 22.0 * max(0.0, c_l) + 10.0 * max(0.0, -s_l)) * facing
        pose["hip_r"] = (2.0 + 20.0 * s_r) * facing
        pose["knee_r"] = -(6.0 + 22.0 * max(0.0, c_r) + 10.0 * max(0.0, -s_r)) * facing
        pose["sh_l"] = (4.0 - 11.0 * s_l) * facing
        pose["elb_l"] = (14.0 + 6.0 * max(0.0, -s_l)) * facing
        pose["sh_r"] = (4.0 - 11.0 * s_r) * facing
        pose["elb_r"] = (14.0 + 6.0 * max(0.0, -s_r)) * facing
        pose["foot_l"] = -7.0 * s_l + 6.0 * max(0.0, c_l) + 4.0 * max(0.0, -s_l)
        pose["foot_r"] = -7.0 * s_r + 6.0 * max(0.0, c_r) + 4.0 * max(0.0, -s_r)

    return pose


def _draw_capsule_limb(
    draw: ImageDraw.ImageDraw,
    p1: tuple[float, float],
    p2: tuple[float, float],
    fill_color: tuple[int, int, int],
    outline_color: tuple[int, int, int],
    width: int,
    rim_color: tuple[int, int, int] | None = None,
    rim_offset: tuple[float, float] = (-2.0, -2.0),
    shading_3d: bool = False,
) -> None:
    """Draw a smooth capsule-style stickman limb with contrast outline and optional 2px rim / 3D shading."""
    outer_w = width + 5
    r_out = outer_w * 0.5
    r_in = width * 0.5
    if rim_color is not None:
        rp1 = (p1[0] + rim_offset[0], p1[1] + rim_offset[1])
        rp2 = (p2[0] + rim_offset[0], p2[1] + rim_offset[1])
        draw.line([rp1, rp2], fill=rim_color, width=outer_w)
        draw.ellipse([rp1[0] - r_out, rp1[1] - r_out, rp1[0] + r_out, rp1[1] + r_out], fill=rim_color)
        draw.ellipse([rp2[0] - r_out, rp2[1] - r_out, rp2[0] + r_out, rp2[1] + r_out], fill=rim_color)

    draw.line([p1, p2], fill=outline_color, width=outer_w)
    draw.ellipse([p1[0] - r_out, p1[1] - r_out, p1[0] + r_out, p1[1] + r_out], fill=outline_color)
    draw.ellipse([p2[0] - r_out, p2[1] - r_out, p2[0] + r_out, p2[1] + r_out], fill=outline_color)

    if shading_3d:
        dark_col = _shade_color(fill_color, 0.72)
        draw.line([p1, p2], fill=dark_col, width=width)
        draw.ellipse([p1[0] - r_in, p1[1] - r_in, p1[0] + r_in, p1[1] + r_in], fill=dark_col)
        draw.ellipse([p2[0] - r_in, p2[1] - r_in, p2[0] + r_in, p2[1] + r_in], fill=dark_col)
        shift = max(1.0, width * 0.09)
        lp1 = (p1[0] - shift, p1[1] - shift)
        lp2 = (p2[0] - shift, p2[1] - shift)
        mid_w = max(2, int(width * 0.78))
        r_mid = mid_w * 0.5
        draw.line([lp1, lp2], fill=fill_color, width=mid_w)
        draw.ellipse([lp1[0] - r_mid, lp1[1] - r_mid, lp1[0] + r_mid, lp1[1] + r_mid], fill=fill_color)
        draw.ellipse([lp2[0] - r_mid, lp2[1] - r_mid, lp2[0] + r_mid, lp2[1] + r_mid], fill=fill_color)
        hi_col = _shade_color(fill_color, 1.24)
        hi_w = max(2, int(width * 0.34))
        r_hi = hi_w * 0.5
        hp1 = (p1[0] - shift * 1.9, p1[1] - shift * 1.9)
        hp2 = (p2[0] - shift * 1.9, p2[1] - shift * 1.9)
        draw.line([hp1, hp2], fill=hi_col, width=hi_w)
        draw.ellipse([hp1[0] - r_hi, hp1[1] - r_hi, hp1[0] + r_hi, hp1[1] + r_hi], fill=hi_col)
        draw.ellipse([hp2[0] - r_hi, hp2[1] - r_hi, hp2[0] + r_hi, hp2[1] + r_hi], fill=hi_col)
    else:
        draw.line([p1, p2], fill=fill_color, width=width)
        draw.ellipse([p1[0] - r_in, p1[1] - r_in, p1[0] + r_in, p1[1] + r_in], fill=fill_color)
        draw.ellipse([p2[0] - r_in, p2[1] - r_in, p2[0] + r_in, p2[1] + r_in], fill=fill_color)


def _face_eye_layout(
    head_center: tuple[float, float],
    head_r: float,
    facing: int,
    head_turn: float,
) -> tuple[float, float, float, float, float, float, float]:
    """Return (near_x, near_w_scale, far_x, far_w_scale, cx_mouth, mouth_w_scale, eye_y)."""
    f = 1.0 if facing >= 0 else -1.0
    t = _clamp(head_turn, 0.0, 1.0)
    hx, hy = head_center
    # Smoothly interpolate from symmetric front view (t=0) to 3/4 side profile looking toward `facing` (t=1)
    near_off = _lerp(-0.29, 0.24, t) * f * head_r
    far_off = _lerp(0.29, 0.67, t) * f * head_r
    near_w = _lerp(1.0, 0.96, t)
    far_w = _lerp(1.0, 0.70, t)
    mouth_x = hx + f * head_r * _lerp(0.0, 0.49, t)
    mouth_w = _lerp(1.0, 0.72, t)
    return (hx + near_off, near_w, hx + far_off, far_w, mouth_x, mouth_w, hy + head_r * 0.02)


def _draw_face_expression(
    draw: ImageDraw.ImageDraw,
    head_center: tuple[float, float],
    head_r: float,
    facing: int,
    emotion: str,
    t_sec: float,
    scale: float,
    head_color: tuple[int, int, int],
    accent: tuple[int, int, int],
    head_turn: float = 0.0,
    gaze_dy: float = 0.0,
) -> None:
    """Draw expressive 3/4-aware eyes, tilted eyebrows, profile nose, mouth, and emotion cues."""
    if emotion in ("none", "") or head_r < 12:
        return

    norm = emotion.lower().strip()
    if norm == "determined":
        norm = "focused"

    f = 1 if facing >= 0 else -1
    t = _clamp(head_turn, 0.0, 1.0)
    near_x, near_ws, far_x, far_ws, mx, mouth_ws, cy = _face_eye_layout(head_center, head_r, f, t)
    cy += gaze_dy * head_r

    is_light_head = (head_color[0] + head_color[1] + head_color[2]) > 380
    eye_fill = (16, 18, 28) if is_light_head else (240, 246, 255)
    brow_color = (18, 20, 30) if is_light_head else (242, 246, 255)
    catchlight = (255, 255, 255) if is_light_head else (22, 28, 42)
    if norm == "angry":
        brow_color = (225, 58, 66)
    elif norm == "winning":
        brow_color = (210, 148, 24) if is_light_head else accent

    blink_closed = (t_sec % 3.6) > 3.48

    # Eye vertical scale and brow geometry per emotion
    ew_base = max(2.5, head_r * 0.14)
    eh = max(3.5, head_r * 0.21)
    brow_y = cy - head_r * 0.34
    brow_tilt = 0.0  # positive tilts inner end down (angry/focused), negative tilts outer down (sad)

    if norm in ("sad", "heartbroken"):
        eh = head_r * 0.17
        brow_tilt = -5.5 * scale
    elif norm == "angry":
        eh = head_r * 0.16
        brow_tilt = 6.5 * scale
        brow_y += 2.0 * scale
    elif norm == "focused":
        eh = head_r * 0.14
        brow_tilt = 3.5 * scale
        brow_y += 3.0 * scale
    elif norm == "shocked":
        ew_base = head_r * 0.16
        eh = head_r * 0.25
        brow_y -= 6.5 * scale
        brow_tilt = -1.5 * scale
    elif norm in ("happy", "winning"):
        ew_base = head_r * 0.15
        eh = head_r * 0.20
        brow_y -= 4.0 * scale
        brow_tilt = -2.0 * scale

    eye_specs = ((-1, near_x, near_ws), (1, far_x, far_ws))
    for role, ex, ws in eye_specs:
        ew = max(1.8, ew_base * ws)
        if blink_closed and norm not in ("shocked",):
            draw.line([(ex - ew, cy), (ex + ew, cy)], fill=eye_fill, width=max(2, int(3.5 * scale)))
        elif norm == "happy":
            draw.arc(
                [ex - ew * 1.1, cy - eh * 0.7, ex + ew * 1.1, cy + eh * 0.9],
                start=190,
                end=350,
                fill=eye_fill,
                width=max(2, int(4 * scale)),
            )
        else:
            draw.ellipse([ex - ew, cy - eh, ex + ew, cy + eh], fill=eye_fill)
            # Crisp catchlight shifted subtly forward toward gaze direction
            cr = max(1.1, ew * 0.36)
            gx = f * ew * 0.22 * t
            draw.ellipse([ex + gx - cr * 0.5, cy - eh * 0.45 - cr, ex + gx + cr * 1.1, cy - eh * 0.45 + cr * 0.6], fill=catchlight)
            if norm == "winning":
                draw.ellipse([ex + gx - cr * 0.5, cy + eh * 0.2, ex + gx + cr * 0.6, cy + eh * 0.2 + cr * 1.1], fill=accent)

        # Floating tilted pill eyebrow matching foreshortened eye width
        bw = head_r * 0.19 * ws
        side_sign = role * f  # inner vs outer relative to head center
        outer_dy = -brow_tilt * 0.5
        inner_dy = brow_tilt * 0.5
        p_a = (ex - bw, brow_y + (outer_dy if side_sign < 0 else inner_dy))
        p_b = (ex + bw, brow_y + (inner_dy if side_sign < 0 else outer_dy))
        draw.line([p_a, p_b], fill=brow_color, width=max(2, int(4.2 * scale)))

    if norm in ("sad", "heartbroken"):
        drop_off = (t_sec * 18.0) % (12.0 * scale)
        tx = near_x + f * ew_base * 0.4
        ty = cy + eh + 4 * scale + drop_off * 0.45
        tr = max(2.2, 4.0 * scale)
        draw.ellipse([tx - tr, ty - tr, tx + tr, ty + tr * 1.35], fill=(98, 194, 255))

    if norm == "heartbroken":
        pulse = 0.5 + 0.5 * math.sin(t_sec * 8.0)
        rc = (int(220 * pulse + 35), 48, 64)
        draw.arc(
            [head_center[0] - head_r * 1.15, head_center[1] - head_r * 1.15, head_center[0] + head_r * 1.15, head_center[1] + head_r * 1.15],
            start=210,
            end=330,
            fill=rc,
            width=max(2, int(3 * scale)),
        )

    # Subtle 3/4 nose bridge mark when light cartoon head turns sideways
    if is_light_head and t > 0.28:
        nb_x = head_center[0] + f * head_r * _lerp(0.08, 0.54, t)
        nb_y = head_center[1] + head_r * 0.14 + gaze_dy * head_r * 0.5
        nose_col = _shade_color(head_color, 0.72)
        nw = head_r * 0.10
        draw.arc([nb_x - nw, nb_y - nw * 0.7, nb_x + nw, nb_y + nw * 0.9], start=300 if f > 0 else 110, end=80 if f > 0 else 250, fill=nose_col, width=max(2, int(2.6 * scale)))

    # Expressive cartoon mouth shifted smoothly toward the facing side
    my = head_center[1] + head_r * 0.40 + gaze_dy * head_r * 0.4
    mw = head_r * 0.27 * mouth_ws
    mouth_col = (28, 22, 26) if is_light_head else (240, 246, 255)
    lw_m = max(2, int(3.0 * scale))
    if norm in ("happy", "winning"):
        draw.chord([mx - mw, my - mw * 0.45, mx + mw, my + mw * 0.78], start=10, end=170, fill=(195, 62, 74), outline=mouth_col, width=lw_m)
    elif norm == "shocked":
        draw.ellipse([mx - mw * 0.42, my - mw * 0.45, mx + mw * 0.42, my + mw * 0.55], fill=(64, 24, 34), outline=mouth_col, width=lw_m)
    elif norm in ("sad", "heartbroken", "angry"):
        draw.arc([mx - mw * 0.85, my, mx + mw * 0.85, my + mw * 0.9], start=200, end=340, fill=mouth_col, width=lw_m)
    else:
        draw.arc([mx - mw * 0.78, my - mw * 0.25, mx + mw * 0.78, my + mw * 0.45], start=15, end=165, fill=mouth_col, width=lw_m)


def _draw_stickman(
    draw: ImageDraw.ImageDraw,
    base_x: float,
    ground_y: float,
    action: str,
    t_sec: float,
    progress: float,
    scale: float = 1.0,
    color: tuple[int, int, int] = (248, 250, 255),
    accent: tuple[int, int, int] = (255, 210, 88),
    facing: int = 1,
    prop_item: str = "none",
    is_hero: bool = True,
    blindfolded: bool = False,
    gender: str = "man",
    emotion: str = "none",
    cartoon_style: bool = False,
    outfit: dict[str, Any] | None = None,
    shadow_y: float | None = None,
    head_turn: float | None = None,
) -> tuple[float, float, float, float]:
    """Draw an articulated character with 3/4 side-profile head turning and grounded human gait."""
    limb_w = max(8, int((18 if cartoon_style else 16) * scale))
    arm_w = max(7, int((15 if cartoon_style else 15) * scale))
    torso_w = max(11, int((30 if cartoon_style else 21) * scale))
    head_r = (37 if cartoon_style else 34) * scale
    torso_len = (100 if cartoon_style else 104) * scale
    upper_arm = 52 * scale
    forearm = 48 * scale
    thigh = 66 * scale
    shin = 62 * scale

    f_dir = 1 if facing >= 0 else -1
    if head_turn is None:
        if action in ("celebrate", "stand_tall", "pull_up", "fall"):
            eff_turn = 0.0
        elif action == "think":
            eff_turn = 0.80
        else:
            eff_turn = 0.94
    else:
        eff_turn = _clamp(head_turn, 0.0, 1.0)

    gaze_dy = 0.0
    if action in ("jump_reach", "climb", "step_up"):
        gaze_dy = -0.07
    elif action in ("walk_away_sad", "kneel", "bow", "study"):
        gaze_dy = 0.06

    pose = _compute_pose(action, t_sec, progress, scale, facing)
    pelvis = (base_x, ground_y - (thigh + shin) * 0.91 - pose["bob"] + pose["crouch"])

    hip_off = (6.0 * facing * scale) if cartoon_style else 0.0
    sh_off = (9.0 * facing * scale) if cartoon_style else 0.0

    # Ground-contact pass: keep lowest planted shoe flush on `ground_y` for natural weight transfer
    if action in (
        "walk", "run", "step_up", "walk_away_sad", "think", "stand_tall",
        "dig", "carry", "sharpen", "bow", "kneel", "study",
        "give_umbrella", "breakthrough", "pull_blindfold",
    ):
        l_k_tmp = _joint((pelvis[0] - hip_off, pelvis[1]), pose["hip_l"], thigh)
        l_f_tmp = _joint(l_k_tmp, pose["hip_l"] + pose["knee_l"], shin)
        r_k_tmp = _joint((pelvis[0] + hip_off, pelvis[1]), pose["hip_r"], thigh)
        r_f_tmp = _joint(r_k_tmp, pose["hip_r"] + pose["knee_r"], shin)
        sole_pad = (9.5 if cartoon_style else 0.0) * scale
        lowest_sole = max(l_f_tmp[1], r_f_tmp[1]) + sole_pad
        dy_ground = _clamp(ground_y - lowest_sole, -26.0 * scale, 18.0 * scale)
        pelvis = (pelvis[0], pelvis[1] + dy_ground)

    neck = _joint(pelvis, 180.0 - pose["torso_lean"], torso_len)
    head_neck_dist = head_r * (1.28 if cartoon_style else 1.06)
    head_center = _joint(neck, 180.0 - pose["torso_lean"] * 0.55 - pose["head_tilt"], head_neck_dist)

    l_hip_pt = (pelvis[0] - hip_off, pelvis[1])
    r_hip_pt = (pelvis[0] + hip_off, pelvis[1])
    l_sh_pt = (neck[0] - sh_off, neck[1] + (8.0 * scale if cartoon_style else 0.0))
    r_sh_pt = (neck[0] + sh_off, neck[1] + (8.0 * scale if cartoon_style else 0.0))

    l_knee = _joint(l_hip_pt, pose["hip_l"], thigh)
    l_foot = _joint(l_knee, pose["hip_l"] + pose["knee_l"], shin)
    r_knee = _joint(r_hip_pt, pose["hip_r"], thigh)
    r_foot = _joint(r_knee, pose["hip_r"] + pose["knee_r"], shin)

    l_elb = _joint(l_sh_pt, pose["sh_l"], upper_arm)
    l_hand = _joint(l_elb, pose["sh_l"] + pose["elb_l"], forearm)
    r_elb = _joint(r_sh_pt, pose["sh_r"], upper_arm)
    r_hand = _joint(r_elb, pose["sh_r"] + pose["elb_r"], forearm)

    outline = (22, 20, 28) if cartoon_style else (14, 16, 22)
    rim = None if cartoon_style else (accent if is_hero else (130, 140, 162))
    rim_off = (-2.0 * facing, -2.0)

    out_cfg = outfit or {}
    limb_col = _parse_color(out_cfg.get("limb_color"), (45, 62, 102)) if cartoon_style else color
    head_col = _parse_color(out_cfg.get("head_color"), (252, 249, 244) if cartoon_style else color)
    sweater_col = _parse_color(out_cfg.get("sweater") or out_cfg.get("color"), accent if is_hero else (72, 132, 198))
    scarf_col = _parse_color(out_cfg.get("scarf"), (16, 185, 129) if is_hero else (244, 63, 94))
    shoe_col = _parse_color(out_cfg.get("shoes"), (59, 130, 246) if is_hero else (71, 85, 105))

    # Ground contact shadow + ambient occlusion + hero aura
    s_y = ground_y if shadow_y is None else shadow_y
    if s_y >= 0.0:
        lift_fade = max(0.35, 1.0 - max(0.0, s_y - ground_y) / 280.0)
        shadow_w = ((52 if cartoon_style else 58) * lift_fade) * scale
        if cartoon_style:
            is_bright_grass = s_y >= 1200.0
            outer_col = (18, 94, 48) if is_bright_grass else (54, 62, 76)
            inner_col = (12, 68, 34) if is_bright_grass else (32, 38, 48)
            draw.ellipse([base_x - shadow_w, s_y - 6, base_x + shadow_w, s_y + 11], fill=outer_col)
            draw.ellipse([base_x - shadow_w * 0.62, s_y - 3, base_x + shadow_w * 0.62, s_y + 7], fill=inner_col)
        else:
            draw.ellipse([base_x - shadow_w, s_y - 10, base_x + shadow_w, s_y + 14], fill=(16, 18, 26))
    if is_hero and not cartoon_style:
        aura_r = 88 * scale
        aura_col = (210, 56, 72) if emotion == "heartbroken" else (accent[0] // 3, accent[1] // 3, accent[2] // 3)
        if emotion == "winning":
            aura_r = (94 + 8 * math.sin(t_sec * 5.0)) * scale
            aura_col = (accent[0] // 2, accent[1] // 2, accent[2] // 2)
        draw.ellipse(
            [head_center[0] - aura_r, head_center[1] - aura_r, head_center[0] + aura_r, head_center[1] + aura_r],
            outline=aura_col,
            width=max(2, int(4 * scale)),
        )

    # Girl character subtle silhouette cue: ponytail behind head (drawn behind head/torso)
    if gender == "girl":
        sway = math.sin(t_sec * 5.0) * 5.0 * scale
        tie_x = head_center[0] - facing * head_r * 0.96
        tie_y = head_center[1] - head_r * 0.18
        tail_mid = (tie_x - facing * 22 * scale, tie_y + 22 * scale + sway * 0.5)
        tail_tip = (tie_x - facing * 34 * scale, tie_y + 52 * scale + sway)
        hair_col = (44, 34, 52) if cartoon_style else color
        _draw_capsule_limb(draw, (tie_x, tie_y), tail_mid, hair_col, outline, max(6, int(13 * scale)), rim_color=rim, rim_offset=rim_off, shading_3d=cartoon_style)
        _draw_capsule_limb(draw, tail_mid, tail_tip, hair_col, outline, max(4, int(9 * scale)), rim_color=rim, rim_offset=rim_off, shading_3d=cartoon_style)
        draw.ellipse([tie_x - 6 * scale, tie_y - 6 * scale, tie_x + 6 * scale, tie_y + 6 * scale], fill=accent, outline=outline, width=2)

    # Back leg -> denim hip bridge -> back sleeved arm -> anatomical torso/jacket -> skin neck -> front leg -> head -> front arm
    if cartoon_style:
        hip_span = max(8.0 * scale, abs(r_hip_pt[0] - l_hip_pt[0]) + 4.0 * scale)
        _draw_capsule_limb(draw, (pelvis[0] - hip_span * 0.5, pelvis[1] + 2 * scale), (pelvis[0] + hip_span * 0.5, pelvis[1] + 2 * scale), limb_col, outline, max(10, int(19 * scale)), shading_3d=True)
    for p1, p2 in [(l_hip_pt, l_knee), (l_knee, l_foot)]:
        _draw_capsule_limb(draw, p1, p2, limb_col, outline, limb_w, rim_color=rim, rim_offset=rim_off, shading_3d=cartoon_style)
    if cartoon_style:
        _draw_capsule_limb(draw, l_sh_pt, l_elb, sweater_col, outline, arm_w, shading_3d=True)
        _draw_capsule_limb(draw, l_elb, l_hand, _shade_color(sweater_col, 0.92), outline, max(6, int(arm_w * 0.88)), shading_3d=True)
        _draw_3d_sphere(draw, l_hand[0], l_hand[1], 8.5 * scale, head_col, outline, outline_w=max(2, int(2.5 * scale)))
    else:
        for p1, p2 in [(l_sh_pt, l_elb), (l_elb, l_hand)]:
            _draw_capsule_limb(draw, p1, p2, limb_col, outline, limb_w, rim_color=rim, rim_offset=rim_off)

    if gender == "girl":
        waist = (pelvis[0] * 0.65 + neck[0] * 0.35, pelvis[1] * 0.65 + neck[1] * 0.35)
        hem_y = pelvis[1] + 22 * scale
        hem_w = 34 * scale
        skirt = [
            (waist[0] - torso_w * 0.45, waist[1]),
            (waist[0] + torso_w * 0.45, waist[1]),
            (pelvis[0] + hem_w, hem_y),
            (pelvis[0] - hem_w, hem_y),
        ]
        draw.polygon(skirt, fill=sweater_col if cartoon_style else color, outline=outline)
        draw.line([(pelvis[0] - hem_w, hem_y), (pelvis[0] + hem_w, hem_y)], fill=accent, width=max(2, int(3 * scale)))

    if cartoon_style:
        # Visible anatomical skin neck leading smoothly into jacket collar
        neck_top = ((neck[0] + head_center[0]) * 0.5, (neck[1] + head_center[1]) * 0.5)
        _draw_capsule_limb(draw, neck, neck_top, head_col, outline, max(8, int(13 * scale)), shading_3d=True)
        # Sculpted tapered 3D hoodie/jacket torso (broader chest -> natural waist -> ribbed hem)
        lr = math.radians(pose["torso_lean"])
        px_u, py_u = math.cos(lr), math.sin(lr)
        sh_f, sh_b = 24.0 * scale, 22.0 * scale
        hp_f, hp_b = 18.0 * scale, 16.0 * scale
        chest_pt = (neck[0] - facing * px_u * 2.0, neck[1] + 6.0 * scale)
        body_poly = [
            (chest_pt[0] - sh_b * px_u, chest_pt[1] - sh_b * py_u),
            (chest_pt[0] + sh_f * px_u, chest_pt[1] + sh_f * py_u),
            (pelvis[0] + hp_f * px_u, pelvis[1] + hp_f * py_u),
            (pelvis[0] - hp_b * px_u, pelvis[1] - hp_b * py_u),
        ]
        draw.polygon(body_poly, fill=sweater_col, outline=outline)
        draw.line(body_poly + [body_poly[0]], fill=outline, width=max(3, int(4 * scale)))
        # Subtle 3D chest shading + center zip + ribbed collar & waist cuff
        hi_poly = [
            (chest_pt[0] - sh_b * 0.85 * px_u, chest_pt[1] - sh_b * 0.85 * py_u),
            (chest_pt[0] + 2.0 * px_u, chest_pt[1] + 2.0 * py_u),
            (pelvis[0] + 2.0 * px_u, pelvis[1] + 2.0 * py_u),
            (pelvis[0] - hp_b * 0.85 * px_u, pelvis[1] - hp_b * 0.85 * py_u),
        ]
        draw.polygon(hi_poly, fill=_shade_color(sweater_col, 1.14))
        draw.line([(chest_pt[0] + facing * 6 * scale, chest_pt[1] + 4 * scale), (pelvis[0] + facing * 6 * scale, pelvis[1] - 4 * scale)], fill=_shade_color(sweater_col, 0.72), width=max(2, int(3 * scale)))
        _draw_capsule_limb(draw, (pelvis[0] - 16 * scale * px_u, pelvis[1] - 16 * scale * py_u), (pelvis[0] + 16 * scale * px_u, pelvis[1] + 16 * scale * py_u), _shade_color(sweater_col, 0.75), outline, max(6, int(10 * scale)), shading_3d=True)
        _draw_capsule_limb(draw, (neck[0] - 14 * scale * px_u, neck[1] + 4 * scale - 14 * scale * py_u), (neck[0] + 14 * scale * px_u, neck[1] + 4 * scale + 14 * scale * py_u), scarf_col, outline, max(6, int(10 * scale)), shading_3d=True)
    else:
        _draw_capsule_limb(draw, pelvis, neck, color, outline, torso_w, rim_color=rim, rim_offset=rim_off)

    for p1, p2 in [(r_hip_pt, r_knee), (r_knee, r_foot)]:
        _draw_capsule_limb(draw, p1, p2, limb_col, outline, limb_w, rim_color=rim, rim_offset=rim_off, shading_3d=cartoon_style)

    if cartoon_style:
        # Directional rotated 3D sneakers aligned strictly to `facing` and ankle stride pitch
        shoe_hi = _shade_color(shoe_col, 1.32)
        for (fx, fy), foot_deg in ((l_foot, pose["foot_l"]), (r_foot, pose["foot_r"])):
            fr = math.radians(foot_deg)
            tx_u, ty_u = f_dir * math.cos(fr), math.sin(fr)
            nx_u, ny_u = -f_dir * math.sin(fr), math.cos(fr)
            back_p = (fx - tx_u * 11 * scale, fy - ty_u * 11 * scale)
            toe_p = (fx + tx_u * 23 * scale, fy + ty_u * 23 * scale)
            # Rounded white sneaker sole
            sole_pts = [
                (back_p[0] + nx_u * 1 * scale, back_p[1] + ny_u * 1 * scale),
                (toe_p[0] + nx_u * 1 * scale, toe_p[1] + ny_u * 1 * scale),
                (toe_p[0] + nx_u * 9.5 * scale, toe_p[1] + ny_u * 9.5 * scale),
                (back_p[0] + nx_u * 9.5 * scale, back_p[1] + ny_u * 9.5 * scale),
            ]
            draw.polygon(sole_pts, fill=(244, 247, 252), outline=outline)
            draw.line(sole_pts + [sole_pts[0]], fill=outline, width=max(2, int(2.4 * scale)))
            # Colored upper body + toe-cap highlight
            upper_pts = [
                (back_p[0] - nx_u * 7.5 * scale, back_p[1] - ny_u * 7.5 * scale),
                (fx + tx_u * 6 * scale - nx_u * 9.0 * scale, fy + ty_u * 6 * scale - ny_u * 9.0 * scale),
                (toe_p[0] - nx_u * 3.5 * scale, toe_p[1] - ny_u * 3.5 * scale),
                (toe_p[0] + nx_u * 2.5 * scale, toe_p[1] + ny_u * 2.5 * scale),
                (back_p[0] + nx_u * 2.5 * scale, back_p[1] + ny_u * 2.5 * scale),
            ]
            draw.polygon(upper_pts, fill=shoe_col, outline=outline)
            draw.line(upper_pts + [upper_pts[0]], fill=outline, width=max(2, int(2.4 * scale)))
            hp = (fx + tx_u * 6 * scale - nx_u * 4.5 * scale, fy + ty_u * 6 * scale - ny_u * 4.5 * scale)
            draw.ellipse([hp[0] - 5 * scale, hp[1] - 3 * scale, hp[0] + 5 * scale, hp[1] + 2.5 * scale], fill=shoe_hi)

    # Head with clean smooth white 3/4 side-profile sphere (no black hair cap unless explicitly requested)
    if cartoon_style:
        hx_c, hy_c = head_center[0], head_center[1]
        # Subtle side-profile nose bump projecting gently on the facing edge when turned 3/4
        if eff_turn > 0.35:
            nt = (eff_turn - 0.35) / 0.65
            n_x = hx_c + f_dir * head_r * _lerp(0.76, 0.93, nt)
            n_y = hy_c + head_r * 0.13 + gaze_dy * head_r * 0.5
            n_r = head_r * 0.14
            draw.ellipse([n_x - n_r, n_y - n_r * 0.82, n_x + n_r, n_y + n_r * 0.82], fill=head_col, outline=outline, width=max(2, int(2.5 * scale)))

        _draw_3d_sphere(draw, hx_c, hy_c, head_r, head_col, outline, outline_w=max(2, int(3 * scale)))

        # Blend clean head tone over inner half of profile nose so only the outer contour shows
        if eff_turn > 0.35:
            nt = (eff_turn - 0.35) / 0.65
            n_x = hx_c + f_dir * head_r * _lerp(0.76, 0.93, nt)
            n_y = hy_c + head_r * 0.13 + gaze_dy * head_r * 0.5
            n_r = head_r * 0.115
            draw.ellipse([n_x - n_r - 2 * scale * f_dir, n_y - n_r * 0.8, n_x + n_r * 0.55 - 2 * scale * f_dir, n_y + n_r * 0.8], fill=head_col)

        # Cheek blush: symmetric when facing camera (t=0), single near cheek when turned sideways (t->1)
        if eff_turn < 0.45:
            for sx in (-0.42, 0.42):
                cx_k = hx_c + sx * head_r * 0.86
                cy_k = hy_c + head_r * 0.30
                draw.ellipse([cx_k - 6 * scale, cy_k - 3.5 * scale, cx_k + 6 * scale, cy_k + 3.5 * scale], fill=(252, 184, 174))
        else:
            cx_k = hx_c + f_dir * head_r * _lerp(0.32, 0.06, eff_turn)
            cy_k = hy_c + head_r * 0.28
            draw.ellipse([cx_k - 6.5 * scale, cy_k - 3.6 * scale, cx_k + 6.5 * scale, cy_k + 3.6 * scale], fill=(252, 184, 174))

        # Keep head cleanly hairless by default (smooth white character style); render hair only if explicitly specified
        hair_opt = str(out_cfg.get("hair", "none")).lower().strip()
        if gender != "girl" and hair_opt not in ("none", "", "bald"):
            hair_col = _parse_color(out_cfg.get("hair_color"), (52, 38, 64))
            if f_dir > 0:
                h_start, h_end = int(_lerp(178, 145, eff_turn)), int(_lerp(362, 338, eff_turn))
            else:
                h_start, h_end = int(_lerp(178, 202, eff_turn)), int(_lerp(362, 395, eff_turn))
            draw.chord([hx_c - head_r * 1.05, hy_c - head_r * 1.11, hx_c + head_r * 1.05, hy_c + head_r * 0.72], start=h_start, end=h_end, fill=hair_col, outline=outline, width=max(2, int(2.5 * scale)))
            if eff_turn > 0.20:
                bx0 = hx_c - f_dir * head_r * 1.02
                bx1 = hx_c - f_dir * head_r * _lerp(0.56, 0.16, eff_turn)
                draw.ellipse([min(bx0, bx1), hy_c - head_r * 0.88, max(bx0, bx1), hy_c + head_r * _lerp(0.24, 0.56, eff_turn)], fill=hair_col, outline=outline, width=max(2, int(2.2 * scale)))
            fx0 = hx_c - f_dir * head_r * 0.25
            fx1 = hx_c + f_dir * head_r * _lerp(0.68, 0.88, eff_turn)
            draw.ellipse([min(fx0, fx1), hy_c - head_r * 1.06, max(fx0, fx1), hy_c - head_r * 0.54], fill=hair_col, outline=outline, width=max(2, int(2.0 * scale)))
            hl_x = hx_c - f_dir * head_r * 0.15 * eff_turn
            draw.ellipse([hl_x - head_r * 0.40, hy_c - head_r * 0.99, hl_x + head_r * 0.40, hy_c - head_r * 0.68], fill=_shade_color(hair_col, 1.28))

        # Subtle matching near-side ear cue ONLY when turned sideways (reinforces 3/4 direction without cluttering front view)
        if eff_turn >= 0.45:
            ear_x = hx_c - f_dir * head_r * _lerp(0.74, 0.52, (eff_turn - 0.45) / 0.55)
            ear_y = hy_c + head_r * 0.14
            ear_r = head_r * 0.15
            _draw_3d_sphere(draw, ear_x, ear_y, ear_r, head_col, outline, outline_w=max(2, int(2.2 * scale)))
            draw.arc([ear_x - ear_r * 0.45, ear_y - ear_r * 0.42, ear_x + ear_r * 0.45, ear_y + ear_r * 0.45], start=100 if f_dir > 0 else 280, end=270 if f_dir > 0 else 90, fill=_shade_color(head_col, 0.72), width=max(2, int(2.0 * scale)))
    else:
        if rim is not None:
            draw.ellipse(
                [
                    head_center[0] - head_r - 3 + rim_off[0],
                    head_center[1] - head_r - 3 + rim_off[1],
                    head_center[0] + head_r + 3 + rim_off[0],
                    head_center[1] + head_r + 3 + rim_off[1],
                ],
                fill=rim,
            )
        draw.ellipse(
            [
                head_center[0] - head_r - 3,
                head_center[1] - head_r - 3,
                head_center[0] + head_r + 3,
                head_center[1] + head_r + 3,
            ],
            fill=outline,
        )
        draw.ellipse(
            [
                head_center[0] - head_r,
                head_center[1] - head_r,
                head_center[0] + head_r,
                head_center[1] + head_r,
            ],
            fill=head_col,
            outline=accent if is_hero else (86, 94, 112),
            width=max(2, int(3 * scale)),
        )

    if blindfolded:
        by = head_center[1] - head_r * 0.1
        draw.rectangle(
            [head_center[0] - head_r - 2, by - 9 * scale, head_center[0] + head_r + 2, by + 9 * scale],
            fill=(230, 56, 68),
            outline=(20, 12, 16),
            width=2,
        )
    elif action == "pull_blindfold" and progress < 0.65:
        off = progress * 48 * scale
        draw.line(
            [
                (head_center[0] - head_r, head_center[1] + off),
                (r_hand[0], r_hand[1]),
            ],
            fill=(230, 56, 68),
            width=max(6, int(10 * scale)),
        )

    if not blindfolded:
        _draw_face_expression(
            draw,
            head_center,
            head_r,
            facing,
            emotion,
            t_sec,
            scale,
            head_col,
            accent,
            head_turn=eff_turn,
            gaze_dy=gaze_dy,
        )
        if cartoon_style and out_cfg.get("glasses"):
            g_col = _parse_color(out_cfg.get("glasses_color"), (239, 68, 68))
            nx_g, nw_g, fx_g, fw_g, _, _, cy_g = _face_eye_layout(head_center, head_r, f_dir, eff_turn)
            cy_g += gaze_dy * head_r
            lr = head_r * 0.24
            for ex_g, ws_g in ((nx_g, nw_g), (fx_g, fw_g)):
                rw = lr * ws_g
                draw.ellipse([ex_g - rw, cy_g - lr, ex_g + rw, cy_g + lr], outline=g_col, width=max(3, int(4 * scale)))
            left_x, right_x = (nx_g + lr * nw_g, fx_g - lr * fw_g) if f_dir > 0 else (fx_g + lr * fw_g, nx_g - lr * nw_g)
            if right_x > left_x:
                draw.line([(left_x, cy_g), (right_x, cy_g)], fill=g_col, width=max(3, int(4 * scale)))

    # Draw front sleeved arm AFTER face/head so front swing arm overlaps jacket cleanly
    if cartoon_style:
        _draw_capsule_limb(draw, r_sh_pt, r_elb, sweater_col, outline, arm_w, shading_3d=True)
        _draw_capsule_limb(draw, r_elb, r_hand, _shade_color(sweater_col, 1.05), outline, max(6, int(arm_w * 0.88)), shading_3d=True)
        _draw_3d_sphere(draw, r_hand[0], r_hand[1], 8.5 * scale, head_col, outline, outline_w=max(2, int(2.5 * scale)))
    else:
        for p1, p2 in [(r_sh_pt, r_elb), (r_elb, r_hand)]:
            _draw_capsule_limb(draw, p1, p2, limb_col, outline, limb_w, rim_color=rim, rim_offset=rim_off)

    # Hand-held props
    if prop_item in ("rock_wall", "diamonds") or action == "dig":
        handle_end = (r_hand[0] + 68 * facing * scale, r_hand[1] - 32 * scale)
        draw.line([l_hand, r_hand, handle_end], fill=(185, 145, 96), width=max(5, int(7 * scale)))
        blade_top = (handle_end[0] - 12 * facing * scale, handle_end[1] - 28 * scale)
        blade_bot = (handle_end[0] + 18 * facing * scale, handle_end[1] + 24 * scale)
        draw.line([blade_top, blade_bot], fill=(215, 228, 245), width=max(6, int(9 * scale)))
        return handle_end[0], handle_end[1], head_center[0], head_center[1]

    if prop_item == "boulder" or action == "carry":
        bx = neck[0] - 18 * facing * scale
        by = neck[1] - 58 * scale
        br = 68 * scale
        draw.ellipse([bx - br, by - br, bx + br, by + br], fill=(64, 68, 82), outline=accent, width=4)
        return bx, by, head_center[0], head_center[1]

    if prop_item == "briefcase":
        cx, cy = r_hand[0] + 8 * scale, r_hand[1] + 18 * scale
        draw.rectangle([cx - 24 * scale, cy - 16 * scale, cx + 24 * scale, cy + 16 * scale], fill=(42, 160, 96), outline=(210, 255, 225), width=2)
        return cx, cy, head_center[0], head_center[1]

    if action == "bed_phone":
        px, py = r_hand[0] + 10 * facing * scale, r_hand[1] - 18 * scale
        draw.rectangle([px - 10 * scale, py - 18 * scale, px + 10 * scale, py + 18 * scale], fill=(110, 195, 255), outline=(240, 250, 255), width=2)
        return px, py, head_center[0], head_center[1]

    if action == "give_umbrella":
        ux, uy = r_hand[0] + 24 * facing * scale, r_hand[1] - 60 * scale
        draw.line([(r_hand[0], r_hand[1] + 10 * scale), (ux, uy)], fill=(200, 206, 218), width=5)
        draw.chord([ux - 68 * scale, uy - 44 * scale, ux + 68 * scale, uy + 44 * scale], start=180, end=360, fill=(232, 68, 82), outline=(255, 220, 224), width=3)
        return ux, uy, head_center[0], head_center[1]

    if prop_item == "axe_tree" or action == "sharpen":
        axe_end = (r_hand[0] + 45 * facing * scale, r_hand[1] + 12 * scale)
        draw.line([r_hand, axe_end], fill=(170, 130, 86), width=7)
        draw.polygon(
            [
                (axe_end[0], axe_end[1] - 14),
                (axe_end[0] + 24 * facing, axe_end[1] - 6),
                (axe_end[0] + 18 * facing, axe_end[1] + 18),
            ],
            fill=(220, 230, 245),
        )
        return axe_end[0], axe_end[1], head_center[0], head_center[1]

    return r_hand[0], r_hand[1], head_center[0], head_center[1]


def _draw_environment_prop(
    draw: ImageDraw.ImageDraw,
    prop: str,
    ground_y: float,
    t_sec: float,
    progress: float,
    theme: dict[str, tuple[int, int, int]],
    y_top: float = 0.0,
    action: str = "walk",
) -> None:
    accent = theme["accent"]
    if prop in ("rock_wall", "diamonds", "brick_wall"):
        max_h = max(240.0, ground_y - y_top - 60.0)
        h1, h2, h3, h4 = [min(v, max_h) for v in (280.0, 470.0, 610.0, 650.0)]
        pts = [(740, ground_y), (760, ground_y - h1), (805, ground_y - h2), (860, ground_y - h3), (WIDTH, ground_y - h4), (WIDTH, ground_y)]
        draw.polygon(pts, fill=(44, 46, 56), outline=(88, 92, 108))
        # Masonry lines for brick_wall
        if prop == "brick_wall":
            rows = max(3, int(h3 // 70))
            for row in range(rows):
                ry = ground_y - 70 * (row + 1)
                if ry > ground_y - h3 + 20:
                    draw.line([(765, ry), (WIDTH, ry)], fill=(64, 68, 82), width=2)
        if prop == "diamonds":
            pulse = 0.65 + 0.35 * math.sin(t_sec * 5.0)
            c = (int(96 * pulse), int(224 * pulse), int(255 * pulse))
            for cx, cy in [(860, ground_y - 250), (930, ground_y - 350), (960, ground_y - 200)]:
                d = 26
                draw.polygon([(cx, cy - d), (cx + d, cy), (cx, cy + d), (cx - d, cy)], fill=c, outline=(230, 252, 255))
    elif prop == "money_stairs":
        for i in range(6):
            sx = 200 + i * 115
            sy = ground_y - (i + 1) * 44
            draw.rectangle([sx, sy, sx + 120, ground_y], fill=(38, 138, 84), outline=(120, 240, 165), width=2)
    elif prop == "stairs":
        for i in range(6):
            sx = 470 + i * 82
            sy = ground_y - (i + 1) * 56
            draw.rectangle([sx, sy, sx + 94, ground_y], fill=(46, 50, 64), outline=accent, width=2)
    elif prop == "vip_door":
        draw.rectangle([820, ground_y - 260, 960, ground_y], fill=(56, 46, 24), outline=accent, width=5)
        fnt = load_font(36, bold=True)
        draw.text((855, ground_y - 210), "VIP", font=fnt, fill=accent)
    elif prop == "mountain":
        draw.polygon([(460, ground_y), (940, ground_y - 570), (WIDTH, ground_y - 570), (WIDTH, ground_y)], fill=(38, 44, 62), outline=(92, 108, 138))
        draw.polygon([(870, ground_y - 490), (940, ground_y - 570), (1010, ground_y - 490)], fill=(235, 242, 255))
    elif prop == "blindfold_cliff":
        # City skyline silhouette + cliff drop on right
        for idx, (bx, bw, bh) in enumerate([(70, 95, 340), (185, 110, 440), (320, 90, 280), (440, 120, 390)]):
            draw.rectangle([bx, ground_y - bh, bx + bw, ground_y], fill=(22, 26, 36))
            if idx % 2 == 0:
                draw.rectangle([bx + 24, ground_y - bh + 35, bx + 44, ground_y - bh + 55], fill=(235, 68, 78))
        draw.polygon([(0, ground_y), (780, ground_y), (780, ground_y + 260), (0, ground_y + 260)], fill=(28, 30, 40))
        draw.line([(0, ground_y), (780, ground_y)], fill=(235, 68, 78), width=5)
    elif prop == "desk_books":
        draw.rectangle([470, ground_y - 125, 810, ground_y - 105], fill=(56, 48, 42), outline=(110, 96, 84), width=2)
        draw.line([(500, ground_y - 105), (500, ground_y)], fill=(56, 48, 42), width=10)
        draw.line([(780, ground_y - 105), (780, ground_y)], fill=(56, 48, 42), width=10)
        # Stack of books + green banker's lamp glow
        for b in range(4):
            draw.rectangle([670, ground_y - 125 - (b + 1) * 18, 760, ground_y - 125 - b * 18], fill=(82, 96, 120), outline=(160, 175, 200))
        draw.polygon([(580, ground_y - 235), (650, ground_y - 235), (690, ground_y - 125), (540, ground_y - 125)], fill=(48, 86, 62))
        draw.polygon([(575, ground_y - 255), (655, ground_y - 255), (665, ground_y - 230), (565, ground_y - 230)], fill=(52, 180, 108))
    elif prop == "seed_concrete":
        draw.line([(540, ground_y), (540, ground_y - 40 - 110 * progress)], fill=(96, 220, 128), width=8)
        if progress > 0.35:
            lx, ly = 540, ground_y - 40 - 110 * progress
            draw.ellipse([lx - 28, ly - 18, lx, ly + 8], fill=(96, 220, 128))
            draw.ellipse([lx, ly - 24, lx + 30, ly + 2], fill=(128, 242, 152))
    elif prop == "hourglass":
        cx, cy = 790, ground_y - 320
        draw.polygon([(cx - 60, cy - 110), (cx + 60, cy - 110), (cx, cy)], outline=accent, width=4)
        draw.polygon([(cx, cy), (cx + 60, cy + 110), (cx - 60, cy + 110)], outline=accent, width=4)
        sand_h = max(8, int(85 * (1.0 - progress)))
        draw.polygon([(cx - sand_h * 0.5, cy - sand_h), (cx + sand_h * 0.5, cy - sand_h), (cx, cy)], fill=accent)
    elif prop in ("summit", "sunbeam"):
        draw.polygon([(460, y_top + 60), (620, y_top + 60), (790, ground_y), (290, ground_y)], fill=(58, 50, 30))
        if prop == "summit":
            fx, fy = 780, ground_y - 250
            draw.line([(fx, ground_y), (fx, fy)], fill=(225, 225, 232), width=7)
            wave_off = math.sin(t_sec * 5.0) * 10
            draw.polygon([(fx, fy), (fx + 115, fy + 26 + wave_off), (fx, fy + 58)], fill=accent)
    elif prop == "streetlamp_rain":
        lx = 790
        draw.line([(lx, ground_y), (lx, ground_y - 540)], fill=(70, 76, 90), width=10)
        draw.line([(lx, ground_y - 540), (lx - 75, ground_y - 540)], fill=(70, 76, 90), width=8)
        draw.polygon([(lx - 90, ground_y - 528), (lx - 60, ground_y - 528), (lx - 20, ground_y), (lx - 220, ground_y)], fill=(48, 44, 34))
        draw.ellipse([lx - 95, ground_y - 548, lx - 55, ground_y - 520], fill=(255, 224, 130))
        # Empty bus stop bench silhouette
        draw.rectangle([160, ground_y - 75, 340, ground_y - 60], fill=(48, 54, 66))
        draw.line([(180, ground_y - 60), (180, ground_y)], fill=(48, 54, 66), width=8)
        draw.line([(320, ground_y - 60), (320, ground_y)], fill=(48, 54, 66), width=8)
    elif prop == "classroom_desk":
        # Chalkboard background + exam desk
        draw.rectangle([140, ground_y - 560, 940, ground_y - 240], fill=(26, 52, 42), outline=(120, 92, 62), width=10)
        fnt_f = load_font(120, bold=True)
        draw.text((490, ground_y - 470), "F", font=fnt_f, fill=(235, 68, 78))
        draw.rectangle([400, ground_y - 120, 680, ground_y - 100], fill=(82, 70, 58))
        draw.line([(425, ground_y - 100), (425, ground_y)], fill=(82, 70, 58), width=10)
        draw.line([(655, ground_y - 100), (655, ground_y)], fill=(82, 70, 58), width=10)
    elif prop == "gym_bar":
        # Glowing overhead pull-up rig
        draw.line([(240, ground_y), (240, ground_y - 470)], fill=(70, 74, 86), width=12)
        draw.line([(840, ground_y), (840, ground_y - 470)], fill=(70, 74, 86), width=12)
        draw.line([(240, ground_y - 470), (840, ground_y - 470)], fill=accent, width=10)
    elif prop == "bed_lamp":
        # Cozy night window + bed + lamp
        draw.rectangle([170, ground_y - 480, 410, ground_y - 260], fill=(20, 30, 54), outline=(72, 82, 106), width=5)
        draw.line([(290, ground_y - 480), (290, ground_y - 260)], fill=(72, 82, 106), width=4)
        draw.line([(170, ground_y - 370), (410, ground_y - 370)], fill=(72, 82, 106), width=4)
        draw.rounded_rectangle([310, ground_y - 135, 770, ground_y - 40], radius=16, fill=(46, 56, 78), outline=(92, 106, 134), width=3)
        draw.rectangle([320, ground_y - 40, 345, ground_y], fill=(64, 52, 42))
        draw.rectangle([735, ground_y - 40, 760, ground_y], fill=(64, 52, 42))
    elif prop == "rooftop_sunrise":
        # Warm glowing sun dome behind city skyline
        draw.ellipse([360, ground_y - 320, 720, ground_y + 40], fill=(180, 105, 48))
        draw.ellipse([410, ground_y - 270, 670, ground_y - 10], fill=(255, 196, 86))
        for bx, bw, bh in [(60, 140, 160), (210, 130, 210), (740, 150, 190), (900, 140, 140)]:
            draw.rectangle([bx, ground_y - bh, bx + bw, ground_y], fill=(22, 24, 34))
        draw.rectangle([0, ground_y - 20, WIDTH, ground_y], fill=(38, 40, 52))
    elif prop == "heart_break":
        # Suspended glowing heart that splits with jagged lightning crack and shards
        cx, cy = 540.0, ground_y - 620.0
        beat = 1.0 + (0.08 * abs(math.sin(t_sec * 6.5)) if progress < 0.35 else 0.0)
        crack_t = _clamp((progress - 0.30) / 0.35, 0.0, 1.0)
        split = 24.0 * _ease_in_out(crack_t)
        hr = 54.0 * beat
        l_col = (232, 54, 74) if crack_t < 0.7 else (150, 44, 62)
        for sign in (-1, 1):
            ox = cx + sign * split
            draw.ellipse([ox - (hr if sign < 0 else hr * 0.25), cy - hr * 0.55, ox + (hr * 0.25 if sign < 0 else hr), cy + hr * 0.45], fill=l_col)
            tri = [(ox - hr * 0.85, cy + hr * 0.05), (ox, cy + hr * 1.15), (ox, cy - hr * 0.1)] if sign < 0 else [(ox + hr * 0.85, cy + hr * 0.05), (ox, cy + hr * 1.15), (ox, cy - hr * 0.1)]
            draw.polygon(tri, fill=l_col)
        if crack_t > 0.05:
            bolt = [(cx - 4, cy - hr * 0.5), (cx + 12, cy - hr * 0.1), (cx - 10, cy + hr * 0.35), (cx + 4, cy + hr * 1.15)]
            draw.line(bolt, fill=(255, 224, 150), width=4)
            # Falling ember heart shards
            for s_idx in range(5):
                sy = cy + hr * 0.5 + crack_t * (140.0 + s_idx * 42.0)
                sx = cx + (s_idx - 2) * (22.0 + crack_t * 28.0)
                draw.polygon([(sx, sy - 8), (sx + 8, sy), (sx, sy + 8), (sx - 8, sy)], fill=(255, 118, 128))
    elif prop == "light_bulb":
        # Menlo Park lab table + vintage glass incandescent bulb on brass stand
        bx, by = 740, ground_y - 120
        draw.rectangle([575, ground_y - 120, 910, ground_y - 100], fill=(64, 52, 42), outline=(120, 96, 74), width=2)
        draw.line([(605, ground_y - 100), (605, ground_y)], fill=(64, 52, 42), width=10)
        draw.line([(880, ground_y - 100), (880, ground_y)], fill=(64, 52, 42), width=10)
        # Brass stand & screw socket
        draw.rectangle([bx - 28, by - 12, bx + 28, by], fill=(142, 114, 56))
        draw.line([(bx, by - 12), (bx, by - 140)], fill=(168, 136, 68), width=8)
        cx, cy = bx, by - 215
        br = 68
        is_lit = action in ("breakthrough", "celebrate", "stand_tall")
        if is_lit:
            draw.ellipse([cx - br, cy - br, cx + br, cy + br], fill=(78, 66, 36), outline=(255, 224, 128), width=5)
            # Radiant glowing filament arch
            draw.line([(cx - 18, cy + 48), (cx - 12, cy - 12), (cx, cy + 10), (cx + 12, cy - 12), (cx + 18, cy + 48)], fill=(255, 250, 215), width=6)
        else:
            flicker = 1.0 if math.sin(t_sec * 18.0) > -0.1 else 0.25
            draw.ellipse([cx - br, cy - br, cx + br, cy + br], fill=(32, 36, 48), outline=(120, 132, 154), width=4)
            f_col = (int(245 * flicker), int(105 * flicker), int(58 * flicker))
            draw.line([(cx - 18, cy + 48), (cx - 12, cy - 8), (cx, cy + 12), (cx + 12, cy - 8), (cx + 18, cy + 48)], fill=f_col, width=4)
        draw.rectangle([cx - 24, cy + br - 10, cx + 24, cy + br + 18], fill=(156, 132, 74), outline=(90, 74, 42), width=2)
    elif prop == "radium_lab":
        # Chemistry workbench shifted cleanly right + beaker + glowing Erlenmeyer flask
        draw.rectangle([595, ground_y - 125, 965, ground_y - 105], fill=(64, 52, 42), outline=(120, 96, 74), width=2)
        draw.line([(625, ground_y - 105), (625, ground_y)], fill=(64, 52, 42), width=10)
        draw.line([(935, ground_y - 105), (935, ground_y)], fill=(64, 52, 42), width=10)
        # Glass beaker on left side of lab bench
        draw.rectangle([635, ground_y - 195, 690, ground_y - 125], fill=(24, 38, 48), outline=(140, 195, 215), width=3)
        draw.rectangle([638, ground_y - 162, 687, ground_y - 127], fill=(38, 178, 172))
        # Erlenmeyer flask on right side of bench
        fx, fy = 795, ground_y - 125
        is_bright = action in ("breakthrough", "celebrate", "stand_tall")
        pulse = (0.85 + 0.15 * math.sin(t_sec * 5.0)) if is_bright else (0.55 + 0.25 * math.sin(t_sec * 3.5))
        liq_col = (int(48 * pulse), int(245 * pulse), int(218 * pulse))
        flask_pts = [(fx - 64, fy), (fx + 64, fy), (fx + 20, fy - 115), (fx + 20, fy - 165), (fx - 20, fy - 165), (fx - 20, fy - 115)]
        draw.polygon(flask_pts, fill=(22, 34, 46), outline=(170, 232, 240), width=4)
        liq_pts = [(fx - 58, fy - 3), (fx + 58, fy - 3), (fx + 32, fy - 76), (fx - 32, fy - 76)]
        draw.polygon(liq_pts, fill=liq_col)
        draw.rounded_rectangle([fx - 27, fy - 175, fx + 27, fy - 162], radius=5, fill=(140, 190, 210), outline=(210, 245, 252), width=2)
        for b_idx in range(4):
            by_off = ((t_sec * 42.0 + b_idx * 24.0) % 92.0) + 12.0
            bx_off = math.sin(t_sec * 3.2 + b_idx * 1.7) * 14.0
            br = 5 + (b_idx % 2) * 3
            draw.ellipse([fx + bx_off - br, fy - by_off - br, fx + bx_off + br, fy - by_off + br], fill=(175, 255, 245))
    elif prop == "silicon_chip":
        # Tech workbench shifted right for clean breathing room + elevated GPU silicon die
        draw.rectangle([600, ground_y - 125, 985, ground_y - 105], fill=(42, 46, 58), outline=(96, 108, 128), width=2)
        draw.line([(630, ground_y - 105), (630, ground_y)], fill=(48, 52, 66), width=10)
        draw.line([(955, ground_y - 105), (955, ground_y)], fill=(48, 52, 66), width=10)
        cx, cy = 795, ground_y - 225
        draw.rectangle([715, ground_y - 155, 875, ground_y - 125], fill=(26, 36, 48), outline=(88, 112, 138), width=3)
        draw.line([(cx, ground_y - 155), (cx, cy + 80)], fill=(96, 110, 134), width=10)
        is_crisis = action in ("kneel", "fall", "bow")
        trace_col = (240, 82, 92) if is_crisis else (52, 232, 168)
        pin_col = (224, 184, 78)
        pkg_half, die_half = 80, 44
        # Gold contact pins around all four substrate edges
        for p_idx in range(-2, 3):
            off = p_idx * 26
            draw.line([(cx + off, cy - pkg_half - 16), (cx + off, cy - pkg_half)], fill=pin_col, width=5)
            draw.line([(cx + off, cy + pkg_half), (cx + off, cy + pkg_half + 16)], fill=pin_col, width=5)
            draw.line([(cx - pkg_half - 16, cy + off), (cx - pkg_half, cy + off)], fill=pin_col, width=5)
            draw.line([(cx + pkg_half, cy + off), (cx + pkg_half + 16, cy + off)], fill=pin_col, width=5)
        draw.rounded_rectangle([cx - pkg_half, cy - pkg_half, cx + pkg_half, cy + pkg_half], radius=12, fill=(24, 34, 42), outline=trace_col, width=4)
        for p_idx in (-2, 0, 2):
            off = p_idx * 22
            draw.line([(cx + off, cy - pkg_half + 6), (cx + off, cy - die_half)], fill=trace_col, width=2)
            draw.line([(cx + off, cy + die_half), (cx + off, cy + pkg_half - 6)], fill=trace_col, width=2)
            draw.line([(cx - pkg_half + 6, cy + off), (cx - die_half, cy + off)], fill=trace_col, width=2)
            draw.line([(cx + die_half, cy + off), (cx + pkg_half - 6, cy + off)], fill=trace_col, width=2)
        die_fill = (82, 26, 34) if is_crisis else (28, 84, 68)
        draw.rounded_rectangle([cx - die_half, cy - die_half, cx + die_half, cy + die_half], radius=8, fill=die_fill, outline=(228, 245, 250), width=3)
        if is_crisis:
            draw.line([(cx - 32, cy - 28), (cx - 6, cy - 4), (cx + 12, cy - 16), (cx + 34, cy + 30)], fill=(255, 138, 118), width=4)
        else:
            pulse_r = 12 + 4 * math.sin(t_sec * 6.0)
            draw.ellipse([cx - pulse_r, cy - pulse_r, cx + pulse_r, cy + pulse_r], fill=(120, 255, 208))
    elif prop == "goal_steps":
        # Sheer golden goal cliff on the right with gleaming 3D Trophy at peak (y = ground_y - 340)
        peak_y = ground_y - 340.0
        cliff_x0, cliff_x1 = 755.0, WIDTH - 40.0
        draw.rounded_rectangle([cliff_x0 + 8, peak_y + 8, cliff_x1 + 8, ground_y + 6], radius=12, fill=(44, 52, 68))
        draw.rounded_rectangle([cliff_x0, peak_y, cliff_x1, ground_y], radius=12, fill=(108, 122, 146), outline=(36, 44, 58), width=4)
        draw.rounded_rectangle([cliff_x0 - 6, peak_y - 12, cliff_x1 + 6, peak_y + 18], radius=10, fill=(34, 197, 94), outline=(22, 101, 52), width=3)

        # Glowing 3D Golden Trophy sitting cleanly on the right side of peak
        tx, ty = 936.0, peak_y - 12.0
        pulse_t = 0.8 + 0.2 * math.sin(t_sec * 3.5)
        draw.ellipse([tx - 54 * pulse_t, ty - 92 * pulse_t, tx + 54 * pulse_t, ty + 10], fill=(254, 240, 138))
        draw.polygon([(tx - 32, ty - 76), (tx + 32, ty - 76), (tx + 18, ty - 34), (tx - 18, ty - 34)], fill=(250, 204, 21), outline=(146, 92, 14), width=3)
        draw.arc([tx - 44, ty - 72, tx - 14, ty - 42], start=90, end=270, fill=(234, 179, 8), width=5)
        draw.arc([tx + 14, ty - 72, tx + 44, ty - 42], start=270, end=90, fill=(234, 179, 8), width=5)
        draw.rectangle([tx - 7, ty - 34, tx + 7, ty - 14], fill=(234, 179, 8))
        draw.rounded_rectangle([tx - 24, ty - 14, tx + 24, ty], radius=5, fill=(161, 98, 7), outline=(92, 54, 12), width=2)

        # Smoothly rising 3D colorful step blocks bridging ground to peak
        step_cols = [(245, 158, 11), (56, 189, 248), (168, 85, 247), (16, 185, 129), (249, 115, 22)]
        step_xs = [(250.0, 352.0), (352.0, 454.0), (454.0, 556.0), (556.0, 658.0), (658.0, 760.0)]
        step_tops = [ground_y - 55.0, ground_y - 112.0, ground_y - 169.0, ground_y - 226.0, ground_y - 283.0]
        if action in ("climb", "walk", "study"):
            step_starts = (0.00, 0.20, 0.40, 0.60, 2.0)  # First 4 steps rise cleanly in sequence
        elif action in ("celebrate", "stand_tall", "breakthrough"):
            step_starts = (-1.0, -1.0, -1.0, -1.0, 0.02)  # Steps 1-4 already built; Step 5 locks in
        else:
            step_starts = (2.0, 2.0, 2.0, 2.0, 2.0)  # Empty sheer wall when trying one big jump

        for si in range(5):
            st_t = step_starts[si]
            if progress < st_t:
                continue
            amt = 1.0 if st_t < 0 else _ease_in_out(_clamp((progress - st_t) / 0.14, 0.0, 1.0))
            if amt <= 0.02:
                continue
            sx0, sx1 = step_xs[si]
            sy_top = _lerp(ground_y, step_tops[si], amt)
            step_h = ground_y - sy_top
            if step_h < 8.0:
                continue
            rad = max(2, min(8, int(step_h * 0.45)))
            col = step_cols[si]
            sh_col = _shade_color(col, 0.65)
            hi_col = _shade_color(col, 1.25)
            draw.rounded_rectangle([sx0 + 6, sy_top + 6, sx1 + 6, ground_y + 4], radius=rad, fill=sh_col)
            draw.rounded_rectangle([sx0, sy_top, sx1, ground_y], radius=rad, fill=col, outline=(32, 36, 48), width=3)
            if step_h >= 16.0:
                draw.line([(sx0 + 8, sy_top + 6), (sx1 - 8, sy_top + 6)], fill=hi_col, width=4)


def _draw_translucent_lighting(
    frame: Image.Image,
    prop: str,
    ground_y: float,
    t_sec: float,
    theme: dict[str, tuple[int, int, int]],
    action: str = "walk",
) -> Image.Image:
    """Composite translucent polygonal lamp cones and volumetric beams in RGBA before RGB conversion."""
    if prop not in ("streetlamp_rain", "desk_books", "summit", "sunbeam", "rooftop_sunrise", "light_bulb", "radium_lab", "silicon_chip", "goal_steps"):
        return frame

    overlay = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    odraw = ImageDraw.Draw(overlay)
    glow = theme["glow"]
    flicker = 0.88 + 0.12 * math.sin(t_sec * 11.0)

    if prop == "streetlamp_rain":
        lx = 790
        a1 = int(56 * flicker)
        a2 = int(34 * flicker)
        odraw.polygon([(lx - 90, ground_y - 528), (lx - 60, ground_y - 528), (lx + 10, ground_y), (lx - 260, ground_y)], fill=(255, 218, 130, a1))
        odraw.polygon([(lx - 82, ground_y - 528), (lx - 68, ground_y - 528), (lx - 35, ground_y), (lx - 170, ground_y)], fill=(255, 240, 185, a2))
    elif prop == "desk_books":
        odraw.polygon([(580, ground_y - 235), (650, ground_y - 235), (725, ground_y - 95), (505, ground_y - 95)], fill=(120, 238, 162, 54))
    elif prop == "light_bulb":
        cx, cy = 740, ground_y - 335
        if action in ("breakthrough", "celebrate", "stand_tall"):
            for rad, alpha in ((460, 28), (300, 48), (170, 82)):
                odraw.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], fill=(255, 224, 118, alpha))
        else:
            fa = int(38 * (0.45 + 0.55 * max(0.0, math.sin(t_sec * 14.0))))
            odraw.ellipse([cx - 140, cy - 140, cx + 140, cy + 140], fill=(255, 112, 68, fa))
    elif prop == "radium_lab":
        cx, cy = 795, ground_y - 200
        boost = 1.35 if action in ("breakthrough", "celebrate", "stand_tall") else 0.85
        for rad, alpha in ((340, int(24 * boost)), (220, int(44 * boost)), (120, int(74 * boost))):
            odraw.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], fill=(64, 248, 224, min(140, alpha)))
    elif prop == "silicon_chip":
        cx, cy = 795, ground_y - 225
        is_crisis = action in ("kneel", "fall", "bow")
        col = (255, 68, 82) if is_crisis else (56, 245, 178)
        for rad, alpha in ((310, 24), (195, 46), (110, 76)):
            odraw.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], fill=(col[0], col[1], col[2], alpha))
    elif prop == "goal_steps":
        tx, ty = 936, ground_y - 385
        for rad, alpha in ((220, 24), (130, 44)):
            odraw.ellipse([tx - rad, ty - rad, tx + rad, ty + rad], fill=(254, 240, 138, alpha))
    else:
        odraw.polygon([(440, 40), (640, 40), (850, ground_y), (230, ground_y)], fill=(glow[0], glow[1], glow[2], 42))

    return Image.alpha_composite(frame.convert("RGBA"), overlay).convert("RGB")


def _draw_quote_card(
    frame: Image.Image,
    quote_card: dict[str, Any],
    progress: float,
    accent: tuple[int, int, int],
) -> Image.Image:
    """Render a theatrical dark-cinema italic serif movie-ending quote card with radial vignette."""
    fade = min(_clamp(progress * 4.5, 0.0, 1.0), _clamp((1.0 - progress) * 6.0 + 0.65, 0.0, 1.0))
    settle = int((1.0 - _ease_in_out(_clamp(progress * 2.8, 0.0, 1.0))) * 14)

    # Smooth theatrical radial spotlight vignette fading to pure cinema black
    gw, gh = WIDTH // 8, HEIGHT // 8
    yy, xx = np.mgrid[0:gh, 0:gw].astype(np.float32)
    dx = (xx - gw * 0.5) / (gw * 0.56)
    dy = (yy - gh * 0.48) / (gh * 0.38)
    dist2 = dx * dx + dy * dy
    spot = np.exp(-dist2 * 1.65)[..., None]
    base_rgb = np.array([4.0, 5.0, 8.0], dtype=np.float32)
    spot_rgb = np.array(
        [10.0 + accent[0] * 0.06, 12.0 + accent[1] * 0.06, 18.0 + accent[2] * 0.07],
        dtype=np.float32,
    )
    bg_arr = np.clip(base_rgb + spot_rgb * spot * (0.45 + 0.55 * fade), 0, 255).astype(np.uint8)
    card = Image.fromarray(bg_arr, mode="RGB").resize((WIDTH, HEIGHT), Image.Resampling.BICUBIC)
    cdraw = ImageDraw.Draw(card)

    quote_text = str(quote_card.get("text", "")).strip()
    author_text = str(quote_card.get("author", "")).strip().upper()
    label_text = str(quote_card.get("label") or quote_card.get("kicker") or "").strip().upper()

    # Subtle theatrical cinema top & bottom matte rules with centered diamond ornament
    dim_acc = (int(accent[0] * fade * 0.42), int(accent[1] * fade * 0.42), int(accent[2] * fade * 0.42))
    bright_acc = (int(accent[0] * fade), int(accent[1] * fade), int(accent[2] * fade))
    for ry in (300, HEIGHT - 320):
        cdraw.line([(120, ry), (WIDTH // 2 - 22, ry)], fill=dim_acc, width=2)
        cdraw.line([(WIDTH // 2 + 22, ry), (WIDTH - 120, ry)], fill=dim_acc, width=2)
        cx_d = WIDTH // 2
        cdraw.polygon([(cx_d, ry - 7), (cx_d + 7, ry), (cx_d, ry + 7), (cx_d - 7, ry)], fill=dim_acc)

    if quote_text:
        q_font = load_font(56, bold=False, serif_italic=True)
        lines = _wrap_text(cdraw, f"“{quote_text}”", q_font, WIDTH - 190)[:5]
        line_h = 78
        total_h = len(lines) * line_h
        y_start = (HEIGHT - total_h) // 2 - 36 + settle

        if label_text:
            lbl_font = load_font(26, bold=True)
            spaced_lbl = " ".join(label_text) if len(label_text) <= 18 else label_text
            lw = cdraw.textbbox((0, 0), spaced_lbl, font=lbl_font)[2]
            cdraw.text(((WIDTH - lw) // 2, y_start - 72), spaced_lbl, font=lbl_font, fill=bright_acc)
        else:
            mark_font = load_font(120, bold=False, serif_italic=True)
            mw = cdraw.textbbox((0, 0), "“", font=mark_font)[2]
            mark_col = (int(accent[0] * fade * 0.30), int(accent[1] * fade * 0.30), int(accent[2] * fade * 0.30))
            cdraw.text(((WIDTH - mw) // 2, y_start - 110), "“", font=mark_font, fill=mark_col)

        txt_col = (int(248 * fade), int(248 * fade), int(252 * fade))
        sh_col = (2, 3, 6)
        y = y_start
        for ln in lines:
            tw = cdraw.textbbox((0, 0), ln, font=q_font)[2]
            qx = (WIDTH - tw) // 2
            cdraw.text((qx + 2, y + 3), ln, font=q_font, fill=sh_col)
            cdraw.text((qx, y), ln, font=q_font, fill=txt_col)
            y += line_h

        rule_y = y + 32
        cdraw.line([(WIDTH // 2 - 90, rule_y), (WIDTH // 2 - 14, rule_y)], fill=bright_acc, width=3)
        cdraw.polygon([(WIDTH // 2, rule_y - 5), (WIDTH // 2 + 5, rule_y), (WIDTH // 2, rule_y + 5), (WIDTH // 2 - 5, rule_y)], fill=bright_acc)
        cdraw.line([(WIDTH // 2 + 14, rule_y), (WIDTH // 2 + 90, rule_y)], fill=bright_acc, width=3)

        if author_text:
            a_font = load_font(30, bold=True)
            credit = f"—  {author_text}" if not author_text.startswith(("—", "-")) else author_text
            aw = cdraw.textbbox((0, 0), credit, font=a_font)[2]
            cdraw.text(((WIDTH - aw) // 2, rule_y + 30), credit, font=a_font, fill=bright_acc)

    return card


def _draw_thermometer_hud(
    frame: Image.Image,
    thermometer: dict[str, Any],
    progress: float,
    t_sec: float,
    theme: dict[str, tuple[int, int, int]],
) -> Image.Image:
    """Draw a sleek vertical glowing emotional/energy thermometer HUD gauge on left edge."""
    overlay = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    odraw = ImageDraw.Draw(overlay)

    lbl = str(thermometer.get("label", "FOCUS")).upper()[:14]
    start_val = float(thermometer.get("start", 20))
    end_val = float(thermometer.get("end", 95))
    val = _clamp(_lerp(start_val, end_val, _ease_in_out(progress)), 0.0, 100.0)
    tone = str(thermometer.get("color", "gold")).lower()
    fill_rgb = (238, 62, 78) if tone == "red" else (78, 178, 255) if tone == "blue" else theme["accent"]

    x0, x1 = 76, 114
    y0, y1 = 440, 880
    odraw.rounded_rectangle([x0 - 16, y0 - 66, x1 + 98, y1 + 70], radius=22, fill=(10, 12, 18, 165), outline=(92, 98, 118, 180), width=2)
    odraw.rounded_rectangle([x0, y0, x1, y1], radius=19, fill=(22, 26, 36, 220), outline=(140, 148, 172, 210), width=3)

    fill_h = int((y1 - y0 - 12) * (val / 100.0))
    if fill_h > 4:
        pulse = int(20 * math.sin(t_sec * 6.0))
        bar_col = (min(255, max(0, fill_rgb[0] + pulse)), min(255, max(0, fill_rgb[1] + pulse // 2)), fill_rgb[2], 235)
        odraw.rounded_rectangle([x0 + 6, y1 - 6 - fill_h, x1 - 6, y1 - 6], radius=13, fill=bar_col)

    if val > 80.0 and tone == "red":
        odraw.line([(x0 + 4, y0 + 55), (x1 - 4, y0 + 82), (x0 + 10, y0 + 115)], fill=(255, 240, 190, 230), width=3)

    fnt_pct = load_font(34, bold=True)
    fnt_lbl = load_font(22, bold=True)
    odraw.text((x0 + 46, y0 + (y1 - y0) // 2 - 22), f"{int(round(val))}%", font=fnt_pct, fill=(fill_rgb[0], fill_rgb[1], fill_rgb[2], 255))
    odraw.text((x0 - 4, y0 - 44), lbl, font=fnt_lbl, fill=(236, 240, 248, 240))

    return Image.alpha_composite(frame.convert("RGBA"), overlay).convert("RGB")


def _draw_weather_and_particles(
    draw: ImageDraw.ImageDraw,
    t_sec: float,
    theme: dict[str, tuple[int, int, int]],
    weather: str,
    burst_origin: tuple[float, float] | None = None,
) -> None:
    glow = theme["glow"]
    # Ambient floating embers
    for idx in range(20):
        seed_x = (idx * 197 + 43) % WIDTH
        speed = 28.0 + (idx % 5) * 14.0
        px = (seed_x + math.sin(t_sec * 1.1 + idx) * 24.0) % WIDTH
        py = HEIGHT - ((t_sec * speed + idx * 93) % HEIGHT)
        r = 2.0 + (idx % 3) * 1.3
        draw.ellipse([px - r, py - r, px + r, py + r], fill=glow)

    if weather == "rain":
        for idx in range(48):
            rx = (idx * 113 + int(t_sec * 170)) % WIDTH
            ry = (idx * 179 + int(t_sec * 820)) % HEIGHT
            draw.line([(rx, ry), (rx - 14, ry + 42)], fill=(120, 145, 180), width=2)
    elif weather == "confetti":
        palette = [(255, 210, 88), (96, 220, 148), (110, 195, 255), (255, 105, 120)]
        for idx in range(32):
            cx = (idx * 157 + int(math.sin(t_sec * 1.4 + idx) * 35)) % WIDTH
            cy = (idx * 131 + int(t_sec * 220)) % HEIGHT
            col = palette[idx % len(palette)]
            draw.rectangle([cx, cy, cx + 12, cy + 7], fill=col)
    elif weather == "coins":
        for idx in range(18):
            cx = (idx * 193 + int(math.sin(t_sec * 1.5 + idx) * 32)) % (WIDTH - 80) + 40
            cy = (idx * 167 + int(t_sec * 195)) % (HEIGHT - 120)
            rx = max(6, int(abs(math.cos(t_sec * 2.4 + idx)) * 22))
            ry = 22
            draw.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=(250, 204, 21), outline=(146, 92, 14), width=3)
            if rx > 10:
                draw.ellipse([cx - rx * 0.55, cy - ry * 0.55, cx + rx * 0.55, cy + ry * 0.55], outline=(254, 240, 138), width=2)

    if burst_origin is not None:
        bx, by = burst_origin
        for idx in range(10):
            ang = (idx / 10.0) * math.tau + t_sec * 1.9
            dist = ((t_sec * 125.0 + idx * 13.0) % 86.0) + 12.0
            sx = bx + math.cos(ang) * dist
            sy = by + math.sin(ang) * dist
            draw.ellipse([sx - 4, sy - 4, sx + 4, sy + 4], fill=(255, 240, 160))


def _wrap_text(draw: ImageDraw.ImageDraw, text: str, font: FontType, max_width: int) -> list[str]:
    words = text.split()
    lines: list[str] = []
    cur = ""
    for w in words:
        trial = f"{cur} {w}".strip()
        bbox = draw.textbbox((0, 0), trial, font=font)
        if bbox[2] - bbox[0] <= max_width or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def _draw_concept_label(
    draw: ImageDraw.ImageDraw,
    label: str,
    cx: float,
    y: float,
    color: tuple[int, int, int] = (248, 250, 255),
) -> None:
    if not label:
        return
    spaced = " ".join(label.upper()) if len(label) <= 14 else label.upper()
    fnt = load_font(38, bold=True)
    bbox = draw.textbbox((0, 0), spaced, font=fnt)
    tw = bbox[2] - bbox[0]
    x = _clamp(cx - tw * 0.5, 48, WIDTH - tw - 48)
    draw.text((x + 2, y + 2), spaced, font=fnt, fill=(0, 0, 0))
    draw.text((x, y), spaced, font=fnt, fill=color)


def _draw_speech_bubble(
    draw: ImageDraw.ImageDraw,
    text: str,
    head_x: float,
    head_y: float,
) -> None:
    if not text:
        return
    fnt = load_font(36, bold=True)
    lines = _wrap_text(draw, text.upper(), fnt, 680)[:3]
    widths = [draw.textbbox((0, 0), ln, font=fnt)[2] for ln in lines]
    box_w = max(widths) + 56
    box_h = len(lines) * 48 + 36
    bx = _clamp(head_x - box_w * 0.5, 60, WIDTH - box_w - 60)
    by = max(140.0, head_y - box_h - 118)

    draw.rounded_rectangle(
        [bx, by, bx + box_w, by + box_h],
        radius=22,
        fill=(22, 26, 36),
        outline=(240, 244, 252),
        width=4,
    )
    tail_x = _clamp(head_x, bx + 40, bx + box_w - 40)
    draw.polygon(
        [(tail_x - 14, by + box_h), (tail_x + 14, by + box_h), (tail_x, by + box_h + 24)],
        fill=(22, 26, 36),
        outline=(240, 244, 252),
    )

    ty = by + 18
    for ln in lines:
        lw = draw.textbbox((0, 0), ln, font=fnt)[2]
        draw.text((bx + (box_w - lw) * 0.5, ty), ln, font=fnt, fill=(255, 255, 255))
        ty += 48


def _draw_cartoon_backdrop(
    draw: ImageDraw.ImageDraw,
    backdrop: str,
    ground_y: float,
    t_sec: float,
    progress: float,
    theme: dict[str, tuple[int, int, int]],
    weather: str,
) -> None:
    """Render colorful 3D-toon room, meadow, or stage backdrops behind characters."""
    if backdrop in ("cozy_room", "tech_office"):
        wainscot_y = int(ground_y - 285)
        draw.rectangle([0, wainscot_y, WIDTH, int(ground_y)], fill=(192, 114, 52), outline=(92, 50, 24), width=4)
        for px in range(60, WIDTH, 90):
            draw.line([(px, wainscot_y), (px, int(ground_y))], fill=(154, 84, 34), width=4)
        draw.rectangle([0, int(ground_y), WIDTH, HEIGHT], fill=theme["ground"])
        for py in range(int(ground_y) + 55, HEIGHT, 65):
            draw.line([(0, py), (WIDTH, py)], fill=(148, 78, 28), width=3)
        for idx, py in enumerate(range(int(ground_y), HEIGHT, 65)):
            off = (idx % 2) * 110
            for px in range(off, WIDTH, 220):
                draw.line([(px, py), (px, min(HEIGHT, py + 65))], fill=(148, 78, 28), width=3)
        draw.line([(0, int(ground_y)), (WIDTH, int(ground_y))], fill=(62, 34, 18), width=6)

        is_storm = weather == "rain"
        sky_col = (28, 44, 78) if is_storm else (255, 198, 134)
        wx0, wy0, wx1, wy1 = 310, 140, 770, 355
        draw.rounded_rectangle([wx0 - 12, wy0 - 12, wx1 + 12, wy1 + 12], radius=14, fill=(138, 76, 36), outline=(42, 24, 14), width=5)
        draw.rectangle([wx0, wy0, wx1, wy1], fill=sky_col)
        if not is_storm:
            sun_drift = math.sin(t_sec * 0.9) * 8.0
            draw.ellipse([590 + sun_drift, 235, 675 + sun_drift, 320], fill=(255, 244, 168))
            draw.polygon([(wx0, wy1), (420, 285), (520, wy1)], fill=(116, 178, 128))
            draw.polygon([(500, wy1), (630, 275), (wx1, wy1)], fill=(86, 154, 108))
        else:
            draw.ellipse([610 + math.sin(t_sec * 0.7) * 5.0, 235, 670 + math.sin(t_sec * 0.7) * 5.0, 295], fill=(224, 236, 255))
        draw.line([(540, wy0), (540, wy1)], fill=(138, 76, 36), width=8)
        draw.line([(wx0, 255), (wx1, 255)], fill=(138, 76, 36), width=8)

        pts = [(x, 372 + int(math.sin((x / WIDTH) * math.pi * 3.0 + t_sec * 1.4) * 16)) for x in range(80, WIDTH - 60, 40)]
        draw.line(pts, fill=(32, 36, 44), width=4)
        bulb_cols = [(250, 204, 21), (56, 249, 255), (244, 114, 182), (74, 222, 128)]
        for bi, (bx, by) in enumerate(pts[1::2]):
            col = bulb_cols[bi % len(bulb_cols)]
            br = 9.0 + 3.0 * math.sin(t_sec * 3.2 + bi * 1.1)
            draw.ellipse([bx - br, by - br + 6, bx + br, by + br + 6], fill=col, outline=(24, 26, 34), width=2)

        draw.polygon([(70, ground_y - 105), (170, ground_y - 105), (154, ground_y), (86, ground_y)], fill=(214, 112, 48), outline=(32, 24, 18), width=4)
        sway_leaf = math.sin(t_sec * 1.8) * 5.0
        for lx, ly, rx, ry in [(95 + sway_leaf * 0.7, ground_y - 155, 22, 52), (125 + sway_leaf, ground_y - 185, 24, 72), (152 + sway_leaf * 0.8, ground_y - 150, 20, 48)]:
            draw.ellipse([lx - rx, ly - ry, lx + rx, ly + ry], fill=(46, 194, 102), outline=(24, 76, 42), width=4)
        draw.rounded_rectangle([885, ground_y - 115, 1025, ground_y], radius=10, fill=(176, 106, 52), outline=(38, 24, 16), width=4)
        draw.rounded_rectangle([912, ground_y - 185, 998, ground_y - 115], radius=10, fill=(59, 130, 246), outline=(24, 34, 62), width=4)

        rug_col = theme.get("rug", (225, 92, 68))
        for sc, col in ((1.0, rug_col), (0.76, (250, 204, 21)), (0.52, (56, 189, 248)), (0.28, (168, 85, 247))):
            rw, rh = int(285 * sc), int(62 * sc)
            draw.ellipse([540 - rw, ground_y + 18 - rh, 540 + rw, ground_y + 18 + rh], fill=col, outline=(32, 24, 18), width=3)
    elif backdrop == "sunny_meadow":
        sr = 80.0 + math.sin(t_sec * 2.0) * 6.0
        draw.ellipse([880 - sr * 1.25, 225 - sr * 1.25, 880 + sr * 1.25, 225 + sr * 1.25], fill=(254, 249, 195))
        draw.ellipse([880 - sr, 225 - sr, 880 + sr, 225 + sr], fill=(254, 240, 138))
        for ci, (cx_base, cy, spd) in enumerate([(220, 225, 22.0), (610, 260, 15.0)]):
            cx = ((cx_base + t_sec * spd) % (WIDTH + 180)) - 90
            draw.ellipse([cx - 65, cy - 28, cx + 65, cy + 28], fill=(248, 252, 255))
            draw.ellipse([cx - 35, cy - 48, cx + 45, cy + 16], fill=(248, 252, 255))
        draw.ellipse([-140, ground_y - 130, 620, ground_y + 120], fill=(74, 202, 110))
        draw.ellipse([440, ground_y - 110, WIDTH + 160, ground_y + 120], fill=(62, 186, 98))
        draw.rectangle([0, int(ground_y), WIDTH, HEIGHT], fill=theme["ground"])
        draw.line([(0, int(ground_y)), (WIDTH, int(ground_y))], fill=theme["accent"], width=5)
    elif backdrop == "stage_spotlight":
        draw.rectangle([0, int(ground_y), WIDTH, HEIGHT], fill=theme["ground"])
        for si, (sx, col) in enumerate(((260, (56, 249, 255)), (540, (250, 204, 21)), (820, (244, 114, 182)))):
            sweep_x = 540.0 + math.sin(t_sec * 1.5 + si * 1.3) * 165.0
            draw.ellipse([sx - 45, 130, sx + 45, 175], fill=col)
            draw.line([(sx, 175), (sweep_x, ground_y)], fill=col, width=4)
        draw.ellipse([260, ground_y - 42, 820, ground_y + 72], fill=theme.get("rug", (168, 85, 247)), outline=theme["accent"], width=4)


def _draw_data_chart(
    draw: ImageDraw.ImageDraw,
    chart: dict[str, Any],
    ground_y: float,
    t_sec: float,
    progress: float,
    theme: dict[str, tuple[int, int, int]],
) -> None:
    """Render colorful animated data graphics (loss_line, cut_grid, grid_2x2, bars) above character headroom."""
    ctype = str(chart.get("type", "")).lower().strip()
    if not ctype:
        return

    if ctype == "loss_line":
        pts = [(160, 445), (300, 505), (430, 480), (575, 575), (725, 550), (900, 665)]
        n_seg = max(1, int(progress * (len(pts) - 1)) + 1)
        shown = pts[: n_seg + 1]
        for i in range(len(shown) - 1):
            draw.line([shown[i], shown[i + 1]], fill=(244, 63, 94), width=12)
        for px, py in shown:
            draw.ellipse([px - 10, py - 10, px + 10, py + 10], fill=(255, 212, 72), outline=(244, 63, 94), width=4)
    elif ctype == "cut_grid":
        cols = max(2, min(6, int(chart.get("cols", 5))))
        rows = max(1, min(4, int(chart.get("rows", 3))))
        cut_ratio = _clamp(float(chart.get("cut_ratio", 0.7)), 0.0, 0.9)
        total_items = cols * rows
        if chart.get("keep_count") is not None:
            keep_count = max(1, min(total_items, int(chart["keep_count"])))
        else:
            keep_count = max(1, total_items - int(math.floor(total_items * cut_ratio + 0.5)))
        palette = [(250, 204, 21), (56, 249, 255), (74, 222, 128), (249, 115, 22), (168, 85, 247)]
        is_falling = bool(chart.get("falling", False))

        def _draw_3d_monitor(px: float, py: float, mw: float, mh: float, body_col: tuple[int, int, int], tilt_deg: float = 0.0, keep_glow: bool = False, cut_mark: bool = False) -> None:
            body_sh = _shade_color(body_col, 0.65)
            scr_col = (224, 244, 255)
            if abs(tilt_deg) > 1.5:
                # Rotated tumbling 3D monitor for animated falling shots
                rad = math.radians(tilt_deg)
                cs, sn = math.cos(rad), math.sin(rad)
                def _rot(dx: float, dy: float) -> tuple[float, float]:
                    return (px + dx * cs - dy * sn, py + dx * sn + dy * cs)
                hw, hh = mw * 0.5, mh * 0.45
                sh_poly = [_rot(-hw + 6, -hh + 6), _rot(hw + 6, -hh + 6), _rot(hw + 6, hh + 6), _rot(-hw + 6, hh + 6)]
                draw.polygon(sh_poly, fill=body_sh)
                bd_poly = [_rot(-hw, -hh), _rot(hw, -hh), _rot(hw, hh), _rot(-hw, hh)]
                draw.polygon(bd_poly, fill=body_col, outline=(22, 26, 38), width=3)
                sc_poly = [_rot(-hw + 9, -hh + 8), _rot(hw - 9, -hh + 8), _rot(hw - 9, hh - 8), _rot(-hw + 9, hh - 8)]
                draw.polygon(sc_poly, fill=scr_col, outline=(56, 82, 112), width=2)
                draw.line([_rot(-hw * 0.5, -hh - 26), _rot(-hw * 0.5, -hh - 6)], fill=(255, 255, 255), width=4)
                draw.line([_rot(hw * 0.45, -hh - 34), _rot(hw * 0.45, -hh - 10)], fill=(185, 230, 255), width=3)
                return
            if keep_glow:
                draw.rounded_rectangle([px - 5, py - 5, px + mw + 5, py + mh - 7], radius=14, fill=(34, 197, 94), outline=(220, 255, 235), width=3)
            # 3D side extrusion shadow + colorful chassis + glossy angled glass streak + pedestal foot
            draw.rounded_rectangle([px + 5, py + 5, px + mw + 5, py + mh - 7], radius=10, fill=body_sh)
            draw.rounded_rectangle([px, py, px + mw, py + mh - 12], radius=10, fill=body_col, outline=(24, 28, 40), width=4)
            draw.rectangle([px + 10, py + 10, px + mw - 10, py + mh - 24], fill=scr_col)
            draw.polygon([(px + 14, py + 12), (px + mw * 0.46, py + 12), (px + 22, py + mh - 26), (px + 14, py + mh - 26)], fill=(248, 253, 255))
            draw.rectangle([px + mw // 2 - 10, py + mh - 12, px + mw // 2 + 10, py + mh + 4], fill=(42, 48, 62))
            draw.rounded_rectangle([px + mw // 2 - 22, py + mh + 1, px + mw // 2 + 22, py + mh + 7], radius=3, fill=(64, 72, 92))
            if cut_mark:
                draw.line([(px + 12, py + 8), (px + mw - 12, py + mh - 18)], fill=(239, 68, 68), width=10)
                draw.line([(px + mw - 12, py + 8), (px + 12, py + mh - 18)], fill=(239, 68, 68), width=10)

        cw, ch, gap_x, gap_y = 112, 76, 36, 32
        x0 = (WIDTH - (cols * cw + (cols - 1) * gap_x)) // 2
        y0 = 408
        for r in range(rows):
            ry = y0 + r * (ch + gap_y)
            draw.rounded_rectangle([110, ry + ch + 4, WIDTH - 110, ry + ch + 20], radius=5, fill=(138, 76, 36), outline=(42, 24, 14), width=2)
            for c in range(cols):
                idx = r * cols + c
                is_cut = idx >= keep_count
                if not is_falling and is_cut and progress > 0.72:
                    continue
                mx = x0 + c * (cw + gap_x)
                col = palette[idx % len(palette)]
                tilt = math.sin(t_sec * 4.2 + idx * 1.1) * 14.0 if is_falling else 0.0
                cx_m = mx + cw * 0.5
                cy_m = ry + ch * 0.5 + (math.sin(t_sec * 3.0 + idx) * 6.0 if is_falling else 0.0)
                if is_falling:
                    _draw_3d_monitor(cx_m, cy_m, cw, ch, col, tilt_deg=tilt)
                else:
                    _draw_3d_monitor(mx, ry, cw, ch, col, keep_glow=(not is_cut and progress > 0.72), cut_mark=(is_cut and progress > 0.28))

        if is_falling:
            # Actively falling monitors visible on both sides of the hero (works inside close_up too!)
            drop_lanes = [
                (295, -24.0, 0.00),
                (385, 19.0, 0.32),
                (695, -21.0, 0.16),
                (785, 26.0, 0.52),
                (325, 15.0, 0.72),
                (745, -18.0, 0.85),
            ]
            for di, (fx_base, tilt_d, ph) in enumerate(drop_lanes):
                drop_frac = (t_sec * 0.36 + ph) % 1.0
                fy = 525.0 + drop_frac * 560.0
                fx = fx_base + math.sin(t_sec * 2.8 + di) * 18.0
                col = palette[(di + 1) % len(palette)]
                _draw_3d_monitor(fx, fy, 96, 68, col, tilt_deg=tilt_d + math.sin(t_sec * 3.2 + di) * 10.0)
    elif ctype == "grid_2x2":
        bx0, by0, bx1, by1 = 150, 395, 930, 720
        draw.rounded_rectangle([bx0 + 8, by0 + 8, bx1 + 8, by1 + 8], radius=18, fill=(14, 24, 22))
        draw.rounded_rectangle([bx0, by0, bx1, by1], radius=18, fill=(22, 44, 42), outline=(146, 84, 38), width=10)
        mid_x, mid_y = (bx0 + bx1) // 2 + 30, (by0 + by1) // 2 + 12
        draw.line([(mid_x, by0 + 54), (mid_x, by1 - 24)], fill=(242, 248, 255), width=5)
        draw.line([(bx0 + 135, mid_y), (bx1 - 30, mid_y)], fill=(242, 248, 255), width=5)
        fnt_h = load_font(24, bold=True)
        col_labels = list(chart.get("cols", ["CONSUMER", "PRO"]))[:2]
        row_labels = list(chart.get("rows", ["DESK", "PORTABLE"]))[:2]
        draw.text((bx0 + 205, by0 + 18), str(col_labels[0]).upper(), font=fnt_h, fill=(250, 204, 21))
        draw.text((mid_x + 100, by0 + 18), str(col_labels[1]).upper(), font=fnt_h, fill=(56, 249, 255))
        draw.text((bx0 + 24, by0 + 105), str(row_labels[0]).upper(), font=fnt_h, fill=(248, 250, 255))
        draw.text((bx0 + 20, mid_y + 52), str(row_labels[1]).upper(), font=fnt_h, fill=(248, 250, 255))
        boxes = [(bx0 + 225, by0 + 82, (250, 204, 21)), (mid_x + 95, by0 + 82, (56, 249, 255)), (bx0 + 225, mid_y + 34, (74, 222, 128)), (mid_x + 95, mid_y + 34, (168, 85, 247))]
        shown_n = max(1, min(4, int(progress * 5.0) + 1))
        for rx, ry, col in boxes[:shown_n]:
            draw.rounded_rectangle([rx + 5, ry + 5, rx + 101, ry + 71], radius=10, fill=_shade_color(col, 0.62))
            draw.rounded_rectangle([rx, ry, rx + 96, ry + 66], radius=10, fill=col, outline=(255, 255, 255), width=3)
    elif ctype == "bars":
        fnt_b = load_font(26, bold=True)
        base_y = 565
        draw.line([(210, base_y), (870, base_y)], fill=(235, 240, 248), width=5)
        l_lbl = str(chart.get("left_label", "BEFORE")).upper()
        r_lbl = str(chart.get("right_label", "AFTER")).upper()
        l_val = str(chart.get("left_value", "-$1.04B")).upper()
        r_val = str(chart.get("right_value", "+$309M")).upper()
        draw.rounded_rectangle([283, base_y + 6, 453, base_y + 171], radius=12, fill=(132, 32, 44))
        draw.rounded_rectangle([275, base_y, 445, base_y + 165], radius=12, fill=(225, 68, 84), outline=(255, 220, 224), width=3)
        draw.text((312, base_y - 38), l_lbl, font=fnt_b, fill=(255, 190, 196))
        draw.text((295, base_y + 68), l_val, font=fnt_b, fill=(255, 255, 255))
        rise_h = int(125 * _ease_in_out(progress)) + 16
        draw.rounded_rectangle([643, base_y - rise_h + 6, 813, base_y + 6], radius=12, fill=(20, 118, 56))
        draw.rounded_rectangle([635, base_y - rise_h, 805, base_y], radius=12, fill=(34, 197, 94), outline=(220, 255, 232), width=3)
        draw.text((675, base_y + 15), r_lbl, font=fnt_b, fill=(185, 255, 210))
        draw.text((658, base_y - rise_h - 38), r_val, font=fnt_b, fill=(165, 255, 198))


def _draw_extra_characters(
    draw: ImageDraw.ImageDraw,
    scene: SceneSpec,
    ground_y: float,
    scene_t: float,
    progress: float,
    theme: dict[str, tuple[int, int, int]],
    cartoon_style: bool,
) -> None:
    """Render any story-specific extra_characters with custom outfits, emotions, role badges & bubbles."""
    extras = (scene.extra_characters or [])[:6]
    if not extras:
        return

    default_slots = [220.0, 845.0, 145.0, 935.0, 320.0, 745.0]
    default_pal = [(56, 189, 248), (236, 72, 153), (34, 197, 94), (168, 85, 247), (249, 115, 22), (250, 204, 21)]
    lbl_font = load_font(22, bold=True)

    for idx, ch in enumerate(extras):
        if not isinstance(ch, dict):
            continue
        cx = float(ch.get("x", default_slots[idx % len(default_slots)]))
        cy = float(ch.get("ground_y", ground_y))
        scale = float(ch.get("scale", 1.04))
        facing = int(ch.get("facing", 1 if cx < 540 else -1))
        col = _parse_color(ch.get("color"), theme["stick"] if cartoon_style else theme["npc"])
        acc = _parse_color(ch.get("outfit_color") or ch.get("accent"), default_pal[idx % len(default_pal)])
        outfit = (
            ch.get("outfit")
            if isinstance(ch.get("outfit"), dict)
            else {
                "sweater": acc,
                "scarf": ch.get("scarf_color", "#facc15"),
                "shoes": ch.get("shoes_color", "#1e293b"),
                "glasses": bool(ch.get("glasses", False)),
            }
        )

        _, _, hx, hy = _draw_stickman(
            draw,
            cx,
            cy,
            str(ch.get("action", "think")),
            scene_t + 0.37 * (idx + 1),
            progress,
            scale=scale,
            color=col,
            accent=acc,
            facing=facing,
            prop_item=str(ch.get("prop_item", "none")),
            is_hero=False,
            gender=str(ch.get("gender", "man")),
            emotion=str(ch.get("emotion", "none")),
            cartoon_style=cartoon_style,
            outfit=outfit,
        )
        role_lbl = str(ch.get("role_label", "")).strip().upper()
        if role_lbl:
            act_ch = str(ch.get("action", "think"))
            extra_y = 66 * scale if act_ch in ("celebrate", "stand_tall", "breakthrough") else 0.0
            tw = draw.textbbox((0, 0), role_lbl, font=lbl_font)[2]
            rx0 = _clamp(hx - tw * 0.5 - 14, 24, WIDTH - tw - 52)
            ry0 = max(145.0, hy - 78 * scale - extra_y)
            draw.rounded_rectangle([rx0, ry0, rx0 + tw + 28, ry0 + 34], radius=14, fill=(18, 22, 32), outline=acc, width=3)
            draw.text((rx0 + 14, ry0 + 4), role_lbl, font=lbl_font, fill=acc)
        bub = str(ch.get("speech_bubble", "")).strip()
        if bub:
            _draw_speech_bubble(draw, bub, hx, hy)


def _draw_captions(
    draw: ImageDraw.ImageDraw,
    text: str,
    hook: str,
    progress: float,
    accent: tuple[int, int, int],
    show_hook: bool = True,
    pill_hook: bool = False,
) -> None:
    if show_hook and hook:
        hook_font = load_font(44, bold=True)
        hook_lines = _wrap_text(draw, hook.upper(), hook_font, WIDTH - 140)[:2]
        y = 175 if pill_hook else 255
        for line in hook_lines:
            bbox = draw.textbbox((0, 0), line, font=hook_font)
            tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
            x = (WIDTH - tw) // 2
            if pill_hook:
                draw.rounded_rectangle(
                    [x - 28, y - 12, x + tw + 28, y + th + 18],
                    radius=22,
                    fill=(18, 22, 32),
                    outline=accent,
                    width=4,
                )
            else:
                draw.text((x + 3, y + 3), line, font=hook_font, fill=(0, 0, 0))
            draw.text((x, y), line, font=hook_font, fill=accent)
            y += 62 if pill_hook else 56

    words = text.strip().split()
    if not words:
        return
    chunk_size = 5
    chunks = [" ".join(words[i : i + chunk_size]) for i in range(0, len(words), chunk_size)]
    idx = min(len(chunks) - 1, int(progress * len(chunks)))
    active_phrase = chunks[idx].upper()

    cap_font = load_font(58, bold=True)
    lines = _wrap_text(draw, active_phrase, cap_font, WIDTH - 160)
    y = 1345
    for line in lines:
        bbox = draw.textbbox((0, 0), line, font=cap_font)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        x = (WIDTH - tw) // 2
        pad_x, pad_y = 24, 12
        draw.rounded_rectangle(
            [x - pad_x, y - pad_y, x + tw + pad_x, y + th + pad_y + 8],
            radius=18,
            fill=(10, 12, 18),
            outline=accent,
            width=3,
        )
        draw.text((x, y), line, font=cap_font, fill=(255, 255, 255))
        y += th + 32


def _render_split_screen(
    frame: Image.Image,
    draw: ImageDraw.ImageDraw,
    scene: SceneSpec,
    scene_t: float,
    progress: float,
    theme: dict[str, tuple[int, int, int]],
    cartoon_style: bool = False,
) -> tuple[float, float] | None:
    """Render top vs bottom split-screen comparison tracks."""
    split = scene.split_screen or {}
    mid_y = HEIGHT // 2

    top_ground = mid_y - 110.0
    bot_ground = HEIGHT - 340.0

    # Ground slabs for both halves
    draw.rectangle([0, int(top_ground), WIDTH, mid_y], fill=theme["ground"])
    draw.line([(0, int(top_ground)), (WIDTH, int(top_ground))], fill=(96, 220, 148), width=4)
    draw.rectangle([0, int(bot_ground), WIDTH, HEIGHT], fill=theme["ground"])
    draw.line([(0, int(bot_ground)), (WIDTH, int(bot_ground))], fill=theme["accent"], width=4)

    _draw_environment_prop(draw, split.get("top_prop", "money_stairs"), top_ground, scene_t, progress, theme, y_top=140)
    _draw_environment_prop(draw, split.get("bottom_prop", "brick_wall"), bot_ground, scene_t, progress, theme, y_top=mid_y)

    # Top track character (usually muted gray rival/shortcut)
    top_action = str(split.get("top_action", "walk"))
    top_x = _lerp(220.0, 740.0, progress) if top_action in ("walk", "run", "climb") else 460.0
    top_y = _lerp(top_ground, top_ground - 130.0, progress) if top_action == "climb" else top_ground
    top_is_hero = split.get("top_color", "gray") == "white"
    top_outfit = (
        {"sweater": "#64748b", "scarf": "#94a3b8", "shoes": "#334155"}
        if cartoon_style and not top_is_hero
        else ({"sweater": theme.get("outfit", theme["accent"]), "scarf": theme.get("scarf", (16, 185, 129))} if cartoon_style else None)
    )
    _draw_stickman(
        draw,
        top_x,
        top_y,
        top_action,
        scene_t,
        progress,
        scale=1.08 if cartoon_style else 1.0,
        color=theme["stick"] if (top_is_hero or cartoon_style) else theme["npc"],
        accent=theme["accent"],
        prop_item=str(split.get("top_hand_prop", "briefcase")),
        is_hero=top_is_hero,
        cartoon_style=cartoon_style,
        outfit=top_outfit,
    )
    _draw_concept_label(draw, str(split.get("top_label", "SHORTCUT")), WIDTH * 0.5, 220, color=(180, 192, 208))

    # Bottom track character (glowing white / colorful 3D hero)
    bot_action = str(split.get("bottom_action", "climb"))
    bot_x = _lerp(240.0, 700.0, progress) if bot_action in ("walk", "run", "climb") else 500.0
    bot_y = _lerp(bot_ground, bot_ground - 120.0, progress) if bot_action == "climb" else bot_ground
    bot_outfit = {"sweater": theme.get("outfit", theme["accent"]), "scarf": theme.get("scarf", (16, 185, 129))} if cartoon_style else None
    hx, hy, _, _ = _draw_stickman(
        draw,
        bot_x,
        bot_y,
        bot_action,
        scene_t,
        progress,
        scale=1.14 if cartoon_style else 1.06,
        color=theme["stick"],
        accent=theme["accent"],
        prop_item=str(split.get("bottom_prop", "none")),
        is_hero=True,
        cartoon_style=cartoon_style,
        outfit=bot_outfit,
    )
    _draw_concept_label(draw, str(split.get("bottom_label", "HARD WORK")), WIDTH * 0.5, mid_y + 70, color=theme["accent"])

    # Clean horizontal split bar
    draw.rectangle([0, mid_y - 5, WIDTH, mid_y + 5], fill=(235, 240, 250))
    return (hx, hy) if bot_action in ("dig", "sharpen", "breakthrough", "climb") else None


TIER_COLORS: dict[str, tuple[int, int, int]] = {
    "purple": (176, 108, 255),
    "red": (245, 76, 84),
    "blue": (72, 168, 255),
    "gold": (255, 206, 72),
    "green": (72, 214, 134),
    "gray": (132, 140, 156),
}


def _render_multi_track(
    draw: ImageDraw.ImageDraw,
    scene: SceneSpec,
    hook: str,
    scene_t: float,
    progress: float,
    theme: dict[str, tuple[int, int, int]],
    cartoon_style: bool = False,
) -> None:
    """Render 2-4 stacked comparison lanes (e.g. Ego vs Obsession vs Discipline vs Motivation)."""
    lanes = (scene.multi_track or [])[:4]
    if not lanes:
        return

    if hook:
        hf = load_font(54, bold=True)
        hw = draw.textbbox((0, 0), hook.upper(), font=hf)[2]
        draw.text(((WIDTH - hw) // 2 + 3, 243), hook.upper(), font=hf, fill=(0, 0, 0))
        draw.text(((WIDTH - hw) // 2, 240), hook.upper(), font=hf, fill=theme["accent"])

    top_start = 340.0 if hook else 260.0
    bot_end = 1610.0
    n = len(lanes)
    gap = 18.0
    lane_h = (bot_end - top_start - gap * (n - 1)) / n

    lbl_font = load_font(30, bold=True)
    pct_font = load_font(26, bold=True)
    bub_font = load_font(26, bold=True)

    for idx, lane in enumerate(lanes):
        ly0 = top_start + idx * (lane_h + gap)
        ly1 = ly0 + lane_h
        col = TIER_COLORS.get(str(lane.get("color", "blue")), theme["accent"])

        # Dark wooden/slate shelf box
        draw.rounded_rectangle(
            [44, ly0, WIDTH - 44, ly1],
            radius=18,
            fill=(22, 25, 34),
            outline=(58, 64, 80),
            width=3,
        )
        draw.rectangle([44, ly0 + 18, 54, ly1 - 18], fill=col)

        label = str(lane.get("label", f"OPTION {idx + 1}")).upper()
        draw.ellipse([78, ly0 + 26, 94, ly0 + 42], fill=col)
        draw.text((106, ly0 + 18), label, font=lbl_font, fill=(242, 246, 252))

        start_pct = float(lane.get("start_pct", 50))
        end_pct = float(lane.get("end_pct", 50))
        cur_pct = int(round(_lerp(start_pct, end_pct, _ease_in_out(progress))))
        pct_text = f"{str(lane.get('metric_label', 'FOCUS')).upper()} {cur_pct}%"
        draw.text((78, ly0 + 60), pct_text, font=pct_font, fill=col)

        bar_x0, bar_x1, bar_y = 78, 300, ly0 + 96
        draw.rounded_rectangle([bar_x0, bar_y, bar_x1, bar_y + 12], radius=6, fill=(44, 48, 62))
        fill_w = max(10, int((bar_x1 - bar_x0) * _clamp(cur_pct / 100.0, 0.0, 1.0)))
        draw.rounded_rectangle([bar_x0, bar_y, bar_x0 + fill_w, bar_y + 12], radius=6, fill=col)

        action = str(lane.get("action", "walk"))
        char_x = _lerp(420.0, 820.0, progress) if action in ("walk", "run", "climb") else 620.0
        ground_y = ly1 - 22.0
        _, _, hx, hy = _draw_stickman(
            draw,
            char_x,
            ground_y,
            action,
            scene_t + idx * 0.35,
            progress,
            scale=min(0.82, lane_h / 360.0),
            color=theme["stick"] if cartoon_style else col,
            accent=(248, 250, 255) if lane.get("highlight") else col,
            is_hero=bool(lane.get("highlight")),
            gender=str(lane.get("gender", "man")),
            emotion=str(lane.get("emotion", "none")),
            cartoon_style=cartoon_style,
            outfit={"sweater": col, "scarf": "#f8fafc" if lane.get("highlight") else "#1e293b", "shoes": "#1e293b"} if cartoon_style else None,
        )

        quote = str(lane.get("quote", "")).strip()
        if quote:
            qw = draw.textbbox((0, 0), quote, font=bub_font)[2] + 32
            qx = _clamp(hx + 45, 520, WIDTH - qw - 64)
            qy = max(ly0 + 16, hy - 34)
            draw.rounded_rectangle([qx, qy, qx + qw, qy + 44], radius=12, fill=(245, 248, 255))
            draw.text((qx + 16, qy + 8), quote, font=bub_font, fill=(18, 22, 30))


def render_scene_frame(
    bg_cache: Image.Image,
    scene: SceneSpec,
    hook: str,
    scene_t: float,
    scene_duration: float,
    watermark: str = "",
    show_progress_bar: bool = False,
    story_style: str = "classic",
) -> Image.Image:
    """Render a single 1080x1920 RGB frame with cartoon_3d support and safe fallback."""
    theme = THEMES.get(scene.theme, THEMES["dark_gold"])
    progress = _clamp(scene_t / max(scene_duration, 0.01), 0.0, 1.0)
    frame = bg_cache.copy()

    eff_style = (scene.style or story_style or ("cartoon_3d" if scene.theme in COLORFUL_THEMES else "classic")).lower().strip()
    if eff_style not in ("classic", "cartoon_3d"):
        eff_style = "cartoon_3d" if scene.theme in COLORFUL_THEMES else "classic"
    cartoon_style = (
        eff_style == "cartoon_3d"
        or scene.theme in COLORFUL_THEMES
        or scene.backdrop != "none"
        or scene.hero_outfit is not None
    )

    if scene.quote_card:
        qc = dict(scene.quote_card) if isinstance(scene.quote_card, dict) else {"text": str(scene.quote_card)}
        if not str(qc.get("text", "")).strip():
            qc["text"] = scene.subtitle or scene.narration or scene.caption
        frame = _draw_quote_card(frame, qc, progress, theme["accent"])
        draw = ImageDraw.Draw(frame)
        if show_progress_bar:
            bar_w = int((WIDTH - 160) * progress)
            draw.rectangle([80, 120, WIDTH - 80, 128], fill=(42, 46, 58))
            draw.rectangle([80, 120, 80 + bar_w, 128], fill=theme["accent"])
        if watermark:
            wm_font = load_font(28, bold=False)
            wb = draw.textbbox((0, 0), watermark, font=wm_font)
            draw.text(((WIDTH - (wb[2] - wb[0])) // 2, 1660), watermark, font=wm_font, fill=(108, 114, 130))
        return frame

    draw = ImageDraw.Draw(frame)

    burst: tuple[float, float] | None = None
    cam_target: tuple[float, float] | None = None
    if scene.multi_track:
        _render_multi_track(draw, scene, hook, scene_t, progress, theme, cartoon_style=cartoon_style)
    elif scene.vertical_split:
        _render_vertical_split(draw, scene, scene_t, progress, theme, cartoon_style=cartoon_style)
    elif scene.split_screen:
        burst = _render_split_screen(frame, draw, scene, scene_t, progress, theme, cartoon_style=cartoon_style)
    else:
        ground_y = 1230.0
        if scene.backdrop != "none":
            try:
                _draw_cartoon_backdrop(draw, scene.backdrop, ground_y, scene_t, progress, theme, scene.weather)
            except Exception as exc:
                print(f"[fallback] backdrop '{scene.backdrop}' failed ({exc}); using flat ground")
                draw.rectangle([0, int(ground_y), WIDTH, HEIGHT], fill=theme["ground"])
                draw.line([(0, int(ground_y)), (WIDTH, int(ground_y))], fill=theme["accent"], width=4)
        elif scene.prop != "blindfold_cliff":
            draw.rectangle([0, int(ground_y), WIDTH, HEIGHT], fill=theme["ground"])
            draw.line([(0, int(ground_y)), (WIDTH, int(ground_y))], fill=theme["accent"], width=4)

        _draw_environment_prop(draw, scene.prop, ground_y, scene_t, progress, theme, action=scene.action)
        if scene.chart:
            try:
                _draw_data_chart(draw, scene.chart, ground_y, scene_t, progress, theme)
            except Exception as exc:
                print(f"[fallback] chart failed ({exc}); skipping chart overlay")
        if scene.weather == "coins":
            # Draw falling gold coins behind characters so hero face & captions stay crisp
            _draw_weather_and_particles(draw, scene_t, theme, "coins", burst_origin=None)
        frame = _draw_translucent_lighting(frame, scene.prop, ground_y, scene_t, theme, action=scene.action)
        if scene.dof_blur:
            frame = frame.filter(ImageFilter.GaussianBlur(radius=5.5))
        draw = ImageDraw.Draw(frame)

        # Optional crowd of muted gray NPC stickmen
        if scene.crowd_count > 0:
            is_blindfold = scene.prop == "blindfold_cliff"
            for c_idx in range(scene.crowd_count):
                cx = (_lerp(140.0, 720.0, progress) + c_idx * 125.0) % 790.0
                _draw_stickman(
                    draw,
                    cx,
                    ground_y,
                    "walk",
                    scene_t + c_idx * 0.4,
                    progress,
                    scale=1.05,
                    color=theme["npc"],
                    accent=theme["npc"],
                    is_hero=False,
                    blindfolded=is_blindfold,
                )

        hero_ground_y = ground_y
        hero_shadow_y: float | None = None
        hero_action = scene.action
        hero_facing = 1
        hero_head_turn: float | None = None
        hero_emotion_eff = scene.hero_emotion
        if scene.prop == "goal_steps":
            if scene.action in ("climb", "walk", "study"):
                hero_action = "step_up"
                hero_head_turn = 0.96
                hero_shadow_y = -1.0  # Keep stairs clean of floating discs over block edges
                # Smoothly walk & step-up onto steps 1 -> 4 right as each step rises into place
                if progress < 0.14:
                    hero_action = "walk"
                    char_x = _lerp(215.0, 235.0, progress / 0.14)
                    hero_ground_y = ground_y
                    hero_shadow_y = ground_y
                elif progress < 0.30:
                    f = _ease_in_out((progress - 0.14) / 0.16)
                    char_x = _lerp(235.0, 301.0, f)
                    hero_ground_y = _lerp(ground_y, ground_y - 55.0, f) - math.sin(f * math.pi) * 14.0
                elif progress < 0.50:
                    f = _ease_in_out((progress - 0.30) / 0.20)
                    char_x = _lerp(301.0, 403.0, f)
                    hero_ground_y = _lerp(ground_y - 55.0, ground_y - 112.0, f) - math.sin(f * math.pi) * 16.0
                elif progress < 0.70:
                    f = _ease_in_out((progress - 0.50) / 0.20)
                    char_x = _lerp(403.0, 505.0, f)
                    hero_ground_y = _lerp(ground_y - 112.0, ground_y - 169.0, f) - math.sin(f * math.pi) * 16.0
                else:
                    f = _ease_in_out((progress - 0.70) / 0.30)
                    char_x = _lerp(505.0, 607.0, f)
                    hero_ground_y = _lerp(ground_y - 169.0, ground_y - 226.0, f) - math.sin(f * math.pi) * 14.0
            elif scene.action in ("celebrate", "stand_tall", "breakthrough"):
                hero_shadow_y = -1.0
                if progress < 0.22:
                    hero_action = "step_up"
                    hero_head_turn = 0.96
                    f = _ease_in_out(progress / 0.22)
                    char_x = _lerp(607.0, 709.0, f)
                    hero_ground_y = _lerp(ground_y - 226.0, ground_y - 283.0, f) - math.sin(f * math.pi) * 14.0
                elif progress < 0.42:
                    hero_action = "step_up"
                    hero_head_turn = 0.96
                    f = _ease_in_out((progress - 0.22) / 0.20)
                    char_x = _lerp(709.0, 812.0, f)
                    hero_ground_y = _lerp(ground_y - 283.0, ground_y - 340.0, f) - math.sin(f * math.pi) * 16.0
                else:
                    hero_action = scene.action
                    hero_head_turn = _lerp(0.96, 0.0, _ease_in_out(_clamp((progress - 0.42) / 0.12, 0.0, 1.0)))
                    char_x = 812.0 + math.sin(scene_t * 2.0) * 8.0
                    hero_ground_y = ground_y - 340.0
            else:
                # Approach high ledge looking right, leap high reaching for trophy, miss/land low, turn cleanly & walk back looking left
                hero_shadow_y = ground_y
                if progress < 0.30:
                    hero_action = "walk"
                    hero_facing = 1
                    hero_head_turn = 0.96
                    hero_emotion_eff = "focused"
                    char_x = _lerp(245.0, 595.0, _ease_in_out(progress / 0.30))
                elif progress < 0.52:
                    jf = (progress - 0.30) / 0.22
                    hero_action = "jump_reach"
                    hero_facing = 1
                    hero_head_turn = 0.96
                    hero_emotion_eff = "shocked" if jf > 0.60 else "focused"
                    char_x = 595.0 + math.sin(jf * math.pi) * 75.0
                    hero_ground_y = ground_y - math.sin(jf * math.pi) * 195.0
                elif progress < 0.68:
                    lf = _ease_in_out((progress - 0.52) / 0.16)
                    hero_action = "kneel"
                    hero_facing = 1
                    hero_head_turn = _lerp(0.96, 0.20, _clamp((progress - 0.64) / 0.04, 0.0, 1.0))
                    hero_emotion_eff = "sad"
                    char_x = _lerp(615.0, 585.0, lf)
                    hero_ground_y = ground_y
                elif progress < 0.90:
                    hero_action = "walk_away_sad"
                    hero_facing = -1
                    hero_emotion_eff = "sad"
                    if progress < 0.72:
                        hero_head_turn = _lerp(0.20, 0.96, (progress - 0.68) / 0.04)
                    elif progress > 0.87:
                        hero_head_turn = _lerp(0.96, 0.20, (progress - 0.87) / 0.03)
                    else:
                        hero_head_turn = 0.96
                    char_x = _lerp(585.0, 225.0, _ease_in_out((progress - 0.68) / 0.22))
                else:
                    hero_action = "think"
                    hero_facing = 1
                    hero_head_turn = _lerp(0.20, 0.90, _clamp((progress - 0.90) / 0.05, 0.0, 1.0))
                    hero_emotion_eff = "focused"
                    char_x = 225.0
        elif scene.action in ("walk", "run", "walk_away_sad"):
            char_x = _lerp(240.0, 740.0, progress)
        elif scene.action == "climb":
            char_x = _lerp(360.0, 620.0, progress)
            hero_ground_y = _lerp(1230.0, 1080.0, progress)
        elif scene.action == "fall":
            char_x = _lerp(565.0, 485.0, _ease_in_out(progress))
        elif scene.action == "celebrate":
            char_x = _lerp(495.0, 540.0, min(1.0, progress * 2.5)) + math.sin(scene_t * 2.1) * 32.0
        elif scene.action in ("breakthrough", "stand_tall"):
            char_x = _lerp(485.0, 540.0, _ease_in_out(min(1.0, progress * 1.6)))
        elif scene.action in ("dig", "sharpen", "pull_up"):
            char_x = 540.0
        elif cartoon_style and scene.prop == "none" and not scene.second_character:
            char_x = _lerp(485.0, 540.0, min(1.0, progress * 2.0)) + math.sin(scene_t * 1.3) * 14.0
        else:
            char_x = 480.0 + math.sin(scene_t * 1.2) * 12.0

        if scene.extra_characters:
            try:
                _draw_extra_characters(draw, scene, ground_y, scene_t, progress, theme, cartoon_style)
            except Exception as exc:
                print(f"[fallback] extra_characters failed ({exc}); rendering primary cast only")

        if scene.second_character:
            if scene.second_emotion == "shocked":
                sec_x = 290.0
                sec_facing = 1
                char_x = 650.0
            elif scene.second_action == "walk_away_sad" or scene.hero_emotion == "heartbroken":
                sec_x = 710.0
                sec_facing = 1 if scene.second_action == "walk_away_sad" else -1
                if scene.action not in ("walk", "run"):
                    char_x = 340.0
            elif scene.second_emotion == "angry" and scene.action == "bow":
                sec_x = 710.0
                sec_facing = -1
                char_x = 360.0
            elif scene.action == "give_umbrella":
                sec_x = char_x + 175.0
                sec_facing = -1
            else:
                sec_x = char_x - 210.0
                sec_facing = 1

            sec_act = "bow" if scene.action == "give_umbrella" else scene.second_action
            sec_color = (232, 224, 240) if scene.second_gender == "girl" else theme["npc"]
            sec_accent = (242, 130, 168) if scene.second_gender == "girl" else theme["npc"]
            _, _, shx, shy = _draw_stickman(
                draw,
                sec_x,
                ground_y,
                sec_act,
                scene_t + 0.5,
                progress,
                scale=1.18 if scene.second_gender == "girl" else 1.14,
                color=sec_color,
                accent=sec_accent,
                facing=sec_facing,
                is_hero=False,
                gender=scene.second_gender,
                emotion=scene.second_emotion,
                cartoon_style=cartoon_style,
            )
            if scene.second_speech_bubble:
                _draw_speech_bubble(draw, scene.second_speech_bubble, shx, shy)

        hero_out = scene.hero_outfit or ({"sweater": theme.get("outfit", theme["accent"]), "scarf": theme.get("scarf", (16, 185, 129))} if cartoon_style else None)
        hero_scale = 1.38 if cartoon_style else 1.24
        hx, hy, head_x, head_y = _draw_stickman(
            draw=draw,
            base_x=char_x,
            ground_y=hero_ground_y,
            action=hero_action,
            t_sec=scene_t,
            progress=progress,
            scale=hero_scale,
            color=theme["stick"],
            accent=theme["accent"],
            facing=hero_facing,
            prop_item=scene.prop,
            is_hero=True,
            gender=scene.hero_gender,
            emotion=hero_emotion_eff,
            cartoon_style=cartoon_style,
            outfit=hero_out,
            shadow_y=hero_shadow_y,
            head_turn=hero_head_turn,
        )
        cam_target = (head_x, head_y + 24.0)
        if scene.action in ("dig", "sharpen", "breakthrough", "celebrate", "stand_tall"):
            burst = (hx, hy)

        if scene.counter:
            c_lbl = str(scene.counter.get("label", "REPS")).upper()
            c_start = int(scene.counter.get("start", 0))
            c_end = int(scene.counter.get("end", 25))
            c_val = int(round(_lerp(c_start, c_end, _ease_in_out(progress))))
            cnt_fnt = load_font(68, bold=True)
            lbl_fnt = load_font(34, bold=True)
            val_txt = "INF" if scene.counter.get("infinity") and progress > 0.88 else str(c_val)
            vw = draw.textbbox((0, 0), val_txt, font=cnt_fnt)[2]
            lw = draw.textbbox((0, 0), c_lbl, font=lbl_fnt)[2]
            draw.text(((WIDTH - vw) // 2, 430), val_txt, font=cnt_fnt, fill=theme["accent"])
            draw.text(((WIDTH - lw) // 2, 515), c_lbl, font=lbl_fnt, fill=(235, 240, 248))

        if scene.label:
            lbl_y = head_y - (205 if scene.action in ("celebrate", "stand_tall", "breakthrough") else 138)
            _draw_concept_label(draw, scene.label, char_x, lbl_y, color=theme["accent"])
        if scene.speech_bubble:
            _draw_speech_bubble(draw, scene.speech_bubble, head_x, head_y)

    if cam_target is not None:
        cam_mode = str(scene.camera or ("wide" if cartoon_style else "")).lower().strip()
        zoom = 1.0
        if cam_mode == "close_up":
            zoom = _lerp(1.64, 1.78, _ease_in_out(progress))
        elif cam_mode == "medium":
            zoom = _lerp(1.32, 1.44, _ease_in_out(progress))
        elif cam_mode == "zoom_in":
            zoom = _lerp(1.0, 1.65, _ease_in_out(progress))
        elif cam_mode == "zoom_out":
            zoom = _lerp(1.65, 1.0, _ease_in_out(progress))
        elif cam_mode == "wide":
            zoom = _lerp(1.00, 1.06, _ease_in_out(progress))
        elif cam_mode:
            try:
                zoom = _clamp(float(cam_mode), 1.0, 2.4)
            except ValueError:
                zoom = 1.0
        if zoom > 1.015:
            stage_h = 1310
            cw, ch = WIDTH / zoom, stage_h / zoom
            focus_y = cam_target[1] + 28.0 if zoom > 1.15 else _lerp(stage_h * 0.50, cam_target[1] + 50.0, _clamp((zoom - 1.0) * 3.0, 0.0, 1.0))
            cx = _clamp(cam_target[0], cw * 0.5, WIDTH - cw * 0.5)
            cy = _clamp(focus_y, ch * 0.5, stage_h - ch * 0.5)
            x0, y0 = int(round(cx - cw * 0.5)), int(round(cy - ch * 0.5))
            x1, y1 = min(WIDTH, int(round(x0 + cw))), min(stage_h, int(round(y0 + ch)))
            stage_crop = frame.crop((x0, y0, x1, y1)).resize((WIDTH, stage_h), Image.Resampling.BICUBIC)
            frame.paste(stage_crop, (0, 0))
            draw = ImageDraw.Draw(frame)
            if not cartoon_style:
                draw.line([(0, stage_h), (WIDTH, stage_h)], fill=theme["accent"], width=4)
            if burst is not None:
                burst = ((burst[0] - x0) * (WIDTH / max(1, x1 - x0)), (burst[1] - y0) * (stage_h / max(1, y1 - y0)))

    if scene.thermometer:
        frame = _draw_thermometer_hud(frame, scene.thermometer, progress, scene_t, theme)
        draw = ImageDraw.Draw(frame)

    if scene.weather != "coins":
        _draw_weather_and_particles(draw, scene_t, theme, scene.weather, burst_origin=burst)
    elif burst is not None:
        _draw_weather_and_particles(draw, scene_t, theme, "none", burst_origin=burst)

    if scene.subtitle:
        _draw_silent_subtitle(draw, scene.subtitle)

    caption_text = scene.caption or scene.narration
    show_hook_banner = bool(hook) and not scene.multi_track and not scene.vertical_split
    if caption_text or show_hook_banner:
        _draw_captions(draw, caption_text, hook, progress, theme["accent"], show_hook=show_hook_banner, pill_hook=cartoon_style)

    if show_progress_bar:
        bar_w = int((WIDTH - 160) * progress)
        draw.rectangle([80, 120, WIDTH - 80, 128], fill=(42, 46, 58))
        draw.rectangle([80, 120, 80 + bar_w, 128], fill=theme["accent"])

    if watermark:
        wm_font = load_font(28, bold=False)
        wb = draw.textbbox((0, 0), watermark, font=wm_font)
        wm_col = (232, 238, 248) if cartoon_style else (130, 136, 150)
        draw.text(((WIDTH - (wb[2] - wb[0])) // 2, 1660), watermark, font=wm_font, fill=wm_col)

    return frame


def _draw_silent_subtitle(draw: ImageDraw.ImageDraw, subtitle: str) -> None:
    """Clean cinematic film subtitle with dark outline and no heavy box."""
    if not subtitle.strip():
        return
    fnt = load_font(48, bold=True)
    lines = _wrap_text(draw, subtitle.strip(), fnt, WIDTH - 140)[:2]
    y = 1385
    for ln in lines:
        tw, th = draw.textbbox((0, 0), ln, font=fnt)[2:4]
        x = (WIDTH - tw) // 2
        for dx, dy in [(-3, 0), (3, 0), (0, -3), (0, 3), (3, 3)]:
            draw.text((x + dx, y + dy), ln, font=fnt, fill=(8, 10, 14))
        draw.text((x, y), ln, font=fnt, fill=(250, 250, 252))
        y += th + 18


def _render_vertical_split(
    draw: ImageDraw.ImageDraw,
    scene: SceneSpec,
    scene_t: float,
    progress: float,
    theme: dict[str, tuple[int, int, int]],
    cartoon_style: bool = False,
) -> None:
    """Render left vs right vertical split-screen comparison (e.g., 11:01 PM You vs Disciplined You)."""
    vs = scene.vertical_split or {}
    mid_x = WIDTH // 2
    ground_y = 1260.0

    # Left and right wall & floor slabs (rich colorful contrast in cartoon_3d)
    if cartoon_style:
        draw.rectangle([0, 0, mid_x, int(ground_y)], fill=(30, 41, 59))
        draw.rectangle([0, int(ground_y), mid_x, HEIGHT], fill=(22, 30, 46))
        draw.rectangle([mid_x, int(ground_y), WIDTH, HEIGHT], fill=theme["ground"])
    else:
        draw.rectangle([0, int(ground_y), mid_x, HEIGHT], fill=(20, 24, 34))
        draw.rectangle([mid_x, int(ground_y), WIDTH, HEIGHT], fill=(26, 28, 38))
    draw.line([(0, int(ground_y)), (mid_x, int(ground_y))], fill=(120, 132, 152), width=4)
    draw.line([(mid_x, int(ground_y)), (WIDTH, int(ground_y))], fill=theme["accent"], width=4)

    # Top labels & optional clock
    left_label = str(vs.get("left_label", "YOU")).upper()
    right_label = str(vs.get("right_label", "DISCIPLINED YOU")).upper()
    clock_text = str(vs.get("clock_text", "")).upper()

    lbl_fnt = load_font(34, bold=True)
    clk_fnt = load_font(60, bold=True)
    for cx, txt, col in [
        (mid_x * 0.5, left_label, (186, 194, 210)),
        (mid_x * 1.5, right_label, theme["accent"]),
    ]:
        tw = draw.textbbox((0, 0), txt, font=lbl_fnt)[2]
        draw.text((cx - tw * 0.5, 255), txt, font=lbl_fnt, fill=col)
        if clock_text:
            cw = draw.textbbox((0, 0), clock_text, font=clk_fnt)[2]
            draw.text((cx - cw * 0.5, 315), clock_text, font=clk_fnt, fill=(248, 250, 255))

    # Left scene (window + bed or desk)
    left_prop = str(vs.get("left_prop", "bed"))
    if left_prop == "bed":
        draw.rectangle([90, ground_y - 420, 280, ground_y - 240], fill=(18, 28, 52), outline=(66, 76, 98), width=4)
        draw.rounded_rectangle([80, ground_y - 115, 450, ground_y - 35], radius=14, fill=(42, 52, 74), outline=(88, 102, 130), width=3)
    else:
        draw.rectangle([100, ground_y - 115, 420, ground_y - 95], fill=(56, 48, 42))
        draw.line([(130, ground_y - 95), (130, ground_y)], fill=(56, 48, 42), width=8)
        draw.line([(390, ground_y - 95), (390, ground_y)], fill=(56, 48, 42), width=8)

    left_action = str(vs.get("left_action", "bed_phone"))
    _draw_stickman(
        draw,
        265.0 + math.sin(scene_t * 1.1) * 6.0,
        ground_y,
        left_action,
        scene_t,
        progress,
        scale=1.10 if cartoon_style else 1.02,
        color=theme["stick"] if cartoon_style else theme["npc"],
        accent=(148, 163, 184) if cartoon_style else theme["npc"],
        is_hero=False,
        emotion="sad" if cartoon_style else "none",
        cartoon_style=cartoon_style,
        outfit={"sweater": "#64748b", "scarf": "#475569", "shoes": "#1e293b"} if cartoon_style else None,
    )
    if str(vs.get("left_prop", "bed")) == "bed":
        # Subtle flickering phone glow beam on late-night sleeper side
        glow_r = 16 + int(5 * math.sin(scene_t * 3.8))
        draw.ellipse([265 - glow_r, ground_y - 175 - glow_r, 265 + glow_r, ground_y - 175 + glow_r], outline=(96, 165, 250), width=3)

    # Right scene (desk + lamp or pull-up/summit)
    right_prop = str(vs.get("right_prop", "desk"))
    if right_prop == "desk":
        draw.rectangle([mid_x + 260, ground_y - 420, mid_x + 450, ground_y - 240], fill=(22, 34, 58), outline=(92, 108, 138), width=4)
        draw.rectangle([mid_x + 110, ground_y - 115, mid_x + 430, ground_y - 95], fill=(64, 54, 46), outline=theme["accent"], width=2)
        draw.line([(mid_x + 140, ground_y - 95), (mid_x + 140, ground_y)], fill=(64, 54, 46), width=8)
        draw.line([(mid_x + 400, ground_y - 95), (mid_x + 400, ground_y)], fill=(64, 54, 46), width=8)
        draw.polygon([(mid_x + 310, ground_y - 210), (mid_x + 370, ground_y - 210), (mid_x + 405, ground_y - 115), (mid_x + 275, ground_y - 115)], fill=(68, 60, 32))
    elif right_prop == "gym_bar":
        draw.line([(mid_x + 90, ground_y), (mid_x + 90, ground_y - 420)], fill=(74, 78, 90), width=10)
        draw.line([(WIDTH - 90, ground_y), (WIDTH - 90, ground_y - 420)], fill=(74, 78, 90), width=10)
        draw.line([(mid_x + 90, ground_y - 420), (WIDTH - 90, ground_y - 420)], fill=theme["accent"], width=9)

    right_action = str(vs.get("right_action", "study"))
    rx_pos = mid_x + 270.0 if right_action == "pull_up" else _lerp(mid_x + 225.0, mid_x + 280.0, min(1.0, progress * 1.8))
    _draw_stickman(
        draw,
        rx_pos,
        ground_y,
        right_action,
        scene_t,
        progress,
        scale=1.14 if cartoon_style else 1.04,
        color=theme["stick"],
        accent=theme["accent"],
        is_hero=True,
        emotion="winning" if cartoon_style else "none",
        cartoon_style=cartoon_style,
        outfit={"sweater": theme.get("outfit", theme["accent"]), "scarf": theme.get("scarf", (16, 185, 129))} if cartoon_style else None,
    )

    # Crisp center vertical split line
    draw.rectangle([mid_x - 4, 210, mid_x + 4, HEIGHT - 285], fill=(235, 240, 250))


async def _synthesize_edge_tts(text: str, out_mp3: Path, voice: str, rate: str) -> None:
    import asyncio
    import inspect
    import ssl

    try:
        edge_tts = importlib.import_module("edge_tts")
    except ModuleNotFoundError as exc:
        raise RuntimeError("edge-tts is not installed. Run: pip install edge-tts") from exc

    ca_file = os.environ.get("SSL_CERT_FILE", "").strip()
    supports_connector = "connector" in inspect.signature(edge_tts.Communicate).parameters
    custom_ssl_ctx = ssl.create_default_context(cafile=ca_file) if (ca_file and os.path.exists(ca_file)) else None
    if custom_ssl_ctx is not None:
        # edge-tts 7.x passes module-level SSL_CTX to aiohttp.ClientSession, overriding connector SSL.
        for mod_name in ("edge_tts.network", "edge_tts.communicate"):
            try:
                mod = importlib.import_module(mod_name)
                if hasattr(mod, "SSL_CTX"):
                    setattr(mod, "SSL_CTX", custom_ssl_ctx)
            except ModuleNotFoundError:
                pass

    last_exc: Exception | None = None
    for attempt in range(6):
        connector = None
        try:
            kwargs: dict[str, Any] = {"text": text, "voice": voice, "rate": rate}
            if supports_connector and custom_ssl_ctx is not None:
                aiohttp = importlib.import_module("aiohttp")
                connector = aiohttp.TCPConnector(ssl=custom_ssl_ctx)
                kwargs["connector"] = connector
            comm = edge_tts.Communicate(**kwargs)
            await comm.save(str(out_mp3))
            await asyncio.sleep(0.6)
            return
        except Exception as exc:
            last_exc = exc
            if attempt < 5:
                await asyncio.sleep(1.5 * (1.6**attempt))
        finally:
            if connector is not None:
                await connector.close()
    raise RuntimeError(f"edge-tts failed after 6 attempts: {last_exc}") from last_exc


def synthesize_speech(text: str, out_mp3: Path, voice: str, rate: str) -> float:
    """Generate TTS MP3 and return its duration in seconds using ffprobe."""
    import asyncio

    asyncio.run(_synthesize_edge_tts(text, out_mp3, voice=voice, rate=rate))
    return probe_duration(out_mp3)


def probe_duration(media_path: Path) -> float:
    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        raise RuntimeError("ffprobe not found in PATH")
    res = subprocess.run(
        [
            ffprobe,
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(media_path),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    return float(res.stdout.strip())


def _mix_stereo(
    buf: np.ndarray,
    start_idx: int,
    mono: np.ndarray,
    gain: float = 1.0,
    pan: float = 0.0,
) -> None:
    """Mix a 1D waveform cleanly into a (2, N) stereo buffer with constant-power panning (-1..1)."""
    if start_idx >= buf.shape[1] or mono.size == 0:
        return
    if start_idx < 0:
        mono = mono[-start_idx:]
        start_idx = 0
    end_idx = min(buf.shape[1], start_idx + mono.size)
    seg = mono[: end_idx - start_idx] * gain
    angle = (max(-1.0, min(1.0, pan)) + 1.0) * (math.pi * 0.25)
    buf[0, start_idx:end_idx] += seg * math.cos(angle)
    buf[1, start_idx:end_idx] += seg * math.sin(angle)


def _felt_piano_note(freq: float, dur_sec: float, sr: int, velocity: float = 1.0) -> np.ndarray:
    """Warm felt/upright cinema piano note with string unison, soft hammer transient, and natural decay."""
    n = max(1, int(dur_sec * sr))
    t = np.linspace(0.0, dur_sec, n, endpoint=False, dtype=np.float32)
    attack = 1.0 - np.exp(-t * 140.0)
    decay_rate = 1.15 + (freq / 440.0) * 0.95
    env_body = attack * np.exp(-t * decay_rate)
    env_harm = attack * np.exp(-t * (decay_rate * 2.1 + 1.4))
    # Subtle string unison detune + soft hammer warmth (no harsh buzzing highs)
    core = (
        0.52 * np.sin(2.0 * np.pi * freq * t)
        + 0.24 * np.sin(2.0 * np.pi * (freq * 1.0014) * t)
        + 0.24 * np.sin(2.0 * np.pi * (freq * 0.9986) * t)
    )
    overtones = (
        0.26 * np.sin(2.0 * np.pi * (freq * 2.0) * t)
        + 0.09 * np.sin(2.0 * np.pi * (freq * 3.0) * t)
        + 0.03 * np.sin(2.0 * np.pi * (freq * 4.0) * t)
    )
    hammer = 0.07 * np.exp(-t * 180.0) * np.sin(2.0 * np.pi * min(1800.0, freq * 2.5) * t)
    fade_out = min(n, int(0.06 * sr))
    sig = (core * env_body + overtones * env_harm + hammer) * velocity
    if fade_out > 0:
        sig[-fade_out:] *= np.linspace(1.0, 0.0, fade_out, dtype=np.float32)
    return sig


def _warm_string_pad(freqs: list[float], dur_sec: float, sr: int, rng: np.random.Generator) -> np.ndarray:
    """Lush detuned stereo orchestral string/synth chord swell (2, N)."""
    n = max(1, int(dur_sec * sr))
    t = np.linspace(0.0, dur_sec, n, endpoint=False, dtype=np.float32)
    stereo = np.zeros((2, n), dtype=np.float32)
    atk_s = min(0.65, dur_sec * 0.28)
    rel_s = min(0.85, dur_sec * 0.30)
    env = np.ones(n, dtype=np.float32)
    atk_n = max(1, int(atk_s * sr))
    rel_n = max(1, int(rel_s * sr))
    env[:atk_n] = np.linspace(0.0, 1.0, atk_n, dtype=np.float32) ** 1.4
    env[-rel_n:] *= np.linspace(1.0, 0.0, rel_n, dtype=np.float32) ** 1.3

    for f in freqs:
        for detune, pan, ph_off in ((0.9965, -0.58, 0.0), (1.0, 0.0, 1.1), (1.0036, 0.58, 2.3)):
            ph = float(rng.uniform(0.0, math.tau)) + ph_off
            df = f * detune
            # Smooth cello/string tone using rolled-off harmonics + slow vibrato
            vib = 1.0 + 0.0022 * np.sin(2.0 * np.pi * 4.8 * t + ph_off)
            tone = (
                0.62 * np.sin(2.0 * np.pi * df * vib * t + ph)
                + 0.24 * np.sin(2.0 * np.pi * (df * 2.0) * vib * t + ph)
                + 0.10 * np.sin(2.0 * np.pi * (df * 3.0) * t + ph)
                + 0.04 * np.sin(2.0 * np.pi * (df * 4.0) * t + ph)
            )
            _mix_stereo(stereo, 0, tone * env, gain=0.22 / max(1, len(freqs)), pan=pan)
    return stereo


def _sub_kick(sr: int, dur_sec: float = 0.42, f_start: float = 148.0, f_end: float = 42.0, drive: float = 1.8) -> np.ndarray:
    """Punchy cinema / 808 kick with sweeping downward pitch envelope and soft saturation."""
    n = max(1, int(dur_sec * sr))
    t = np.linspace(0.0, dur_sec, n, endpoint=False, dtype=np.float32)
    freq_env = f_end + (f_start - f_end) * np.exp(-t * 36.0)
    phase = np.cumsum(2.0 * np.pi * freq_env / sr)
    amp = np.exp(-t * 7.5) * (1.0 - np.exp(-t * 450.0))
    click = 0.24 * np.exp(-t * 240.0) * np.sin(2.0 * np.pi * 920.0 * t)
    body = np.tanh((np.sin(phase) * amp + click) * drive) / math.tanh(drive)
    fade = min(n, int(0.03 * sr))
    if fade > 0:
        body[-fade:] *= np.linspace(1.0, 0.0, fade, dtype=np.float32)
    return body.astype(np.float32)


def _cinematic_boom(sr: int, dur_sec: float = 1.9) -> np.ndarray:
    """Deep movie-trailer sub impact boom for major scene turns and breakthroughs."""
    n = max(1, int(dur_sec * sr))
    t = np.linspace(0.0, dur_sec, n, endpoint=False, dtype=np.float32)
    freq_env = 32.0 + 72.0 * np.exp(-t * 9.0)
    phase = np.cumsum(2.0 * np.pi * freq_env / sr)
    sub = np.sin(phase) * np.exp(-t * 2.1) * (1.0 - np.exp(-t * 160.0))
    punch = 0.35 * np.exp(-t * 18.0) * np.sin(2.0 * np.pi * 95.0 * t)
    return np.tanh((sub + punch) * 1.4).astype(np.float32)


def _riser_whoosh(dur_sec: float, sr: int, rng: np.random.Generator) -> np.ndarray:
    """Swelling airy riser whoosh leading cleanly into a cut/drop."""
    n = max(1, int(dur_sec * sr))
    t = np.linspace(0.0, 1.0, n, endpoint=False, dtype=np.float32)
    noise = rng.standard_normal(n).astype(np.float32)
    smooth = np.convolve(noise, np.ones(16, dtype=np.float32) / 16.0, mode="same")
    sweep = np.sin(2.0 * np.pi * (85.0 + 340.0 * (t ** 2.4)) * np.linspace(0.0, dur_sec, n, dtype=np.float32))
    env = (t ** 2.6) * np.minimum(1.0, (1.0 - t) / 0.04)
    return ((smooth * 0.45 + sweep * 0.25) * env).astype(np.float32)


def _snare_or_hat(sr: int, rng: np.random.Generator, is_hat: bool = True) -> np.ndarray:
    """Clean brushed hi-hat or soft cinematic clap/snare hit."""
    dur = 0.075 if is_hat else 0.19
    n = max(1, int(dur * sr))
    t = np.linspace(0.0, dur, n, endpoint=False, dtype=np.float32)
    noise = rng.standard_normal(n).astype(np.float32)
    # Simple 1-pole high-pass difference for airy shimmer
    hp = np.diff(noise, prepend=noise[0]) * 0.55
    if is_hat:
        return (hp * np.exp(-t * 58.0) * 0.35).astype(np.float32)
    body = 0.32 * np.exp(-t * 28.0) * np.sin(2.0 * np.pi * (195.0 - 75.0 * t * 4.0) * t)
    snare = hp * np.exp(-t * 19.0) * 0.50 + body
    return snare.astype(np.float32)


def _footstep_sfx(sr: int, pitch_shift: float = 1.0) -> np.ndarray:
    """Brisk energetic running sneaker footstep thud."""
    dur = 0.095
    n = max(1, int(dur * sr))
    t = np.linspace(0.0, dur, n, endpoint=False, dtype=np.float32)
    f_env = (42.0 + 70.0 * np.exp(-t * 48.0)) * pitch_shift
    ph = np.cumsum(2.0 * np.pi * f_env / sr)
    thud = np.sin(ph) * np.exp(-t * 36.0) * 0.55
    snap = np.sin(2.0 * np.pi * 620.0 * pitch_shift * t) * np.exp(-t * 110.0) * 0.22
    return (thud + snap).astype(np.float32)


def _fall_whistle_sfx(sr: int, dur_sec: float = 0.44) -> np.ndarray:
    """Descending cartoon/cinema fall pitch drop ending in a low thud."""
    n = max(1, int(dur_sec * sr))
    t = np.linspace(0.0, dur_sec, n, endpoint=False, dtype=np.float32)
    freq = 540.0 * np.exp(-t * 3.4) + 95.0
    ph = np.cumsum(2.0 * np.pi * freq / sr)
    whistle = np.sin(ph) * np.sin(np.pi * np.minimum(1.0, t / (dur_sec * 0.85))) * 0.36
    thud_t = np.maximum(0.0, t - dur_sec * 0.78)
    thud = np.where(t >= dur_sec * 0.78, np.sin(2.0 * np.pi * 58.0 * thud_t) * np.exp(-thud_t * 28.0) * 0.55, 0.0)
    return (whistle + thud).astype(np.float32)


def _coin_clink_sfx(sr: int, pitch_shift: float = 1.0) -> np.ndarray:
    """Crisp bright metallic coin chime."""
    dur = 0.28
    n = max(1, int(dur * sr))
    t = np.linspace(0.0, dur, n, endpoint=False, dtype=np.float32)
    c1 = np.sin(2.0 * np.pi * 1975.5 * pitch_shift * t) * np.exp(-t * 18.0)
    c2 = np.sin(2.0 * np.pi * 2637.0 * pitch_shift * t) * np.exp(-t * 22.0)
    return ((c1 * 0.45 + c2 * 0.35) * (1.0 - np.exp(-t * 500.0))).astype(np.float32)


def _confetti_pop_sfx(sr: int, rng: np.random.Generator) -> np.ndarray:
    """Crisp celebratory burst + bright high sparkle."""
    dur = 0.18
    n = max(1, int(dur * sr))
    t = np.linspace(0.0, dur, n, endpoint=False, dtype=np.float32)
    noise = rng.standard_normal(n).astype(np.float32)
    pop = np.sin(2.0 * np.pi * 180.0 * np.exp(-t * 24.0) * t) * np.exp(-t * 32.0) * 0.50
    fizz = np.diff(noise, prepend=noise[0]) * np.exp(-t * 26.0) * 0.38
    return (pop + fizz).astype(np.float32)


def _phone_chime_sfx(sr: int) -> np.ndarray:
    """Soft muted late-night notification blip for bed_phone scrolling scenes."""
    dur = 0.15
    n = max(1, int(dur * sr))
    t = np.linspace(0.0, dur, n, endpoint=False, dtype=np.float32)
    b1 = np.where(t < 0.06, np.sin(2.0 * np.pi * 1320.0 * t) * np.exp(-t * 40.0), 0.0)
    b2 = np.where(t >= 0.055, np.sin(2.0 * np.pi * 1760.0 * (t - 0.055)) * np.exp(-(t - 0.055) * 35.0), 0.0)
    return ((b1 + b2) * 0.28).astype(np.float32)


def _pickaxe_hit_sfx(sr: int, rng: np.random.Generator) -> np.ndarray:
    """Sharp metallic tool strike + short rock crunch."""
    dur = 0.16
    n = max(1, int(dur * sr))
    t = np.linspace(0.0, dur, n, endpoint=False, dtype=np.float32)
    clink = (np.sin(2.0 * np.pi * 1560.0 * t) + 0.6 * np.sin(2.0 * np.pi * 2480.0 * t)) * np.exp(-t * 34.0) * 0.36
    crunch = rng.standard_normal(n).astype(np.float32) * np.exp(-t * 28.0) * 0.25
    return (clink + crunch).astype(np.float32)


def _jump_whoosh_sfx(sr: int, dur_sec: float = 0.28) -> np.ndarray:
    """Bright upward air sweep synced to athletic jump takeoff."""
    n = max(1, int(dur_sec * sr))
    t = np.linspace(0.0, dur_sec, n, endpoint=False, dtype=np.float32)
    freq = 180.0 * np.exp(t * 5.2)
    ph = np.cumsum(2.0 * np.pi * freq / sr)
    env = np.sin(np.pi * np.minimum(1.0, t / dur_sec))
    return (np.sin(ph) * env * 0.34).astype(np.float32)


def _landing_thud_sfx(sr: int) -> np.ndarray:
    """Heavy low ground-impact thud when landing short."""
    dur = 0.24
    n = max(1, int(dur * sr))
    t = np.linspace(0.0, dur, n, endpoint=False, dtype=np.float32)
    f_env = 38.0 + 92.0 * np.exp(-t * 34.0)
    ph = np.cumsum(2.0 * np.pi * f_env / sr)
    return (np.tanh(np.sin(ph) * np.exp(-t * 15.0) * 1.6) * 0.62).astype(np.float32)


def _block_pop_sfx(sr: int, pitch_shift: float = 1.0) -> np.ndarray:
    """Crisp tactile upward pop when a new goal step block rises into place."""
    dur = 0.14
    n = max(1, int(dur * sr))
    t = np.linspace(0.0, dur, n, endpoint=False, dtype=np.float32)
    f_env = (260.0 + 380.0 * (1.0 - np.exp(-t * 42.0))) * pitch_shift
    ph = np.cumsum(2.0 * np.pi * f_env / sr)
    return (np.sin(ph) * np.exp(-t * 28.0) * (1.0 - np.exp(-t * 400.0)) * 0.44).astype(np.float32)


def _idea_ping_sfx(sr: int) -> np.ndarray:
    """Warm sparkling lightbulb discovery ping (two ascending harmonics)."""
    dur = 0.48
    n = max(1, int(dur * sr))
    t = np.linspace(0.0, dur, n, endpoint=False, dtype=np.float32)
    n1 = np.sin(2.0 * np.pi * 1318.5 * t) * np.exp(-t * 9.5) * 0.34
    t2 = np.maximum(0.0, t - 0.085)
    n2 = np.where(t >= 0.085, np.sin(2.0 * np.pi * 1975.5 * t2) * np.exp(-t2 * 7.5) * 0.36, 0.0)
    return ((n1 + n2) * (1.0 - np.exp(-t * 500.0))).astype(np.float32)


def _warm_sub_bass(freq: float, dur_sec: float, sr: int) -> np.ndarray:
    """Rounded atmospheric slowed sub-bass swell adding cinema weight underneath chords."""
    n = max(1, int(dur_sec * sr))
    t = np.linspace(0.0, dur_sec, n, endpoint=False, dtype=np.float32)
    att = np.minimum(1.0, t / 0.14)
    rel = np.minimum(1.0, np.maximum(0.0, dur_sec - t) / 0.22)
    wave_s = 0.80 * np.sin(2.0 * np.pi * freq * t) + 0.20 * np.sin(2.0 * np.pi * freq * 2.0 * t)
    return (np.tanh(wave_s * 1.25) * att * rel * 0.42).astype(np.float32)


def _stereo_hall_reverb(stereo: np.ndarray, sr: int, wet: float = 0.34) -> np.ndarray:
    """Multi-tap warm stereo cathedral/hall reverb using pure NumPy vector delays."""
    n = stereo.shape[1]
    wet_buf = np.zeros_like(stereo)
    taps_l = [(0.023, 0.34), (0.041, 0.27), (0.067, 0.21), (0.103, 0.16), (0.157, 0.11), (0.229, 0.07)]
    taps_r = [(0.029, 0.34), (0.047, 0.27), (0.073, 0.21), (0.113, 0.16), (0.167, 0.11), (0.241, 0.07)]
    for (dl, gl), (dr, gr) in zip(taps_l, taps_r):
        sl = int(dl * sr)
        sr_d = int(dr * sr)
        if 0 < sl < n:
            wet_buf[0, sl:] += stereo[0, :-sl] * gl + stereo[1, :-sl] * (gl * 0.35)
        if 0 < sr_d < n:
            wet_buf[1, sr_d:] += stereo[1, :-sr_d] * gr + stereo[0, :-sr_d] * (gr * 0.35)

    # Warm high-frequency damping on the reverb tail so reflections sound lush, never metallic
    damp = np.ones(9, dtype=np.float32) / 9.0
    wet_buf[0] = np.convolve(wet_buf[0], damp, mode="same")
    wet_buf[1] = np.convolve(wet_buf[1], damp, mode="same")
    return stereo * (1.0 - wet * 0.35) + wet_buf * wet


def synthesize_ambient_wav(
    out_wav: Path,
    duration_sec: float,
    sample_rate: int = 24000,
    rich_pulse: bool = False,
    music_style: str = "auto",
    has_rain: bool = False,
    stereo: bool = False,
    scene_cues: list[dict[str, Any]] | None = None,
) -> None:
    """Compose stereo/mono multi-track cinema score with chord progressions, felt piano, strings, 808s, and hall reverb."""
    n_samples = max(1, int(duration_sec * sample_rate))
    rng = np.random.default_rng(1337)
    buf = np.zeros((2, n_samples), dtype=np.float32)

    style = music_style
    if style == "auto":
        style = "dark_pulse" if rich_pulse else "drone"

    cues = scene_cues or []

    def _add_chord_prog(bars: list[tuple[list[float], list[float], list[float]]], bar_dur: float, start_s: float = 0.0, end_s: float = duration_sec, intensity: float = 1.0, arp_rate: float = 0.5, add_drums: bool = False) -> None:
        bar_idx = 0
        cur = start_s
        while cur < end_s - 0.15:
            b_end = min(end_s, cur + bar_dur)
            dur = b_end - cur
            bass_freqs, pad_freqs, arp_freqs = bars[bar_idx % len(bars)]

            # Lush string/cello pad per bar
            pad = _warm_string_pad(pad_freqs, dur + 0.35, sample_rate, rng)
            s_i = int(cur * sample_rate)
            e_i = min(n_samples, s_i + pad.shape[1])
            buf[:, s_i:e_i] += pad[:, : e_i - s_i] * (0.52 * intensity)

            # Deep bass piano / cello root + rounded slowed sub-bass swell on bar downbeat
            for bf in bass_freqs:
                root_note = _felt_piano_note(bf, min(3.4, dur + 0.8), sample_rate, velocity=0.90 * intensity)
                _mix_stereo(buf, s_i, root_note, gain=0.45, pan=-0.12)
                if intensity >= 0.72:
                    sub_b = _warm_sub_bass(bf * (0.5 if bf >= 95.0 else 1.0), dur + 0.18, sample_rate)
                    _mix_stereo(buf, s_i, sub_b, gain=0.34 * min(1.15, intensity), pan=0.0)

            # Expressive human-timed upper piano motif / arpeggio
            nt = cur
            step_idx = 0
            while nt < b_end - 0.08:
                nf = arp_freqs[step_idx % len(arp_freqs)]
                jitter = float(rng.uniform(-0.008, 0.008))
                n_start = max(0, int((nt + jitter) * sample_rate))
                vel = (0.68 + 0.22 * math.sin(step_idx * 0.9)) * intensity
                note = _felt_piano_note(nf, min(2.4, arp_rate * 2.8), sample_rate, velocity=vel)
                pan_pos = -0.25 + 0.50 * ((step_idx % 4) / 3.0)
                _mix_stereo(buf, n_start, note, gain=0.42, pan=pan_pos)
                nt += arp_rate
                step_idx += 1

            # Modern punchy cinema beat when intensity calls for it
            if add_drums:
                beat_step = bar_dur / 4.0
                for b in range(4):
                    bt = cur + b * beat_step
                    if bt >= b_end:
                        break
                    bi = int(bt * sample_rate)
                    if b in (0, 2):
                        _mix_stereo(buf, bi, _sub_kick(sample_rate, f_start=145.0, f_end=42.0), gain=0.58 * intensity, pan=0.0)
                    else:
                        _mix_stereo(buf, bi, _snare_or_hat(sample_rate, rng, is_hat=False), gain=0.38 * intensity, pan=0.05)
                    # Subtle offbeat shaker / hat
                    hi = int((bt + beat_step * 0.5) * sample_rate)
                    _mix_stereo(buf, hi, _snare_or_hat(sample_rate, rng, is_hat=True), gain=0.22 * intensity, pan=-0.18 if b % 2 else 0.18)

            cur += bar_dur
            bar_idx += 1

    # Chord voicings: (bass roots, warm string triad/7th, expressive piano melody notes)
    minor_ache = [
        ([110.0], [220.0, 261.63, 329.63, 493.88], [329.63, 440.0, 493.88, 523.25]),  # Am9
        ([87.31], [174.61, 220.0, 261.63, 329.63], [261.63, 329.63, 440.0, 392.00]),  # Fmaj7
        ([146.83], [146.83, 220.0, 261.63, 329.63], [329.63, 293.66, 261.63, 329.63]),  # Dm9
        ([98.00], [196.00, 246.94, 293.66, 392.00], [293.66, 392.00, 440.00, 392.00]),  # G6
    ]
    heroic_rise = [
        ([87.31], [174.61, 261.63, 329.63, 440.0], [440.0, 523.25, 659.25, 587.33]),  # Fmaj7 soaring
        ([98.00], [196.00, 293.66, 392.00, 493.88], [392.0, 493.88, 587.33, 659.25]),  # G6 lift
        ([110.0], [220.0, 329.63, 440.0, 523.25], [523.25, 659.25, 880.00, 783.99]),  # Am triumph
        ([130.81], [261.63, 329.63, 392.00, 493.88], [523.25, 659.25, 783.99, 659.25]),  # Cmaj7
    ]
    dark_chase = [
        ([65.41], [130.81, 196.00, 233.08, 311.13], [311.13, 293.66, 261.63, 392.00]),  # Cm7
        ([103.83], [207.65, 261.63, 311.13, 392.00], [392.00, 311.13, 261.63, 311.13]),  # Abmaj7
        ([77.78], [155.56, 233.08, 311.13, 392.00], [311.13, 392.00, 466.16, 392.00]),  # Ebmaj7
        ([116.54], [233.08, 293.66, 349.23, 466.16], [349.23, 466.16, 523.25, 466.16]),  # Bb6
    ]
    dawn_bloom = [
        ([130.81], [261.63, 329.63, 392.00, 493.88], [523.25, 659.25, 783.99, 659.25]),  # Cmaj7
        ([123.47], [246.94, 293.66, 392.00, 493.88], [493.88, 587.33, 783.99, 587.33]),  # G/B
        ([110.00], [220.00, 261.63, 329.63, 440.00], [440.00, 523.25, 659.25, 523.25]),  # Am7
        ([87.31], [174.61, 220.00, 261.63, 392.00], [392.00, 440.00, 523.25, 659.25]),  # Fadd9
    ]
    gym_drive = [
        ([82.41], [164.81, 246.94, 329.63, 392.00], [329.63, 392.00, 493.88, 659.25]),  # Em power
        ([98.00], [196.00, 293.66, 392.00, 493.88], [392.00, 493.88, 587.33, 783.99]),  # G drive
        ([110.00], [220.00, 329.63, 440.00, 523.25], [440.00, 523.25, 659.25, 880.00]),  # Am surge
        ([123.47], [246.94, 369.99, 493.88, 587.33], [493.88, 587.33, 739.99, 987.77]),  # B peak
    ]
    lofi_sleep = [
        ([130.81], [261.63, 311.13, 392.00], [392.00, 311.13]),  # Soft Cm7 lullaby
        ([103.83], [207.65, 261.63, 311.13], [311.13, 261.63]),  # Abmaj7 calm
    ]

    if len(cues) >= 2:
        # Movie-grade per-scene AND per-action beat scoring (never freezes one flat loop across emotional turns)
        sfx_gain = 1.0 if rich_pulse else 0.78
        tick_idx = 0
        for sc_idx, sc_c in enumerate(cues):
            s0 = float(sc_c.get("start", 0.0))
            s1 = float(sc_c.get("end", s0))
            sdur = s1 - s0
            if sdur <= 0.05:
                continue
            act = str(sc_c.get("action", "walk")).lower()
            emo = str(sc_c.get("emotion", "none")).lower()
            prop_s = str(sc_c.get("prop", "none")).lower()
            weather_s = str(sc_c.get("weather", "none")).lower()
            is_q = bool(sc_c.get("is_quote"))
            has_vs = bool(sc_c.get("has_vertical_split"))
            chart_fall = bool(sc_c.get("chart_falling"))

            # Crisp cut transition sound between non-ending scenes (swells harder into breakthroughs/wins)
            if sc_idx > 0 and not is_q:
                prev_act = str(cues[sc_idx - 1].get("action", "")).lower()
                is_big_turn = act in ("breakthrough", "celebrate", "stand_tall") and prev_act in ("fall", "kneel", "bow", "walk_away_sad")
                if is_big_turn:
                    _mix_stereo(buf, max(0, int((s0 - 0.42) * sample_rate)), _riser_whoosh(0.45, sample_rate, rng), gain=0.52 * sfx_gain, pan=0.0)
                    _mix_stereo(buf, int(s0 * sample_rate), _cinematic_boom(sample_rate, 1.1), gain=0.48 * sfx_gain, pan=0.0)
                elif sc_c.get("transition") == "blink":
                    _mix_stereo(buf, max(0, int((s0 - 0.14) * sample_rate)), _riser_whoosh(0.18, sample_rate, rng), gain=0.42 * sfx_gain, pan=0.0)
                    _mix_stereo(buf, int(s0 * sample_rate), _sub_kick(sample_rate, 0.25, 130.0, 38.0, 1.5), gain=0.46 * sfx_gain, pan=0.0)
                else:
                    _mix_stereo(buf, max(0, int((s0 - 0.12) * sample_rate)), _riser_whoosh(0.18, sample_rate, rng), gain=0.34 * sfx_gain, pan=0.0)

            if is_q:
                oi = int(s0 * sample_rate)
                _mix_stereo(buf, oi, _cinematic_boom(sample_rate, 1.4), gain=0.34, pan=0.0)
                _mix_stereo(buf, oi, _warm_sub_bass(110.0, min(sdur, 3.2), sample_rate), gain=0.32, pan=0.0)
                _mix_stereo(buf, oi, _felt_piano_note(220.0, sdur, sample_rate, 0.95), gain=0.52, pan=-0.1)
                _mix_stereo(buf, oi, _felt_piano_note(440.0, sdur, sample_rate, 0.90), gain=0.48, pan=0.1)
                _mix_stereo(buf, oi + int(0.18 * sample_rate), _felt_piano_note(659.25, sdur, sample_rate, 0.78), gain=0.40, pan=0.22)
                continue

            if prop_s == "goal_steps":
                if act in ("climb", "walk", "study"):
                    # Rising motivational momentum: gentle build on Steps 1-2, driving rhythm on Steps 3-4
                    mid_s = s0 + sdur * 0.44
                    _add_chord_prog(dawn_bloom, bar_dur=2.1, start_s=s0, end_s=mid_s, intensity=0.80 * sfx_gain, arp_rate=0.50, add_drums=False)
                    _mix_stereo(buf, max(0, int((mid_s - 0.25) * sample_rate)), _riser_whoosh(0.28, sample_rate, rng), gain=0.38 * sfx_gain, pan=0.0)
                    _add_chord_prog(heroic_rise, bar_dur=1.9, start_s=mid_s, end_s=s1, intensity=0.98 * sfx_gain, arp_rate=0.40, add_drums=True)
                    for step_idx_g, (step_frac, note_f) in enumerate(zip((0.02, 0.20, 0.40, 0.60), (523.25, 587.33, 659.25, 783.99))):
                        t_st = s0 + sdur * step_frac
                        if t_st < s1 - 0.12:
                            _mix_stereo(buf, int(t_st * sample_rate), _block_pop_sfx(sample_rate, 0.92 + step_idx_g * 0.10), gain=0.58 * sfx_gain, pan=-0.12 + step_idx_g * 0.08)
                            _mix_stereo(buf, int(t_st * sample_rate), _felt_piano_note(note_f, 1.3, sample_rate, 0.88), gain=0.48 * sfx_gain, pan=0.12)
                        t_foot = s0 + sdur * min(0.95, step_frac + 0.16)
                        if t_foot < s1 - 0.08:
                            _mix_stereo(buf, int(t_foot * sample_rate), _footstep_sfx(sample_rate, 0.95 + step_idx_g * 0.06), gain=0.46 * sfx_gain, pan=-0.20 if step_idx_g % 2 == 0 else 0.20)
                elif act in ("celebrate", "stand_tall", "breakthrough"):
                    # Hold back peak drop until sneaker lands on the top ledge at progress=0.42!
                    drop_t = s0 + sdur * 0.42
                    _add_chord_prog(dawn_bloom, bar_dur=1.8, start_s=s0, end_s=drop_t, intensity=0.86 * sfx_gain, arp_rate=0.38, add_drums=False)
                    _mix_stereo(buf, int((s0 + sdur * 0.02) * sample_rate), _block_pop_sfx(sample_rate, 1.35), gain=0.60 * sfx_gain, pan=0.22)
                    _mix_stereo(buf, max(0, int((drop_t - 0.48) * sample_rate)), _riser_whoosh(0.50, sample_rate, rng), gain=0.56 * sfx_gain, pan=0.0)
                    _mix_stereo(buf, int(drop_t * sample_rate), _cinematic_boom(sample_rate, 1.35), gain=0.68 * sfx_gain, pan=0.0)
                    _mix_stereo(buf, int(drop_t * sample_rate), _confetti_pop_sfx(sample_rate, rng), gain=0.62 * sfx_gain, pan=0.0)
                    _add_chord_prog(heroic_rise, bar_dur=1.85, start_s=drop_t, end_s=s1, intensity=1.24 * sfx_gain, arp_rate=0.34, add_drums=True)
                    for s_idx, (sfreq, span) in enumerate(zip((1046.50, 1318.51, 1567.98, 2093.00), (-0.32, -0.10, 0.12, 0.34))):
                        st_idx = int(drop_t * sample_rate) + int(s_idx * 0.09 * sample_rate)
                        _mix_stereo(buf, st_idx, _felt_piano_note(sfreq, 1.8, sample_rate, 0.80), gain=0.34 * sfx_gain, pan=span)
                else:
                    # Sub-scene beat transitions: curious walk -> leap whoosh -> heavy miss drop -> sad retreat -> lightbulb idea
                    t_jump = s0 + sdur * 0.30
                    t_land = s0 + sdur * 0.52
                    t_sad = s0 + sdur * 0.68
                    t_idea = s0 + sdur * 0.90
                    _add_chord_prog(dawn_bloom, bar_dur=1.9, start_s=s0, end_s=t_land, intensity=0.80 * sfx_gain, arp_rate=0.45, add_drums=False)
                    ft = s0 + 0.10
                    fs_i = 0
                    while ft < t_jump - 0.08:
                        _mix_stereo(buf, int(ft * sample_rate), _footstep_sfx(sample_rate, 0.96 + (fs_i % 2) * 0.06), gain=0.48 * sfx_gain, pan=-0.24 if fs_i % 2 == 0 else 0.24)
                        ft += 0.36
                        fs_i += 1
                    _mix_stereo(buf, int(t_jump * sample_rate), _jump_whoosh_sfx(sample_rate, 0.32), gain=0.58 * sfx_gain, pan=0.10)
                    _mix_stereo(buf, int((t_land - 0.08) * sample_rate), _landing_thud_sfx(sample_rate), gain=0.68 * sfx_gain, pan=0.08)
                    _mix_stereo(buf, int(t_land * sample_rate), _fall_whistle_sfx(sample_rate, 0.34), gain=0.38 * sfx_gain, pan=-0.12)
                    _add_chord_prog(minor_ache, bar_dur=2.4, start_s=t_land, end_s=t_idea, intensity=0.72, arp_rate=0.72, add_drums=False)
                    ft = t_sad + 0.12
                    while ft < t_idea - 0.10:
                        _mix_stereo(buf, int(ft * sample_rate), _footstep_sfx(sample_rate, 0.84), gain=0.34 * sfx_gain, pan=-0.22)
                        ft += 0.50
                    _mix_stereo(buf, int(t_idea * sample_rate), _idea_ping_sfx(sample_rate), gain=0.64 * sfx_gain, pan=0.0)
                    _mix_stereo(buf, int(t_idea * sample_rate), _felt_piano_note(523.25, 1.0, sample_rate, 0.78), gain=0.44 * sfx_gain, pan=0.0)
                continue

            if act in ("bed_phone", "sleep", "rest") and not has_vs:
                # Quiet sleepy night chill with subtle phone notification blip (0 drums)
                _add_chord_prog(lofi_sleep, bar_dur=3.0, start_s=s0, end_s=s1, intensity=0.52, arp_rate=1.35, add_drums=False)
                if sdur > 0.7:
                    _mix_stereo(buf, int((s0 + 0.55) * sample_rate), _phone_chime_sfx(sample_rate), gain=0.48 * sfx_gain, pan=0.22)
            elif act == "fall" or emo == "shocked":
                # Sudden dramatic shock drop + falling whistle sting + sparse suspense drone
                _mix_stereo(buf, int((s0 + 0.02) * sample_rate), _sub_kick(sample_rate, 0.36, 150.0, 36.0, 1.7), gain=0.58 * sfx_gain, pan=0.0)
                _mix_stereo(buf, int((s0 + 0.08) * sample_rate), _fall_whistle_sfx(sample_rate, 0.48), gain=0.50 * sfx_gain, pan=-0.15)
                _add_chord_prog(minor_ache, bar_dur=2.6, start_s=s0, end_s=s1, intensity=0.68, arp_rate=0.80, add_drums=False)
                hb = s0 + 0.55
                while hb < s1 - 0.25:
                    _mix_stereo(buf, int(hb * sample_rate), _sub_kick(sample_rate, 0.28, 78.0, 34.0, 1.4), gain=0.38 * sfx_gain, pan=0.0)
                    hb += 1.00
            elif act in ("bow", "kneel", "walk_away_sad") or emo in ("sad", "heartbroken") or style == "sad_piano" and act not in ("breakthrough", "celebrate", "stand_tall", "run"):
                # Sparse intimate slowed minor piano & warm cello ache (0 workout drums)
                _add_chord_prog(minor_ache, bar_dur=2.6, start_s=s0, end_s=s1, intensity=0.80, arp_rate=0.72, add_drums=False)
                if act == "walk_away_sad":
                    ft = s0 + 0.16
                    while ft < s1 - 0.12:
                        _mix_stereo(buf, int(ft * sample_rate), _footstep_sfx(sample_rate, 0.84), gain=0.30 * sfx_gain, pan=-0.20)
                        ft += 0.54
                if emo == "heartbroken":
                    hb = s0 + 0.15
                    while hb < s1 - 0.3:
                        _mix_stereo(buf, int(hb * sample_rate), _sub_kick(sample_rate, 0.28, 82.0, 36.0, 1.4), gain=0.40 * sfx_gain, pan=0.0)
                        hb += 1.02
            elif act == "run":
                # Natural 1.0x athletic running groove + rhythmic L/R sneaker footsteps
                _add_chord_prog(gym_drive, bar_dur=1.9, start_s=s0, end_s=s1, intensity=1.10 * sfx_gain, arp_rate=0.38, add_drums=True)
                ft = s0 + 0.14
                step_side = 0
                while ft < s1 - 0.10:
                    pan_f = -0.32 if step_side % 2 == 0 else 0.32
                    pitch_f = 0.96 + (step_side % 3) * 0.04
                    _mix_stereo(buf, int(ft * sample_rate), _footstep_sfx(sample_rate, pitch_shift=pitch_f), gain=0.60 * sfx_gain, pan=pan_f)
                    ft += 0.38
                    step_side += 1
            elif act == "walk":
                _add_chord_prog(dawn_bloom, bar_dur=2.3, start_s=s0, end_s=s1, intensity=0.84, arp_rate=0.52, add_drums=False)
                ft = s0 + 0.14
                step_side = 0
                while ft < s1 - 0.10:
                    _mix_stereo(buf, int(ft * sample_rate), _footstep_sfx(sample_rate, 0.92 + (step_side % 2) * 0.06), gain=0.42 * sfx_gain, pan=-0.22 if step_side % 2 == 0 else 0.22)
                    ft += 0.44
                    step_side += 1
            elif act in ("pull_up", "climb") or prop_s == "gym_bar":
                _mix_stereo(buf, int((s0 + 0.02) * sample_rate), _cinematic_boom(sample_rate, 1.3), gain=0.48 * sfx_gain, pan=0.0)
                _add_chord_prog(gym_drive, bar_dur=2.0, start_s=s0, end_s=s1, intensity=1.08 * sfx_gain, arp_rate=0.40, add_drums=True)
            elif act in ("dig", "carry") or prop_s in ("rock_wall", "boulder"):
                # Steady earthy effort pulse + rhythmic pickaxe / rock hits
                _add_chord_prog(dark_chase, bar_dur=2.2, start_s=s0, end_s=s1, intensity=0.96 * sfx_gain, arp_rate=0.48, add_drums=(act == "dig"))
                if act == "dig":
                    ht = s0 + 0.24
                    while ht < s1 - 0.18:
                        _mix_stereo(buf, int(ht * sample_rate), _pickaxe_hit_sfx(sample_rate, rng), gain=0.52 * sfx_gain, pan=0.20)
                        ht += 0.72
            elif act in ("study", "think", "sharpen") or emo == "focused" or has_vs:
                # Calm deep-focus ticking & rising study groove (contrasts cleanly with heavy/sleepy scenes)
                focus_prog = dawn_bloom if sc_idx >= len(cues) // 2 else dark_chase
                _add_chord_prog(focus_prog, bar_dur=2.2, start_s=s0, end_s=s1, intensity=0.84, arp_rate=0.48, add_drums=False)
                tk = s0 + 0.15
                while tk < s1 - 0.08:
                    pan_tk = -0.35 if tick_idx % 2 == 0 else 0.35
                    tt = np.linspace(0.0, 0.042, max(1, int(0.042 * sample_rate)), endpoint=False, dtype=np.float32)
                    fq = 1650.0 if tick_idx % 2 == 0 else 1310.0
                    tick_w = np.exp(-tt * 95.0) * np.sin(2.0 * np.pi * fq * tt) * 0.42
                    _mix_stereo(buf, int(tk * sample_rate), tick_w, gain=0.54 * sfx_gain, pan=pan_tk)
                    tk += 0.58
                    tick_idx += 1
                if has_vs and sdur > 0.8:
                    _mix_stereo(buf, int((s0 + 0.40) * sample_rate), _phone_chime_sfx(sample_rate), gain=0.42 * sfx_gain, pan=-0.65)
            elif act in ("breakthrough", "celebrate", "stand_tall") or emo == "winning":
                # Warm celebratory fanfare / soaring breakthrough anthem at 1.0x pace
                win_prog = dawn_bloom if sc_idx == 0 else heroic_rise
                _mix_stereo(buf, int((s0 + 0.02) * sample_rate), _sub_kick(sample_rate, 0.35, 140.0, 42.0, 1.6), gain=0.50 * sfx_gain, pan=0.0)
                _add_chord_prog(win_prog, bar_dur=2.1, start_s=s0, end_s=s1, intensity=1.08 * sfx_gain, arp_rate=0.45, add_drums=True)
            else:
                _add_chord_prog(dawn_bloom, bar_dur=2.5, start_s=s0, end_s=s1, intensity=0.80, arp_rate=0.60, add_drums=False)

            # Action & weather foley accents synced inside the scene window
            if chart_fall:
                for cf_off, cp in ((0.08, -0.4), (0.65, 0.4), (1.25, -0.25)):
                    if cf_off + 0.35 < sdur:
                        _mix_stereo(buf, int((s0 + cf_off) * sample_rate), _fall_whistle_sfx(sample_rate, 0.36), gain=0.44 * sfx_gain, pan=cp)
            if weather_s == "confetti":
                _mix_stereo(buf, int((s0 + 0.08) * sample_rate), _confetti_pop_sfx(sample_rate, rng), gain=0.50 * sfx_gain, pan=0.0)
            if weather_s == "coins":
                ct = s0 + 0.18
                ci = 0
                while ct < s1 - 0.15:
                    _mix_stereo(buf, int(ct * sample_rate), _coin_clink_sfx(sample_rate, 0.94 + (ci % 4) * 0.05), gain=0.40 * sfx_gain, pan=-0.45 + 0.30 * (ci % 4))
                    ct += 0.62
                    ci += 1
    elif style == "sad_piano":
        _add_chord_prog(minor_ache, bar_dur=2.4, intensity=0.88, arp_rate=0.60, add_drums=False)
    elif style == "tension_tick":
        _add_chord_prog(dark_chase, bar_dur=2.0, intensity=0.85, arp_rate=0.50, add_drums=False)
        # Tactile stereo ticking clock every 0.5s accelerating slightly in final third
        tick_t = 0.0
        step_t = 0.50
        t_idx = 0
        while tick_t < duration_sec:
            pan = -0.35 if t_idx % 2 == 0 else 0.35
            tt = np.linspace(0.0, 0.045, max(1, int(0.045 * sample_rate)), endpoint=False, dtype=np.float32)
            freq_tk = 1650.0 if t_idx % 2 == 0 else 1280.0
            tick_wav = np.exp(-tt * 95.0) * np.sin(2.0 * np.pi * freq_tk * tt) * 0.42
            tick_wav += 0.25 * _snare_or_hat(sample_rate, rng, is_hat=True)[: tt.size]
            _mix_stereo(buf, int(tick_t * sample_rate), tick_wav, gain=0.65, pan=pan)
            tick_t += 0.333 if tick_t > duration_sec * 0.65 else step_t
            t_idx += 1
    elif style == "heartbreak_comeback":
        # Fallback act scoring if cues < 2
        _add_chord_prog(heroic_rise, bar_dur=2.0, intensity=1.0, arp_rate=0.40, add_drums=True)
    elif style == "uplifting_dawn":
        mid = duration_sec * 0.45
        _add_chord_prog(dawn_bloom, bar_dur=2.4, start_s=0.0, end_s=mid, intensity=0.80, arp_rate=0.55, add_drums=False)
        _mix_stereo(buf, int(max(0.0, mid - 1.4) * sample_rate), _riser_whoosh(1.4, sample_rate, rng), gain=0.40, pan=0.0)
        _mix_stereo(buf, int(mid * sample_rate), _cinematic_boom(sample_rate, 1.8), gain=0.55, pan=0.0)
        _add_chord_prog(dawn_bloom, bar_dur=2.2, start_s=mid, end_s=duration_sec, intensity=1.08, arp_rate=0.42, add_drums=True)
    elif style == "dark_pulse" or (style == "drone" and rich_pulse):
        _add_chord_prog(dark_chase, bar_dur=2.0, intensity=1.0, arp_rate=0.42, add_drums=True)
    else:
        _add_chord_prog(dawn_bloom, bar_dur=3.2, intensity=0.70, arp_rate=0.80, add_drums=False)

    # Synced discovery shimmer cue when lab/invention/chip scenes hit a breakthrough moment
    if cues:
        for sc_c in cues:
            is_discovery_prop = sc_c.get("prop") in ("radium_lab", "silicon_chip", "light_bulb")
            is_breakthrough = sc_c.get("action") in ("breakthrough", "celebrate", "stand_tall") or sc_c.get("emotion") == "winning"
            if is_discovery_prop and is_breakthrough:
                cue_t = float(sc_c.get("start", 0.0))
                cue_idx = max(0, int(cue_t * sample_rate))
                _mix_stereo(buf, cue_idx, _sub_kick(sample_rate, 0.38, 120.0, 40.0, 1.5), gain=0.40, pan=0.0)
                for s_idx, (sfreq, span) in enumerate(zip((1046.50, 1318.51, 1567.98, 2093.00), (-0.35, -0.12, 0.14, 0.35))):
                    st_idx = cue_idx + int(s_idx * 0.085 * sample_rate)
                    _mix_stereo(buf, st_idx, _felt_piano_note(sfreq, 2.2, sample_rate, velocity=0.72), gain=0.30, pan=span)

    # Situational rainstorm ambience (active ONLY during scenes with weather=="rain" when cues present)
    rain_windows: list[tuple[float, float]] = []
    if cues:
        for sc_c in cues:
            if sc_c.get("weather") == "rain":
                rain_windows.append((float(sc_c.get("start", 0.0)), float(sc_c.get("end", 0.0))))
    elif has_rain:
        rain_windows.append((0.0, duration_sec))

    if rain_windows:
        white = rng.standard_normal(n_samples).astype(np.float32)
        white_r = rng.standard_normal(n_samples).astype(np.float32)
        # Warm 2-pass filtered distant rain patter so emotion & piano always lead in front
        rain_l = np.convolve(white, np.ones(26, dtype=np.float32) / 26.0, mode="same")
        rain_l = np.convolve(rain_l, np.ones(12, dtype=np.float32) / 12.0, mode="same")
        rain_l = rain_l - np.convolve(rain_l, np.ones(140, dtype=np.float32) / 140.0, mode="same")
        rain_r = np.convolve(white_r, np.ones(26, dtype=np.float32) / 26.0, mode="same")
        rain_r = np.convolve(rain_r, np.ones(12, dtype=np.float32) / 12.0, mode="same")
        rain_r = rain_r - np.convolve(rain_r, np.ones(140, dtype=np.float32) / 140.0, mode="same")
        rain_mask = np.zeros(n_samples, dtype=np.float32)
        fade_s = int(0.45 * sample_rate)
        for rs, re in rain_windows:
            i0 = max(0, int(rs * sample_rate))
            i1 = min(n_samples, int(re * sample_rate))
            if i1 > i0:
                rain_mask[i0:i1] = 1.0
                if i0 > 0 and i1 - i0 > fade_s:
                    rain_mask[i0 : i0 + fade_s] = np.linspace(0.0, 1.0, fade_s, dtype=np.float32)
                if i1 < n_samples and i1 - i0 > fade_s:
                    rain_mask[i1 - fade_s : i1] = np.linspace(1.0, 0.0, fade_s, dtype=np.float32)
        buf[0] += rain_l * rain_mask * 0.075
        buf[1] += rain_r * rain_mask * 0.075

    # Frame-1 opening sound cue so Shorts hook with instant audio impact (no slow silent fade-in)
    _mix_stereo(buf, int(0.03 * sample_rate), _sub_kick(sample_rate, 0.30, 125.0, 42.0, 1.5), gain=0.38 if style == "heartbreak_comeback" else 0.45, pan=0.0)

    # Lush hall reverb + gentle analog warmth saturation + clean normalization
    buf = _stereo_hall_reverb(buf, sample_rate, wet=0.35 if style != "drone" else 0.25)

    fade_in = min(n_samples // 8, int(0.025 * sample_rate))
    fade_out = min(n_samples // 4, int(0.45 * sample_rate))
    if fade_in > 0:
        buf[:, :fade_in] *= np.linspace(0.0, 1.0, fade_in, dtype=np.float32)
    if fade_out > 0:
        buf[:, -fade_out:] *= np.linspace(1.0, 0.0, fade_out, dtype=np.float32)

    buf = np.tanh(buf * 1.15)
    peak = float(np.max(np.abs(buf)))
    target_peak = 0.84 if (rich_pulse or style != "drone") else 0.52
    if peak > 1e-5:
        buf = buf * (target_peak / peak)

    if stereo:
        interleaved = np.column_stack((buf[0], buf[1]))
        pcm = np.clip(interleaved * 32767.0, -32767, 32767).astype(np.int16)
        n_ch = 2
    else:
        mono = (buf[0] + buf[1]) * 0.5
        pcm = np.clip(mono * 32767.0, -32767, 32767).astype(np.int16)
        n_ch = 1

    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(n_ch)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm.tobytes())


def _try_external_3d_render(story: StorySpec, out_mp4: Path) -> bool:
    """Optional external 3D backend hook; returns False or raises on failure so built-in cartoon_3d takes over."""
    return False


def render_story_to_mp4(story: StorySpec, out_mp4: Path) -> Path:
    """Render all scenes of a StorySpec into a 1080x1920 MP4 with 3D -> cartoon_3d -> classic auto-fallback."""
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg is required in PATH to render MP4 videos.")

    if story.metadata.get("use_webgl_3d") or story.metadata.get("render_backend") == "3d_auto":
        try:
            if _try_external_3d_render(story, out_mp4) and out_mp4.exists() and out_mp4.stat().st_size > 0:
                return out_mp4
        except Exception as exc:
            print(f"[fallback] external 3D render failed ({exc}); falling back to colorful cartoon_3d renderer")
            if story.style == "classic":
                story.style = "cartoon_3d"

    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="stickman_") as tmp:
        tmp_dir = Path(tmp)
        scene_durations: list[float] = []
        scene_audio_files: list[Path] = []
        is_visual_only = story.mode == "visual" or all(not s.narration.strip() for s in story.scenes)

        for idx, sc in enumerate(story.scenes):
            if is_visual_only:
                dur = max(sc.min_duration, sc.duration)
                scene_durations.append(dur)
            elif not sc.narration.strip():
                # Silent opening/closing card inside a narrated film: pad matching silent WAV so audio aligns 1:1
                dur = max(sc.min_duration, sc.duration)
                scene_durations.append(dur)
                silent_wav = tmp_dir / f"voice_pad_{idx}.wav"
                silent_n = max(1, int(round(dur * 24000)))
                with wave.open(str(silent_wav), "wb") as swf:
                    swf.setnchannels(1)
                    swf.setsampwidth(2)
                    swf.setframerate(24000)
                    swf.writeframes(b"\x00\x00" * silent_n)
                scene_audio_files.append(silent_wav)
            else:
                mp3_path = tmp_dir / f"voice_{idx}.mp3"
                tts_dur = synthesize_speech(sc.narration, mp3_path, voice=story.voice, rate=story.voice_rate)
                dur = max(sc.min_duration, tts_dur + 0.35)
                scene_durations.append(dur)
                padded_wav = tmp_dir / f"voice_pad_{idx}.wav"
                subprocess.run(
                    [
                        ffmpeg,
                        "-y",
                        "-i",
                        str(mp3_path),
                        "-af",
                        f"apad=whole_dur={dur:.3f}",
                        "-t",
                        f"{dur:.3f}",
                        "-ar",
                        "24000",
                        "-ac",
                        "1",
                        str(padded_wav),
                    ],
                    check=True,
                    capture_output=True,
                )
                scene_audio_files.append(padded_wav)

        total_dur = sum(scene_durations)
        if total_dur >= 59.5:
            raise ValueError(f"Story '{story.id}' duration {total_dur:.1f}s exceeds YouTube Shorts 60s limit.")

        scene_cues: list[dict[str, Any]] = []
        t_acc = 0.0
        for sc, dur in zip(story.scenes, scene_durations):
            scene_cues.append(
                {
                    "start": t_acc,
                    "end": t_acc + dur,
                    "action": sc.action,
                    "emotion": sc.hero_emotion,
                    "prop": sc.prop,
                    "weather": sc.weather,
                    "transition": sc.transition,
                    "is_quote": bool(sc.quote_card),
                    "has_vertical_split": bool(sc.vertical_split),
                    "chart_falling": bool((sc.chart or {}).get("falling", False)),
                }
            )
            t_acc += dur

        ambient_wav = tmp_dir / "ambient.wav"
        has_rain = any(sc.weather == "rain" for sc in story.scenes)
        synthesize_ambient_wav(
            ambient_wav,
            total_dur,
            sample_rate=44100,
            rich_pulse=is_visual_only,
            music_style=story.music_style,
            has_rain=has_rain,
            stereo=True,
            scene_cues=scene_cues,
        )
        mixed_wav = tmp_dir / "mixed.wav"

        if is_visual_only or not scene_audio_files:
            subprocess.run(
                [ffmpeg, "-y", "-i", str(ambient_wav), "-ar", "44100", "-ac", "2", str(mixed_wav)],
                check=True,
                capture_output=True,
            )
        else:
            concat_txt = tmp_dir / "concat.txt"
            concat_txt.write_text(
                "\n".join(f"file '{p.as_posix()}'" for p in scene_audio_files),
                encoding="utf-8",
            )
            full_voice = tmp_dir / "full_voice.wav"
            subprocess.run(
                [ffmpeg, "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt), "-c", "copy", str(full_voice)],
                check=True,
                capture_output=True,
            )
            subprocess.run(
                [
                    ffmpeg,
                    "-y",
                    "-i",
                    str(full_voice),
                    "-i",
                    str(ambient_wav),
                    "-filter_complex",
                    "[0:a]volume=1.18,pan=stereo|c0=c0|c1=c0[v];[1:a]volume=0.34[a];[v][a]amix=inputs=2:duration=longest:normalize=0[out]",
                    "-map",
                    "[out]",
                    "-ar",
                    "44100",
                    "-ac",
                    "2",
                    str(mixed_wav),
                ],
                check=True,
                capture_output=True,
            )

        cmd = [
            ffmpeg,
            "-y",
            "-loglevel",
            "error",
            "-f",
            "rawvideo",
            "-vcodec",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-s",
            f"{WIDTH}x{HEIGHT}",
            "-r",
            str(FPS),
            "-i",
            "-",
            "-i",
            str(mixed_wav),
            "-c:v",
            "libx264",
            "-preset",
            "medium",
            "-crf",
            "20",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-shortest",
            "-movflags",
            "+faststart",
            str(out_mp4),
        ]
        ffmpeg_log = tmp_dir / "ffmpeg_stderr.log"
        with ffmpeg_log.open("wb") as err_fh:
            proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=err_fh)
            assert proc.stdin is not None

            bg_caches: dict[str, Image.Image] = {}
            prev_last_frame: Image.Image | None = None
            blend_frames = 5  # ~0.16s smooth transition between scenes
            try:
                for sc, dur in zip(story.scenes, scene_durations):
                    if sc.theme not in bg_caches:
                        bg_caches[sc.theme] = build_background_cache(sc.theme)
                    bg = bg_caches[sc.theme]
                    n_frames = max(1, int(round(dur * FPS)))
                    last_img: Image.Image | None = None
                    for f_idx in range(n_frames):
                        try:
                            img = render_scene_frame(
                                bg,
                                sc,
                                story.hook,
                                f_idx / FPS,
                                dur,
                                watermark=story.watermark,
                                show_progress_bar=story.show_progress_bar,
                                story_style=story.style,
                            )
                        except Exception as exc:
                            print(f"[fallback] scene frame failed ({exc}); using safe classic frame")
                            safe_sc = SceneSpec(narration=sc.narration, action=sc.action, theme="dark_gold", subtitle=sc.subtitle)
                            img = render_scene_frame(build_background_cache("dark_gold"), safe_sc, story.hook, f_idx / FPS, dur, watermark=story.watermark)
                        if prev_last_frame is not None and sc.transition == "blink" and f_idx < 8:
                            if f_idx < 4:
                                closedness = (f_idx + 1) / 4.0
                                frame_base = prev_last_frame.copy()
                            else:
                                closedness = 1.0 - (f_idx - 3) / 4.0
                                frame_base = img.copy()
                            lid_h = int((HEIGHT * 0.52) * closedness)
                            if lid_h > 0:
                                bdraw = ImageDraw.Draw(frame_base)
                                bdraw.rectangle([0, 0, WIDTH, lid_h], fill=(6, 7, 10))
                                bdraw.rectangle([0, HEIGHT - lid_h, WIDTH, HEIGHT], fill=(6, 7, 10))
                            img = frame_base
                        elif prev_last_frame is not None and f_idx < blend_frames:
                            alpha = (f_idx + 1) / (blend_frames + 1)
                            img = Image.blend(prev_last_frame, img, alpha)
                        proc.stdin.write(img.tobytes())
                        last_img = img
                    prev_last_frame = last_img
            finally:
                proc.stdin.close()

            ret = proc.wait()
        if ret != 0:
            err_text = ffmpeg_log.read_text(encoding="utf-8", errors="replace")
            raise RuntimeError(f"ffmpeg failed ({ret}): {err_text}")

    return out_mp4
