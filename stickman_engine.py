"""Programmatic 1080x1920 motivational stickman Shorts renderer using Pillow, NumPy, edge-tts, and FFmpeg."""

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
from PIL import Image, ImageDraw, ImageFont

WIDTH = 1080
HEIGHT = 1920
FPS = 30

THEMES: dict[str, dict[str, tuple[int, int, int]]] = {
    "dark_gold": {
        "bg_top": (10, 12, 20),
        "bg_bottom": (24, 20, 16),
        "glow": (255, 196, 68),
        "accent": (255, 208, 84),
        "stick": (245, 245, 248),
        "ground": (34, 34, 42),
    },
    "storm_blue": {
        "bg_top": (8, 16, 32),
        "bg_bottom": (16, 28, 48),
        "glow": (88, 184, 255),
        "accent": (120, 212, 255),
        "stick": (240, 248, 255),
        "ground": (24, 36, 56),
    },
    "ember_red": {
        "bg_top": (20, 8, 12),
        "bg_bottom": (36, 14, 16),
        "glow": (255, 108, 64),
        "accent": (255, 140, 82),
        "stick": (250, 242, 240),
        "ground": (42, 22, 24),
    },
    "dawn_amber": {
        "bg_top": (18, 22, 40),
        "bg_bottom": (56, 34, 26),
        "glow": (255, 182, 92),
        "accent": (255, 214, 122),
        "stick": (250, 248, 244),
        "ground": (38, 28, 26),
    },
}


@dataclass
class SceneSpec:
    narration: str
    action: str = "walk"
    prop: str = "none"
    theme: str = "dark_gold"
    caption: str = ""
    min_duration: float = 3.2
    second_character: bool = False


@dataclass
class StorySpec:
    id: str
    title: str
    hook: str
    description: str
    tags: list[str]
    scenes: list[SceneSpec]
    voice: str = "en-US-AndrewMultilingualNeural"
    voice_rate: str = "+6%"
    metadata: dict[str, Any] = field(default_factory=dict)


def _find_font_path(bold: bool = True) -> str | None:
    candidates = (
        [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
            "C:/Windows/Fonts/arialbd.ttf",
            "C:/Windows/Fonts/segoeuib.ttf",
        ]
        if bold
        else [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
            "C:/Windows/Fonts/arial.ttf",
            "C:/Windows/Fonts/segoeui.ttf",
        ]
    )
    for path in candidates:
        if os.path.exists(path):
            return path
    return None


FontType = ImageFont.FreeTypeFont | ImageFont.ImageFont


def load_font(size: int, bold: bool = True) -> FontType:
    path = _find_font_path(bold=bold)
    if path:
        return ImageFont.truetype(path, size=size)
    return ImageFont.load_default()


def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def _clamp(val: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, val))


def _joint(origin: tuple[float, float], angle_deg: float, length: float) -> tuple[float, float]:
    rad = math.radians(angle_deg)
    return (origin[0] + math.sin(rad) * length, origin[1] + math.cos(rad) * length)


def build_background_cache(theme_name: str) -> Image.Image:
    """Create a cached 1080x1920 vertical gradient + spotlight background."""
    theme = THEMES.get(theme_name, THEMES["dark_gold"])
    y = np.linspace(0.0, 1.0, HEIGHT, dtype=np.float32)[:, None]
    top = np.array(theme["bg_top"], dtype=np.float32)
    bot = np.array(theme["bg_bottom"], dtype=np.float32)
    grad = top * (1.0 - y[..., None]) + bot * y[..., None]

    yy, xx = np.mgrid[0:HEIGHT, 0:WIDTH].astype(np.float32)
    dx = (xx - WIDTH * 0.5) / (WIDTH * 0.55)
    dy = (yy - HEIGHT * 0.44) / (HEIGHT * 0.34)
    dist2 = dx * dx + dy * dy
    spot = np.exp(-dist2 * 1.45)[..., None] * 0.24
    glow = np.array(theme["glow"], dtype=np.float32)
    img_arr = np.clip(grad + glow * spot, 0, 255)

    # Subtle vignette for depth
    vx = (xx - WIDTH * 0.5) / (WIDTH * 0.6)
    vy = (yy - HEIGHT * 0.5) / (HEIGHT * 0.6)
    vig = np.clip(1.0 - 0.38 * (vx * vx + vy * vy), 0.45, 1.0)[..., None]
    img_arr = np.clip(img_arr * vig, 0, 255).astype(np.uint8)
    return Image.fromarray(img_arr, mode="RGB")


def _draw_stickman(
    draw: ImageDraw.ImageDraw,
    base_x: float,
    ground_y: float,
    action: str,
    t_sec: float,
    progress: float,
    scale: float = 1.0,
    color: tuple[int, int, int] = (245, 245, 248),
    accent: tuple[int, int, int] = (255, 208, 84),
    facing: int = 1,
    prop_item: str = "none",
) -> tuple[float, float]:
    """Draw an articulated stickman and return (hand_x, hand_y) for prop/particle anchoring."""
    line_w = max(5, int(11 * scale))
    head_r = 34 * scale
    torso_len = 112 * scale
    upper_arm = 58 * scale
    forearm = 52 * scale
    thigh = 72 * scale
    shin = 68 * scale

    cycle = t_sec * 6.5
    bob = 0.0
    torso_lean = 8.0 * facing
    hip_l = 12.0
    knee_l = 10.0
    hip_r = -12.0
    knee_r = 10.0
    sh_l = -20.0
    elb_l = -25.0
    sh_r = 25.0
    elb_r = -25.0

    if action == "walk":
        s = math.sin(cycle)
        bob = abs(math.cos(cycle)) * 8.0 * scale
        torso_lean = 10.0 * facing
        hip_l = 28.0 * s * facing
        knee_l = max(5.0, -28.0 * s) * facing
        hip_r = -28.0 * s * facing
        knee_r = max(5.0, 28.0 * s) * facing
        sh_l = -26.0 * s * facing
        elb_l = -22.0 * facing
        sh_r = 26.0 * s * facing
        elb_r = -22.0 * facing
    elif action == "run":
        c2 = t_sec * 11.5
        s = math.sin(c2)
        bob = abs(math.cos(c2)) * 16.0 * scale
        torso_lean = 22.0 * facing
        hip_l = 48.0 * s * facing
        knee_l = (-48.0 if s > 0 else -15.0) * facing
        hip_r = -48.0 * s * facing
        knee_r = (-48.0 if s < 0 else -15.0) * facing
        sh_l = -45.0 * s * facing
        elb_l = 70.0 * facing
        sh_r = 45.0 * s * facing
        elb_r = 70.0 * facing
    elif action == "dig":
        swing = math.sin(t_sec * 5.2)
        bob = (1.0 - abs(swing)) * 8.0 * scale
        torso_lean = (22.0 + 18.0 * swing) * facing
        hip_l = 18.0 * facing
        knee_l = -18.0 * facing
        hip_r = -16.0 * facing
        knee_r = -8.0 * facing
        sh_r = (75.0 - 65.0 * swing) * facing
        elb_r = 30.0 * facing
        sh_l = (60.0 - 55.0 * swing) * facing
        elb_l = 35.0 * facing
    elif action == "carry":
        s = math.sin(t_sec * 4.5)
        bob = abs(math.cos(t_sec * 4.5)) * 7.0 * scale
        torso_lean = 32.0 * facing
        hip_l = 22.0 * s * facing
        knee_l = -20.0 * facing
        hip_r = -22.0 * s * facing
        knee_r = -15.0 * facing
        sh_l = 135.0 * facing
        elb_l = 35.0 * facing
        sh_r = 120.0 * facing
        elb_r = 45.0 * facing
    elif action == "climb":
        s = math.sin(t_sec * 5.5)
        bob = abs(s) * 10.0 * scale
        torso_lean = 26.0 * facing
        hip_l = (35.0 + 25.0 * s) * facing
        knee_l = -45.0 * facing
        hip_r = (35.0 - 25.0 * s) * facing
        knee_r = -45.0 * facing
        sh_l = (95.0 + 35.0 * s) * facing
        elb_l = 40.0 * facing
        sh_r = (95.0 - 35.0 * s) * facing
        elb_r = 40.0 * facing
    elif action == "sharpen":
        s = math.sin(t_sec * 7.0)
        torso_lean = 28.0 * facing
        hip_l = 38.0 * facing
        knee_l = -60.0 * facing
        hip_r = -20.0 * facing
        knee_r = -35.0 * facing
        sh_r = (58.0 + 18.0 * s) * facing
        elb_r = 45.0 * facing
        sh_l = 46.0 * facing
        elb_l = 52.0 * facing
    elif action == "think":
        bob = math.sin(t_sec * 2.2) * 3.0 * scale
        torso_lean = 4.0 * facing
        hip_l = 10.0 * facing
        knee_l = -4.0 * facing
        hip_r = -10.0 * facing
        knee_r = -4.0 * facing
        sh_l = -14.0 * facing
        elb_l = 12.0 * facing
        sh_r = 48.0 * facing
        elb_r = 110.0 * facing
    elif action == "breakthrough":
        punch = min(1.0, progress * 1.4)
        torso_lean = (24.0 * punch) * facing
        hip_l = 32.0 * facing
        knee_l = -26.0 * facing
        hip_r = -28.0 * facing
        knee_r = -6.0 * facing
        sh_r = (95.0 * punch) * facing
        elb_r = 12.0 * facing
        sh_l = -35.0 * facing
        elb_l = -25.0 * facing
    elif action == "celebrate":
        bob = abs(math.sin(t_sec * 4.0)) * 12.0 * scale
        torso_lean = -4.0 * facing
        hip_l = 16.0 * facing
        knee_l = -8.0 * facing
        hip_r = -16.0 * facing
        knee_r = -8.0 * facing
        sh_l = 148.0 + math.sin(t_sec * 5.0) * 10.0
        elb_l = 18.0
        sh_r = -148.0 - math.sin(t_sec * 5.0) * 10.0
        elb_r = -18.0

    # Pelvis position anchored above ground
    pelvis = (base_x, ground_y - (thigh + shin) * 0.92 - bob)

    # Legs
    l_knee = _joint(pelvis, hip_l, thigh)
    l_foot = _joint(l_knee, hip_l + knee_l, shin)
    r_knee = _joint(pelvis, hip_r, thigh)
    r_foot = _joint(r_knee, hip_r + knee_r, shin)

    # Torso & head (angle 0 is down, so 180 is straight up)
    neck = _joint(pelvis, 180.0 - torso_lean, torso_len)
    head_center = _joint(neck, 180.0 - torso_lean * 0.6, head_r * 1.15)

    # Arms
    l_elb = _joint(neck, sh_l, upper_arm)
    l_hand = _joint(l_elb, sh_l + elb_l, forearm)
    r_elb = _joint(neck, sh_r, upper_arm)
    r_hand = _joint(r_elb, sh_r + elb_r, forearm)

    # Draw shadow on ground
    shadow_w = 56 * scale
    draw.ellipse(
        [base_x - shadow_w, ground_y - 10, base_x + shadow_w, ground_y + 12],
        fill=(10, 10, 14),
    )

    # Optional shadow-self behind main character
    if prop_item == "shadow_self":
        ox = -135 * scale
        draw.line([pelvis[0] + ox, pelvis[1], neck[0] + ox, neck[1]], fill=(80, 95, 130), width=line_w)
        draw.ellipse(
            [
                head_center[0] + ox - head_r,
                head_center[1] - head_r,
                head_center[0] + ox + head_r,
                head_center[1] + head_r,
            ],
            outline=(80, 95, 130),
            width=max(4, line_w - 2),
        )

    # Draw limbs
    for p1, p2 in [
        (pelvis, l_knee),
        (l_knee, l_foot),
        (pelvis, r_knee),
        (r_knee, r_foot),
        (pelvis, neck),
        (neck, l_elb),
        (l_elb, l_hand),
        (neck, r_elb),
        (r_elb, r_hand),
    ]:
        draw.line([p1, p2], fill=color, width=line_w, joint="curve")
        jr = line_w * 0.48
        draw.ellipse([p1[0] - jr, p1[1] - jr, p1[0] + jr, p1[1] + jr], fill=color)

    # Head with subtle rim highlight
    draw.ellipse(
        [
            head_center[0] - head_r,
            head_center[1] - head_r,
            head_center[0] + head_r,
            head_center[1] + head_r,
        ],
        fill=color,
        outline=accent,
        width=3,
    )

    # Props attached to hands / back
    if prop_item in ("rock_wall", "diamonds") or action == "dig":
        # Pickaxe in hands
        handle_end = (r_hand[0] + 68 * facing * scale, r_hand[1] - 32 * scale)
        draw.line([l_hand, r_hand, handle_end], fill=(185, 145, 96), width=max(5, int(7 * scale)))
        blade_top = (handle_end[0] - 12 * facing * scale, handle_end[1] - 28 * scale)
        blade_bot = (handle_end[0] + 18 * facing * scale, handle_end[1] + 24 * scale)
        draw.line([blade_top, blade_bot], fill=(210, 222, 238), width=max(6, int(9 * scale)))
        return handle_end

    if prop_item == "boulder" or action == "carry":
        bx = neck[0] - 18 * facing * scale
        by = neck[1] - 58 * scale
        br = 68 * scale
        draw.ellipse([bx - br, by - br, bx + br, by + br], fill=(64, 68, 82), outline=accent, width=4)
        return (bx, by)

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
        return axe_end

    return r_hand


def _draw_environment_prop(
    draw: ImageDraw.ImageDraw,
    prop: str,
    ground_y: float,
    t_sec: float,
    progress: float,
    theme: dict[str, tuple[int, int, int]],
) -> None:
    accent = theme["accent"]
    if prop in ("rock_wall", "diamonds"):
        # Jagged cave wall on the right with hidden glowing diamonds
        pts = [(740, ground_y), (760, 950), (805, 760), (860, 620), (WIDTH, 580), (WIDTH, ground_y)]
        draw.polygon(pts, fill=(46, 46, 56), outline=(88, 88, 104))
        if prop == "diamonds":
            pulse = 0.65 + 0.35 * math.sin(t_sec * 5.0)
            c = (int(96 * pulse), int(224 * pulse), int(255 * pulse))
            for cx, cy in [(860, 980), (930, 880), (960, 1030)]:
                d = 26
                draw.polygon([(cx, cy - d), (cx + d, cy), (cx, cy + d), (cx - d, cy)], fill=c, outline=(230, 252, 255))
    elif prop == "stairs":
        for i in range(6):
            sx = 520 + i * 78
            sy = ground_y - (i + 1) * 58
            draw.rectangle([sx, sy, sx + 90, ground_y], fill=(48, 52, 66), outline=accent, width=2)
    elif prop == "mountain":
        draw.polygon([(460, ground_y), (940, 660), (WIDTH, 660), (WIDTH, ground_y)], fill=(38, 44, 62), outline=(92, 108, 138))
        draw.polygon([(870, 740), (940, 660), (1010, 740)], fill=(235, 242, 255))
    elif prop == "seed_concrete":
        draw.line([(540, ground_y), (540, ground_y - 40 - 110 * progress)], fill=(96, 220, 128), width=8)
        if progress > 0.35:
            lx = 540
            ly = ground_y - 40 - 110 * progress
            draw.ellipse([lx - 28, ly - 18, lx, ly + 8], fill=(96, 220, 128))
            draw.ellipse([lx, ly - 24, lx + 30, ly + 2], fill=(128, 242, 152))
    elif prop == "hourglass":
        cx, cy = 790, 910
        draw.polygon([(cx - 60, cy - 110), (cx + 60, cy - 110), (cx, cy)], outline=accent, width=4)
        draw.polygon([(cx, cy), (cx + 60, cy + 110), (cx - 60, cy + 110)], outline=accent, width=4)
        sand_h = max(8, int(85 * (1.0 - progress)))
        draw.polygon([(cx - sand_h * 0.5, cy - sand_h), (cx + sand_h * 0.5, cy - sand_h), (cx, cy)], fill=accent)
    elif prop == "summit":
        # Golden light beam + flag
        draw.polygon([(480, 320), (600, 320), (760, ground_y), (320, ground_y)], fill=(52, 46, 28))
        fx, fy = 780, ground_y - 260
        draw.line([(fx, ground_y), (fx, fy)], fill=(225, 225, 232), width=7)
        wave_off = math.sin(t_sec * 5.0) * 10
        draw.polygon([(fx, fy), (fx + 115, fy + 26 + wave_off), (fx, fy + 58)], fill=accent)


def _draw_particles(
    draw: ImageDraw.ImageDraw,
    t_sec: float,
    theme: dict[str, tuple[int, int, int]],
    burst_origin: tuple[float, float] | None = None,
) -> None:
    glow = theme["glow"]
    # Ambient floating particles
    for idx in range(22):
        seed_x = (idx * 197 + 43) % WIDTH
        speed = 28.0 + (idx % 5) * 14.0
        px = (seed_x + math.sin(t_sec * 1.1 + idx) * 26.0) % WIDTH
        py = (HEIGHT - ((t_sec * speed + idx * 93) % HEIGHT))
        r = 2.0 + (idx % 3) * 1.4
        draw.ellipse([px - r, py - r, px + r, py + r], fill=glow)

    if burst_origin is not None:
        bx, by = burst_origin
        for idx in range(10):
            ang = (idx / 10.0) * math.tau + t_sec * 2.5
            dist = ((t_sec * 180.0 + idx * 13.0) % 90.0) + 12.0
            sx = bx + math.cos(ang) * dist
            sy = by + math.sin(ang) * dist
            draw.ellipse([sx - 4, sy - 4, sx + 4, sy + 4], fill=(255, 238, 150))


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


def _draw_captions(
    draw: ImageDraw.ImageDraw,
    text: str,
    hook: str,
    progress: float,
    accent: tuple[int, int, int],
) -> None:
    # Top hook bar (subtle, crisp)
    if hook:
        hook_font = load_font(44, bold=True)
        hook_lines = _wrap_text(draw, hook.upper(), hook_font, WIDTH - 140)[:2]
        y = 185
        for line in hook_lines:
            bbox = draw.textbbox((0, 0), line, font=hook_font)
            tw = bbox[2] - bbox[0]
            x = (WIDTH - tw) // 2
            draw.text((x + 3, y + 3), line, font=hook_font, fill=(0, 0, 0))
            draw.text((x, y), line, font=hook_font, fill=accent)
            y += 56

    # Chunk narration into short rhythmic phrases synced to progress
    words = text.strip().split()
    if not words:
        return
    chunk_size = 5
    chunks = [" ".join(words[i : i + chunk_size]) for i in range(0, len(words), chunk_size)]
    idx = min(len(chunks) - 1, int(progress * len(chunks)))
    active_phrase = chunks[idx].upper()

    cap_font = load_font(62, bold=True)
    lines = _wrap_text(draw, active_phrase, cap_font, WIDTH - 160)
    y = 1340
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
        y += th + 34


def render_scene_frame(
    bg_cache: Image.Image,
    scene: SceneSpec,
    hook: str,
    scene_t: float,
    scene_duration: float,
) -> Image.Image:
    """Render a single 1080x1920 RGB frame for the given scene and timestamp."""
    theme = THEMES.get(scene.theme, THEMES["dark_gold"])
    progress = _clamp(scene_t / max(scene_duration, 0.01), 0.0, 1.0)
    frame = bg_cache.copy()
    draw = ImageDraw.Draw(frame)

    ground_y = 1230.0
    draw.rectangle([0, int(ground_y), WIDTH, HEIGHT], fill=theme["ground"])
    draw.line([(0, int(ground_y)), (WIDTH, int(ground_y))], fill=theme["accent"], width=4)

    _draw_environment_prop(draw, scene.prop, ground_y, scene_t, progress, theme)

    # Compute character horizontal position by action
    if scene.action in ("walk", "run"):
        char_x = _lerp(240.0, 740.0, progress)
    elif scene.action == "climb":
        char_x = _lerp(360.0, 620.0, progress)
        ground_y = _lerp(1230.0, 1080.0, progress)
    elif scene.action in ("dig", "sharpen", "breakthrough"):
        char_x = 520.0
    else:
        char_x = 480.0

    hand_pos = _draw_stickman(
        draw=draw,
        base_x=char_x,
        ground_y=ground_y,
        action=scene.action,
        t_sec=scene_t,
        progress=progress,
        scale=1.22,
        color=theme["stick"],
        accent=theme["accent"],
        facing=1,
        prop_item="shadow_self" if scene.second_character or scene.prop == "shadow_self" else scene.prop,
    )

    burst = hand_pos if scene.action in ("dig", "sharpen", "breakthrough", "celebrate") else None
    _draw_particles(draw, scene_t, theme, burst_origin=burst)

    caption_text = scene.caption or scene.narration
    _draw_captions(draw, caption_text, hook, progress, theme["accent"])

    # Subtle top progress bar across entire scene
    bar_w = int((WIDTH - 160) * progress)
    draw.rectangle([80, 120, WIDTH - 80, 128], fill=(42, 46, 58))
    draw.rectangle([80, 120, 80 + bar_w, 128], fill=theme["accent"])
    return frame


async def _synthesize_edge_tts(text: str, out_mp3: Path, voice: str, rate: str) -> None:
    import asyncio

    try:
        edge_tts = importlib.import_module("edge_tts")
    except ModuleNotFoundError as exc:
        raise RuntimeError("edge-tts is not installed. Run: pip install edge-tts") from exc

    last_exc: Exception | None = None
    for attempt in range(1, 5):
        try:
            comm = edge_tts.Communicate(text=text, voice=voice, rate=rate)
            await comm.save(str(out_mp3))
            if out_mp3.exists() and out_mp3.stat().st_size > 0:
                return
        except Exception as exc:
            last_exc = exc
            if attempt < 4:
                await asyncio.sleep(1.5 * attempt)
    if last_exc is not None:
        raise last_exc
    raise RuntimeError(f"edge-tts produced empty audio for voice '{voice}'")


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


def synthesize_ambient_wav(out_wav: Path, duration_sec: float, sample_rate: int = 24000) -> None:
    """Synthesize a gentle, low-volume cinematic ambient drone pad in pure NumPy."""
    n_samples = max(1, int(duration_sec * sample_rate))
    t = np.linspace(0.0, duration_sec, n_samples, endpoint=False, dtype=np.float32)

    # Warm A-minor / fifths harmonic pad + slow LFO swell
    lfo = 0.65 + 0.35 * np.sin(2.0 * np.pi * 0.18 * t)
    sig = (
        0.45 * np.sin(2.0 * np.pi * 110.0 * t)
        + 0.30 * np.sin(2.0 * np.pi * 164.81 * t)
        + 0.18 * np.sin(2.0 * np.pi * 220.0 * t)
        + 0.10 * np.sin(2.0 * np.pi * 329.63 * t)
    ) * lfo

    # Smooth fade in/out
    fade_len = min(n_samples // 4, int(0.8 * sample_rate))
    if fade_len > 0:
        sig[:fade_len] *= np.linspace(0.0, 1.0, fade_len, dtype=np.float32)
        sig[-fade_len:] *= np.linspace(1.0, 0.0, fade_len, dtype=np.float32)

    pcm = np.clip(sig * 0.11 * 32767.0, -32767, 32767).astype(np.int16)
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm.tobytes())


def render_story_to_mp4(story: StorySpec, out_mp4: Path) -> Path:
    """Render all scenes of a StorySpec with voiceover + ambient audio into a 1080x1920 MP4."""
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg is required in PATH to render MP4 videos.")

    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="stickman_") as tmp:
        tmp_dir = Path(tmp)
        scene_durations: list[float] = []
        scene_audio_files: list[Path] = []

        for idx, sc in enumerate(story.scenes):
            mp3_path = tmp_dir / f"voice_{idx}.mp3"
            tts_dur = synthesize_speech(sc.narration, mp3_path, voice=story.voice, rate=story.voice_rate)
            dur = max(sc.min_duration, tts_dur + 0.35)
            scene_durations.append(dur)
            # Pad each voice clip to exact scene duration so video and audio stay locked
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

        total_dur = sum(scene_durations)
        if total_dur >= 59.5:
            raise ValueError(f"Story '{story.id}' duration {total_dur:.1f}s exceeds YouTube Shorts 60s limit.")

        ambient_wav = tmp_dir / "ambient.wav"
        synthesize_ambient_wav(ambient_wav, total_dur)

        mixed_wav = tmp_dir / "mixed.wav"
        subprocess.run(
            [
                ffmpeg,
                "-y",
                "-i",
                str(full_voice),
                "-i",
                str(ambient_wav),
                "-filter_complex",
                "[0:a]volume=1.0[v];[1:a]volume=0.35[a];[v][a]amix=inputs=2:duration=first:normalize=0[out]",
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

        # Stream raw RGB frames directly into ffmpeg
        cmd = [
            ffmpeg,
            "-y",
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
            "160k",
            "-shortest",
            "-movflags",
            "+faststart",
            str(out_mp4),
        ]
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
        assert proc.stdin is not None

        bg_caches: dict[str, Image.Image] = {}
        try:
            for sc, dur in zip(story.scenes, scene_durations):
                if sc.theme not in bg_caches:
                    bg_caches[sc.theme] = build_background_cache(sc.theme)
                bg = bg_caches[sc.theme]
                n_frames = max(1, int(round(dur * FPS)))
                for f_idx in range(n_frames):
                    img = render_scene_frame(bg, sc, story.hook, f_idx / FPS, dur)
                    proc.stdin.write(img.tobytes())
        finally:
            proc.stdin.close()

        stderr_bytes = proc.stderr.read() if proc.stderr else b""
        ret = proc.wait()
        if ret != 0:
            raise RuntimeError(f"ffmpeg failed ({ret}): {stderr_bytes.decode('utf-8', 'replace')}")

    return out_mp4
