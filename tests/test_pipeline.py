"""Unit tests for stickman frame rendering, audio synthesis, scheduling, and YouTube metadata."""

from __future__ import annotations

import json
import sys
import wave
from datetime import datetime, timezone
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from run_daily import compute_schedule_slots_utc, parse_ist_slots, select_stories
from stickman_engine import (
    HEIGHT,
    SceneSpec,
    WIDTH,
    _synthesize_edge_tts,
    build_background_cache,
    render_scene_frame,
    synthesize_ambient_wav,
)
from stories_bank import BUILTIN_STORIES, load_stories_from_json
from youtube_uploader import build_video_metadata


def test_render_all_actions_and_props():
    actions = [
        "walk",
        "run",
        "dig",
        "carry",
        "climb",
        "sharpen",
        "think",
        "bow",
        "kneel",
        "study",
        "pull_blindfold",
        "breakthrough",
        "celebrate",
        "stand_tall",
        "fall",
    ]
    props = [
        "rock_wall",
        "diamonds",
        "stairs",
        "mountain",
        "boulder",
        "shadow_self",
        "axe_tree",
        "seed_concrete",
        "hourglass",
        "summit",
        "brick_wall",
        "money_stairs",
        "vip_door",
        "blindfold_cliff",
        "desk_books",
        "sunbeam",
    ]
    bg = build_background_cache("dark_gold")
    assert bg.size == (WIDTH, HEIGHT)

    for idx, action in enumerate(actions):
        prop = props[idx % len(props)]
        sc = SceneSpec(
            narration="Keep pushing through the silent middle until the wall breaks.",
            action=action,
            prop=prop,
            theme="dark_gold",
            second_character=(prop == "shadow_self"),
            crowd_count=3 if prop == "blindfold_cliff" else 0,
            label="DISCIPLINE" if idx % 2 == 0 else "",
            speech_bubble="NEVER GIVE UP." if action == "bow" else "",
            weather="rain" if idx % 3 == 0 else ("confetti" if action == "celebrate" else "none"),
        )
        frame = render_scene_frame(bg, sc, hook="Never give up", scene_t=1.5, scene_duration=4.0, watermark="@StickMindShorts")
        assert frame.size == (WIDTH, HEIGHT)
        assert frame.mode == "RGB"
        assert frame.getextrema() != ((0, 0), (0, 0), (0, 0))


def test_render_split_screen_and_visual_mode(tmp_path: Path):
    bg = build_background_cache("storm_blue")
    sc = SceneSpec(
        action="climb",
        prop="brick_wall",
        theme="storm_blue",
        duration=4.5,
        weather="rain",
        split_screen={
            "top_label": "SHORTCUT",
            "top_action": "climb",
            "top_prop": "money_stairs",
            "top_hand_prop": "briefcase",
            "top_color": "gray",
            "bottom_label": "HARD WORK",
            "bottom_action": "climb",
            "bottom_prop": "brick_wall",
            "bottom_color": "white",
        },
    )
    frame = render_scene_frame(bg, sc, hook="", scene_t=2.0, scene_duration=4.5, watermark="@StickMindShorts")
    assert frame.size == (WIDTH, HEIGHT)

    wav_pulse = tmp_path / "pulse.wav"
    synthesize_ambient_wav(wav_pulse, duration_sec=2.0, rich_pulse=True)
    assert wav_pulse.exists() and wav_pulse.stat().st_size > 1000

    sc_multi = SceneSpec(
        theme="dark_gold",
        duration=5.0,
        multi_track=[
            {"label": "EGO", "color": "purple", "action": "kneel", "emotion": "sad", "start_pct": 40, "end_pct": 10},
            {"label": "DISCIPLINE", "color": "blue", "action": "run", "emotion": "determined", "gender": "girl", "start_pct": 60, "end_pct": 95, "highlight": True, "quote": "Keep going"},
        ],
    )
    frame_multi = render_scene_frame(build_background_cache("dark_gold"), sc_multi, hook="WHO ESCAPES?", scene_t=2.5, scene_duration=5.0)
    assert frame_multi.size == (WIDTH, HEIGHT)

    # Colorful cartoon_3d rendering across visual comparison modes (vertical_split, split_screen, multi_track)
    sc_vs_3d = SceneSpec(
        theme="studio_teal",
        style="cartoon_3d",
        duration=4.0,
        vertical_split={
            "left_label": "11 PM EXCUSES",
            "right_label": "5 AM DISCIPLINE",
            "left_action": "bed_phone",
            "right_action": "study",
            "left_prop": "bed",
            "right_prop": "desk",
        },
        subtitle="Same day. Different choice.",
    )
    assert render_scene_frame(build_background_cache("studio_teal"), sc_vs_3d, hook="CHOOSE HARD", scene_t=1.5, scene_duration=4.0, story_style="cartoon_3d").size == (WIDTH, HEIGHT)
    assert render_scene_frame(build_background_cache("sunny_sky"), sc, hook="CHOOSE HARD", scene_t=1.5, scene_duration=4.5, story_style="cartoon_3d").size == (WIDTH, HEIGHT)
    assert render_scene_frame(build_background_cache("cyber_neon"), sc_multi, hook="WHO ESCAPES?", scene_t=1.5, scene_duration=5.0, story_style="cartoon_3d").size == (WIDTH, HEIGHT)


def test_radium_lab_silicon_chip_and_edge_tts_ssl(tmp_path: Path, monkeypatch):
    import asyncio
    import ssl
    import types

    for prop, action, emotion, therm in (
        ("radium_lab", "breakthrough", "winning", None),
        ("silicon_chip", "kneel", "sad", {"label": "RISK", "start": 80, "end": 95, "color": "red"}),
        ("silicon_chip", "celebrate", "winning", {"label": "SCALE", "start": 30, "end": 100, "color": "gold"}),
    ):
        sc = SceneSpec(
            narration="Keep building through the hardest moment.",
            action=action,
            prop=prop,
            theme="midnight_indigo" if prop == "radium_lab" else "storm_blue",
            hero_gender="girl" if prop == "radium_lab" else "man",
            hero_emotion=emotion,
            thermometer=therm,
            label="BREAKTHROUGH" if action == "celebrate" else "",
        )
        fr = render_scene_frame(build_background_cache(sc.theme), sc, hook="WATCH CLOSELY", scene_t=1.4, scene_duration=3.5)
        assert fr.size == (WIDTH, HEIGHT)
        assert fr.getextrema() != ((0, 0), (0, 0), (0, 0))

    shimmer_wav = tmp_path / "shimmer.wav"
    synthesize_ambient_wav(
        shimmer_wav,
        duration_sec=4.0,
        sample_rate=44100,
        music_style="heartbreak_comeback",
        stereo=True,
        scene_cues=[
            {"start": 0.0, "end": 2.0, "action": "study", "emotion": "focused", "prop": "radium_lab", "weather": "none", "transition": "crossfade", "is_quote": False},
            {"start": 2.0, "end": 4.0, "action": "breakthrough", "emotion": "winning", "prop": "radium_lab", "weather": "confetti", "transition": "crossfade", "is_quote": False},
        ],
    )
    assert shimmer_wav.exists() and shimmer_wav.stat().st_size > 1000

    # Verify _synthesize_edge_tts propagates SSL_CERT_FILE to edge_tts.network.SSL_CTX and edge_tts.communicate.SSL_CTX
    ca_pem = tmp_path / "dummy_ca.pem"
    ca_pem.write_text("dummy-pem", encoding="utf-8")
    monkeypatch.setenv("SSL_CERT_FILE", str(ca_pem))

    sentinel_ctx = object()
    monkeypatch.setattr(ssl, "create_default_context", lambda cafile=None: sentinel_ctx)

    fake_net = types.SimpleNamespace(SSL_CTX="orig_net_ctx")
    fake_comm_mod = types.SimpleNamespace(SSL_CTX="orig_comm_ctx")
    seen_connector_ssl: list[object] = []

    class FakeTCPConnector:
        def __init__(self, ssl=None):
            seen_connector_ssl.append(ssl)

        async def close(self) -> None:
            return None

    fake_aiohttp = types.SimpleNamespace(TCPConnector=FakeTCPConnector)

    class FakeCommunicate:
        def __init__(self, text: str, voice: str, rate: str = "+0%", connector=None):
            self.text = text

        async def save(self, out_path: str) -> None:
            Path(out_path).write_bytes(b"ID3fake")

    fake_pkg = types.SimpleNamespace(Communicate=FakeCommunicate)
    orig_import = __import__("importlib").import_module

    def fake_import(name: str):
        if name == "edge_tts":
            return fake_pkg
        if name == "edge_tts.network":
            return fake_net
        if name == "edge_tts.communicate":
            return fake_comm_mod
        if name == "aiohttp":
            return fake_aiohttp
        return orig_import(name)

    monkeypatch.setattr("stickman_engine.importlib.import_module", fake_import)
    out_mp3 = tmp_path / "voice.mp3"
    asyncio.run(_synthesize_edge_tts("Hello world.", out_mp3, voice="en-US-AndrewNeural", rate="+0%"))
    assert out_mp3.exists()
    assert fake_net.SSL_CTX is sentinel_ctx
    assert fake_comm_mod.SSL_CTX is sentinel_ctx
    assert seen_connector_ssl == [sentinel_ctx]


def test_cartoon_3d_extra_characters_charts_and_fallback(tmp_path: Path, monkeypatch):
    import stickman_engine as se

    for th, bd, ch_cfg in (
        ("studio_teal", "cozy_room", {"type": "cut_grid", "cols": 5, "rows": 3, "cut_ratio": 0.7, "keep_count": 4, "falling": True}),
        ("sunny_sky", "sunny_meadow", {"type": "bars", "left_label": "1997", "left_value": "-$1.04B", "right_label": "1998", "right_value": "+$309M"}),
        ("sunset_coral", "stage_spotlight", {"type": "grid_2x2", "cols": ["CONSUMER", "PRO"], "rows": ["DESK", "PORTABLE"]}),
        ("cyber_neon", "tech_office", {"type": "loss_line"}),
        ("emerald_park", "cozy_room", {"type": "cut_grid", "cols": 5, "rows": 3, "cut_ratio": 0.7}),
    ):
        sc = SceneSpec(
            narration="Focus cuts noise and lifts profits.",
            action="fall" if th == "studio_teal" else ("celebrate" if th == "sunny_sky" else "think"),
            theme=th,
            style="cartoon_3d",
            camera="close_up" if th == "studio_teal" else ("zoom_in" if th == "cyber_neon" else ""),
            backdrop=bd,
            hero_emotion="shocked" if th == "studio_teal" else ("winning" if th == "sunny_sky" else "focused"),
            hero_outfit={"sweater": "#f59e0b", "scarf": "#10b981", "shoes": "#3b82f6", "glasses": True},
            weather="coins" if th == "sunny_sky" else "none",
            chart=ch_cfg,
            extra_characters=[
                {"action": "point", "emotion": "angry", "outfit_color": "#38bdf8", "role_label": "BOSS", "speech_bubble": "FOCUS!"},
                {"action": "celebrate", "emotion": "happy", "gender": "girl", "outfit_color": "#ec4899", "role_label": "TEAM"},
            ],
        )
        fr = render_scene_frame(build_background_cache(th), sc, hook="APPLE WAS DYING. WHY MAKE LESS?", scene_t=1.6, scene_duration=3.2, story_style="cartoon_3d")
        assert fr.size == (WIDTH, HEIGHT)
        assert fr.getextrema() != ((0, 0), (0, 0), (0, 0))

    # Bounded camera framing: close_up must NEVER leak hero sweater/body pixels into caption zone (y >= 1320)
    sc_cu = SceneSpec(
        action="fall",
        theme="studio_teal",
        style="cartoon_3d",
        camera="close_up",
        backdrop="cozy_room",
        hero_emotion="shocked",
        hero_outfit={"sweater": "#ff00ff", "scarf": "#10b981", "shoes": "#3b82f6", "glasses": True},
    )
    fr_cu = render_scene_frame(build_background_cache("studio_teal"), sc_cu, hook="", scene_t=0.5, scene_duration=2.0, story_style="cartoon_3d")
    bottom_band = fr_cu.crop((0, 1320, WIDTH, HEIGHT)).getdata()
    magenta_leaks = sum(1 for r, g, b in bottom_band if r > 220 and g < 60 and b > 220)
    assert magenta_leaks == 0, f"Expected 0 close_up character pixels in caption band, got {magenta_leaks}"

    # Poses stay grounded and balanced across genres (no extreme bent/upside-down angles)
    for act in ("kneel", "study", "fall"):
        p = se._compute_pose(act, 0.8, 0.5, 1.38, 1)
        assert abs(p["torso_lean"]) <= 20.0
        assert p["hip_r"] + p["knee_r"] >= -85.0

    # Continuous natural motion: key poses & split-screen frames must keep moving, never freeze like slides
    for act in ("bed_phone", "study", "celebrate", "fall"):
        assert se._compute_pose(act, 0.2, 0.1, 1.38, 1) != se._compute_pose(act, 1.0, 0.6, 1.38, 1)
    vs_anim = SceneSpec(
        theme="studio_teal",
        style="cartoon_3d",
        duration=3.5,
        vertical_split={"left_action": "bed_phone", "right_action": "study", "left_prop": "bed", "right_prop": "desk"},
    )
    f_early = render_scene_frame(build_background_cache("studio_teal"), vs_anim, hook="TEST", scene_t=0.3, scene_duration=3.5, story_style="cartoon_3d")
    f_mid = render_scene_frame(build_background_cache("studio_teal"), vs_anim, hook="TEST", scene_t=1.4, scene_duration=3.5, story_style="cartoon_3d")
    assert f_early.tobytes() != f_mid.tobytes()

    # goal_steps progressive staircase prop across attempt -> climb (including early rise) -> summit
    for gs_act, gs_t in (("fall", 3.0), ("climb", 0.25), ("climb", 3.0), ("celebrate", 3.0)):
        sc_gs = SceneSpec(action=gs_act, prop="goal_steps", theme="sunny_sky", style="cartoon_3d", backdrop="sunny_meadow", duration=6.0)
        assert render_scene_frame(build_background_cache("sunny_sky"), sc_gs, hook="STEP BY STEP", scene_t=gs_t, scene_duration=6.0, story_style="cartoon_3d").size == (WIDTH, HEIGHT)

    # Defensive fallback: malformed colors / chart / extra_characters must not crash frame rendering
    bad_sc = SceneSpec(
        theme="studio_teal",
        style="unknown_style",
        camera="invalid_cam",
        backdrop="bad_backdrop",
        hero_outfit={"sweater": "not_a_color", "scarf": [999, -5, "bad"]},
        chart={"type": "bars", "left_label": None, "right_value": None},
        extra_characters=["invalid_entry", {"x": 250, "color": "bad", "role_label": "OK"}],  # type: ignore[list-item]
    )
    fr_bad = render_scene_frame(build_background_cache("studio_teal"), bad_sc, hook="SAFE", scene_t=1.0, scene_duration=3.0)
    assert fr_bad.size == (WIDTH, HEIGHT)

    # JSON roundtrip + external 3D fallback -> built-in colorful cartoon_3d MP4 render
    json_3d = [
        {
            "id": "cartoon-3d-fallback-test",
            "title": "Colorful 3D Test #Shorts",
            "hook": "FOCUS WINS",
            "mode": "visual",
            "style": "cartoon_3d",
            "music_style": "uplifting_dawn",
            "metadata": {"use_webgl_3d": True, "render_backend": "3d_auto", "hook_type": "puzzle"},
            "scenes": [
                {
                    "action": "celebrate",
                    "theme": "studio_teal",
                    "camera": "close_up",
                    "backdrop": "cozy_room",
                    "duration": 2.0,
                    "min_duration": 2.0,
                    "hero_emotion": "winning",
                    "weather": "coins",
                    "subtitle": "Focus beats busy.",
                    "chart": {"type": "bars", "left_label": "1997", "left_value": "-1B", "right_label": "1998", "right_value": "+309M"},
                    "extra_characters": [{"action": "wave", "emotion": "happy", "role_label": "ALLY"}],
                }
            ],
        }
    ]
    jp = tmp_path / "cartoon_3d.json"
    jp.write_text(json.dumps(json_3d), encoding="utf-8")
    loaded = load_stories_from_json(jp)
    assert loaded[0].style == "cartoon_3d"
    assert loaded[0].metadata["hook_type"] == "puzzle"
    assert loaded[0].scenes[0].camera == "close_up"
    assert loaded[0].scenes[0].backdrop == "cozy_room"
    assert loaded[0].scenes[0].extra_characters[0]["role_label"] == "ALLY"

    def broken_3d(_story, _out):
        raise RuntimeError("No GPU WebGL in sandbox")

    monkeypatch.setattr(se, "_try_external_3d_render", broken_3d)
    out_mp4 = tmp_path / "fallback_cartoon.mp4"
    se.render_story_to_mp4(loaded[0], out_mp4)
    assert out_mp4.exists() and out_mp4.stat().st_size > 10000


def test_variety_modes_and_music_styles(tmp_path: Path):
    from stories_bank import BUILTIN_STORIES

    # Verify vertical_split, streetlamp_rain + sad subtitle, and gym_bar + pull_up + counter render cleanly
    for st_idx in (0, 1, 2):
        st = BUILTIN_STORIES[st_idx]
        for sc in st.scenes:
            frame = render_scene_frame(
                build_background_cache(sc.theme),
                sc,
                hook=st.hook,
                scene_t=2.0,
                scene_duration=sc.duration,
                watermark=st.watermark,
            )
            assert frame.size == (WIDTH, HEIGHT)

    for idx, style in enumerate(["sad_piano", "tension_tick", "dark_pulse", "uplifting_dawn", "heartbreak_comeback", "drone"]):
        wav_path = tmp_path / f"music_{idx}.wav"
        synthesize_ambient_wav(wav_path, duration_sec=2.0, music_style=style, has_rain=(style == "sad_piano"))
        assert wav_path.exists() and wav_path.stat().st_size > 1000


def test_expressions_gender_dof_quote_and_thermometer(tmp_path: Path):
    for story_id in ("she-walked-away-he-built-an-empire", "thomas-edison-10000-ways"):
        st = next(s for s in BUILTIN_STORIES if s.id == story_id)
        for sc in st.scenes:
            frame = render_scene_frame(
                build_background_cache(sc.theme),
                sc,
                hook=st.hook,
                scene_t=min(1.6, sc.duration * 0.5),
                scene_duration=sc.duration,
                watermark=st.watermark,
                show_progress_bar=st.show_progress_bar,
            )
            assert frame.size == (WIDTH, HEIGHT)
            assert frame.mode == "RGB"
            assert frame.getextrema() != ((0, 0), (0, 0), (0, 0))

    for emo in ("sad", "heartbroken", "angry", "focused", "determined", "shocked", "happy", "winning"):
        sc_emo = SceneSpec(
            action="think",
            prop="streetlamp_rain",
            theme="rainy_slate",
            hero_gender="girl",
            hero_emotion=emo,
            second_character=True,
            second_gender="man",
            second_emotion="shocked",
            second_action="walk_away_sad",
            second_speech_bubble="WAIT...",
            dof_blur=True,
            thermometer={"label": "DRIVE", "start": 10, "end": 95, "color": "gold"},
        )
        fr = render_scene_frame(build_background_cache("rainy_slate"), sc_emo, hook="WATCH THIS", scene_t=1.2, scene_duration=3.0)
        assert fr.size == (WIDTH, HEIGHT)

    json_round = [
        {
            "id": "roundtrip-expr",
            "title": "Roundtrip Expr #Shorts",
            "mode": "visual",
            "music_style": "heartbreak_comeback",
            "scenes": [
                {
                    "action": "kneel",
                    "prop": "heart_break",
                    "theme": "ember_red",
                    "duration": 3.0,
                    "hero_gender": "man",
                    "hero_emotion": "heartbroken",
                    "second_character": True,
                    "second_gender": "girl",
                    "second_emotion": "angry",
                    "second_action": "walk_away_sad",
                    "second_speech_bubble": "BYE.",
                    "dof_blur": True,
                    "transition": "blink",
                    "thermometer": {"label": "PAIN", "start": 20, "end": 95, "color": "red"},
                },
                {
                    "theme": "dark_gold",
                    "duration": 2.5,
                    "quote_card": {"text": "Turn pain into fuel.", "author": "StickMind"},
                },
            ],
        }
    ]
    jp = tmp_path / "expr_stories.json"
    jp.write_text(json.dumps(json_round), encoding="utf-8")
    loaded = load_stories_from_json(jp)
    assert loaded[0].scenes[0].hero_emotion == "heartbroken"
    assert loaded[0].scenes[0].second_gender == "girl"
    assert loaded[0].scenes[0].transition == "blink"
    assert loaded[0].scenes[1].quote_card == {"text": "Turn pain into fuel.", "author": "StickMind"}

    # Movie-ending quote_card with label + fallback text when narration holds the quote
    sc_qc = SceneSpec(
        narration="Busy adds noise. Focus saves everything.",
        theme="studio_teal",
        quote_card={"label": "FINALE", "author": "StickMind"},
    )
    fr_qc = render_scene_frame(build_background_cache("studio_teal"), sc_qc, hook="IGNORED HOOK", scene_t=1.2, scene_duration=2.4)
    assert fr_qc.size == (WIDTH, HEIGHT)
    assert fr_qc.getextrema() != ((0, 0), (0, 0), (0, 0))


def test_synthesize_ambient_wav(tmp_path: Path):
    wav_path = tmp_path / "ambient.wav"
    synthesize_ambient_wav(wav_path, duration_sec=2.0)
    assert wav_path.exists()
    with wave.open(str(wav_path), "rb") as wf:
        assert wf.getnchannels() == 1
        assert wf.getframerate() == 24000
        assert wf.getnframes() == 48000

    stereo_wav = tmp_path / "cinema_stereo.wav"
    cues = [
        {"start": 0.0, "end": 2.5, "action": "kneel", "emotion": "heartbroken", "weather": "rain", "transition": "crossfade", "is_quote": False},
        {"start": 2.5, "end": 5.0, "action": "study", "emotion": "focused", "weather": "none", "transition": "blink", "is_quote": False},
        {"start": 5.0, "end": 8.0, "action": "celebrate", "emotion": "winning", "weather": "confetti", "transition": "crossfade", "is_quote": False},
        {"start": 8.0, "end": 9.5, "action": "think", "emotion": "none", "weather": "none", "transition": "crossfade", "is_quote": True},
    ]
    synthesize_ambient_wav(
        stereo_wav,
        duration_sec=9.5,
        sample_rate=44100,
        rich_pulse=True,
        music_style="heartbreak_comeback",
        has_rain=True,
        stereo=True,
        scene_cues=cues,
    )
    assert stereo_wav.exists()
    with wave.open(str(stereo_wav), "rb") as swf:
        assert swf.getnchannels() == 2
        assert swf.getframerate() == 44100
        assert swf.getnframes() == int(9.5 * 44100)

    # Action-adaptive audio contrast: sleepy bed_phone vs focus study vs running footsteps vs quote card
    import numpy as np

    act_wav = tmp_path / "action_dynamic.wav"
    act_cues = [
        {"start": 0.0, "end": 2.4, "action": "bed_phone", "emotion": "sad", "weather": "none", "is_quote": False},
        {"start": 2.4, "end": 5.0, "action": "study", "emotion": "focused", "weather": "none", "has_vertical_split": True, "is_quote": False},
        {"start": 5.0, "end": 7.6, "action": "run", "emotion": "winning", "weather": "coins", "is_quote": False},
        {"start": 7.6, "end": 9.8, "action": "think", "emotion": "none", "weather": "none", "is_quote": True},
    ]
    synthesize_ambient_wav(act_wav, duration_sec=9.8, sample_rate=24000, rich_pulse=True, music_style="heartbreak_comeback", stereo=True, scene_cues=act_cues)
    with wave.open(str(act_wav), "rb") as awf:
        samples = np.frombuffer(awf.readframes(awf.getnframes()), dtype=np.int16).astype(np.float32).reshape(-1, 2)
    sleep_rms = float(np.sqrt(np.mean(samples[12000 : int(2.2 * 24000)] ** 2)))
    run_rms = float(np.sqrt(np.mean(samples[int(5.1 * 24000) : int(7.4 * 24000)] ** 2)))
    assert run_rms > sleep_rms * 1.4, f"Expected energetic 'run' RMS ({run_rms:.1f}) > sleepy 'bed_phone' RMS ({sleep_rms:.1f})"


def test_story_selection_and_json_roundtrip(tmp_path: Path):
    sample = [
        {
            "id": "custom-story-1",
            "title": "Test Story #Shorts",
            "hook": "Watch this",
            "description": "A short motivational parable.",
            "tags": ["motivation", "shorts"],
            "scenes": [
                {"narration": "First scene text.", "action": "walk", "prop": "mountain", "theme": "storm_blue"},
                {"narration": "Second scene text.", "action": "celebrate", "prop": "summit", "theme": "dark_gold"},
            ],
        }
    ]
    json_path = tmp_path / "stories.json"
    json_path.write_text(json.dumps(sample), encoding="utf-8")
    loaded = load_stories_from_json(json_path)
    assert len(loaded) == 1
    assert loaded[0].id == "custom-story-1"
    assert len(loaded[0].scenes) == 2

    picked = select_stories(BUILTIN_STORIES, used_ids={BUILTIN_STORIES[0].id}, count=3)
    assert len(picked) == 3
    assert BUILTIN_STORIES[0].id not in [s.id for s in picked]
    assert loaded[0].voice_rate == "+0%"


def test_schedule_slots_and_youtube_metadata():
    now_utc = datetime(2026, 12, 28, 1, 0, tzinfo=timezone.utc)  # 06:30 IST
    slots_default = compute_schedule_slots_utc(2, now_utc=now_utc)
    assert slots_default == ["2026-12-28T02:30:00Z", "2026-12-28T13:30:00Z"]  # 08:00 & 19:00 IST

    custom_ist = parse_ist_slots("22:30,18:30,18:30")
    assert custom_ist == [(18, 30), (22, 30)]
    slots_custom = compute_schedule_slots_utc(2, now_utc=now_utc, slots_ist=custom_ist)
    assert slots_custom == ["2026-12-28T13:00:00Z", "2026-12-28T17:00:00Z"]

    for bad_slot in ("", "0800", "25:00", "-1:30", "aa:bb"):
        with pytest.raises(ValueError):
            parse_ist_slots(bad_slot)

    slots = compute_schedule_slots_utc(3, now_utc=now_utc)
    assert len(slots) == 3
    assert slots == sorted(slots)

    meta_sched = build_video_metadata(
        title="He Quit Too Early",
        description="Stay consistent.",
        tags=["motivation"],
        privacy_status="public",
        publish_at_iso=slots[0],
    )
    assert meta_sched["status"]["privacyStatus"] == "private"
    assert meta_sched["status"]["publishAt"] == slots[0]
    assert meta_sched["status"]["license"] == "youtube"
    assert "#Shorts" in meta_sched["snippet"]["description"]
    assert "StickMind" in meta_sched["snippet"]["tags"]
    assert "motivation" in meta_sched["snippet"]["tags"]
    assert sum(len(t) for t in meta_sched["snippet"]["tags"]) <= 500
    assert meta_sched["snippet"]["defaultLanguage"] == "en"
    assert meta_sched["snippet"]["defaultAudioLanguage"] == "en"
    assert meta_sched["snippet"]["categoryId"] == "1"
    assert meta_sched["status"]["selfDeclaredMadeForKids"] is False
    assert meta_sched["paidProductPlacementDetails"]["hasPaidProductPlacement"] is False


def test_analytics_report_assembly(monkeypatch):
    import analytics_feedback as af

    class FakeResp:
        def __init__(self, status_code: int, payload: dict):
            self.status_code = status_code
            self._payload = payload
            self.text = json.dumps(payload)

        def json(self):
            return self._payload

    def fake_get(url, headers=None, params=None, timeout=25):
        if url.endswith("/channels"):
            return FakeResp(
                200,
                {
                    "items": [
                        {
                            "id": "UC_TEST",
                            "snippet": {"title": "Stickman Mind", "customUrl": "@stickmanmind"},
                            "statistics": {"subscriberCount": "100", "viewCount": "5000"},
                            "contentDetails": {"relatedPlaylists": {"uploads": "UU_TEST"}},
                        }
                    ]
                },
            )
        if url.endswith("/playlistItems"):
            return FakeResp(200, {"items": [{"contentDetails": {"videoId": "vid1"}}]})
        if url.endswith("/videos"):
            return FakeResp(
                200,
                {
                    "items": [
                        {
                            "id": "vid1",
                            "snippet": {"title": "Test Short", "publishedAt": "2026-12-27T02:00:00Z"},
                            "status": {"privacyStatus": "public"},
                            "contentDetails": {"duration": "PT28S"},
                            "statistics": {"viewCount": "1200", "likeCount": "95", "commentCount": "2"},
                        }
                    ]
                },
            )
        if "youtubeanalytics.googleapis.com" in url:
            if (params or {}).get("dimensions") == "country":
                return FakeResp(
                    200,
                    {
                        "columnHeaders": [
                            {"name": "country"},
                            {"name": "views"},
                            {"name": "estimatedMinutesWatched"},
                            {"name": "averageViewPercentage"},
                        ],
                        "rows": [
                            ["US", 750, 210, 88.2],
                            ["IN", 250, 60, 72.0],
                        ],
                    },
                )
            return FakeResp(
                200,
                {
                    "columnHeaders": [{"name": "video"}, {"name": "views"}, {"name": "averageViewPercentage"}],
                    "rows": [["vid1", 1200, 94.5]],
                },
            )
        if url.endswith("/commentThreads"):
            return FakeResp(
                200,
                {
                    "items": [
                        {
                            "snippet": {
                                "totalReplyCount": 0,
                                "topLevelComment": {
                                    "id": "c1",
                                    "snippet": {
                                        "videoId": "vid1",
                                        "authorDisplayName": "Viewer1",
                                        "textDisplay": "Great message!",
                                        "likeCount": 3,
                                        "publishedAt": "2026-12-27T03:00:00Z",
                                    },
                                },
                            }
                        }
                    ]
                },
            )
        raise AssertionError(f"Unexpected URL: {url}")

    monkeypatch.setattr(af.requests, "get", fake_get)
    report = af.build_channel_report("fake_token")
    assert report["channel"]["title"] == "Stickman Mind"
    assert report["recent_videos"][0]["analytics"]["averageViewPercentage"] == 94.5
    assert report["top_geographies"][0]["country"] == "US"
    assert report["top_geographies"][0]["view_share_pct"] == 75.0
    assert report["geography_error"] is None
    assert len(report["unanswered_comments"]) == 1
    assert report["unanswered_comments"][0]["comment_id"] == "c1"


def test_facebook_reel_params_and_dotenv(tmp_path: Path, monkeypatch):
    from facebook_uploader import build_reel_finish_params, load_facebook_credentials

    monkeypatch.delenv("FACEBOOK_PAGE_ID", raising=False)
    monkeypatch.delenv("FB_PAGE_ID", raising=False)
    monkeypatch.delenv("FACEBOOK_PAGE_ACCESS_TOKEN", raising=False)
    monkeypatch.delenv("FB_PAGE_ACCESS_TOKEN", raising=False)

    env_path = tmp_path / ".env"
    env_path.write_text("FACEBOOK_PAGE_ID=123456\nFACEBOOK_PAGE_ACCESS_TOKEN=tok_abc\n", encoding="utf-8")
    creds = load_facebook_credentials(dotenv_path=env_path)
    assert creds is not None
    assert creds.page_id == "123456"
    assert creds.access_token == "tok_abc"

    now_utc = datetime(2026, 12, 28, 15, 30, tzinfo=timezone.utc)
    params = build_reel_finish_params(
        video_id="999",
        title="Keep Going #Shorts",
        description="Stay consistent.",
        access_token="tok_abc",
        publish_at_iso="2026-12-29T02:00:00Z",
        now_utc=now_utc,
    )
    assert params["video_state"] == "SCHEDULED"
    assert "scheduled_publish_time" in params
    assert "#Shorts" not in params["title"]
    assert "#Reels" in params["description"]


def test_natural_knee_elbow_kinematics_and_goal_steps_facing():
    from stickman_engine import _compute_pose, _face_eye_layout

    for act in ("walk", "step_up", "run", "jump_reach", "walk_away_sad"):
        for t in (0.1, 0.55, 1.25, 2.4):
            p_pos = _compute_pose(act, t, progress=0.45, scale=1.0, facing=1)
            assert p_pos["knee_l"] <= 0.0, f"{act} left knee hyperextended at t={t}: {p_pos}"
            assert p_pos["knee_r"] <= 0.0, f"{act} right knee hyperextended at t={t}: {p_pos}"
            assert p_pos["elb_l"] >= 0.0, f"{act} left elbow bent backwards at t={t}: {p_pos}"
            assert p_pos["elb_r"] >= 0.0, f"{act} right elbow bent backwards at t={t}: {p_pos}"

            p_neg = _compute_pose(act, t, progress=0.45, scale=1.0, facing=-1)
            assert p_neg["knee_l"] >= 0.0
            assert p_neg["knee_r"] >= 0.0

    # Verify 4-phase walk gait flexes swing knee sharply and rolls ankles heel-to-toe
    p_swing = _compute_pose("walk", 0.0, progress=0.2, scale=1.0, facing=1)
    p_strike = _compute_pose("walk", (3.14159265 / 2.0) / 4.5, progress=0.2, scale=1.0, facing=1)
    assert p_swing["knee_l"] < -35.0
    assert p_strike["knee_l"] > -15.0
    assert p_strike["foot_l"] < -5.0  # heel-strike toe up

    # Verify 3/4 side-profile face layout shifts eyes & mouth toward facing direction and foreshortens far eye
    nl_f, nw_f, fl_f, fw_f, mx_f, _, _ = _face_eye_layout((500.0, 500.0), 40.0, facing=1, head_turn=0.0)
    assert abs((nl_f + fl_f) * 0.5 - 500.0) < 0.01 and abs(mx_f - 500.0) < 0.01 and nw_f == fw_f == 1.0
    nl_r, nw_r, fl_r, fw_r, mx_r, _, _ = _face_eye_layout((500.0, 500.0), 40.0, facing=1, head_turn=1.0)
    assert nl_r > 500.0 and fl_r > nl_r and mx_r > 510.0 and fw_r < nw_r
    nl_l, _, fl_l, _, mx_l, _, _ = _face_eye_layout((500.0, 500.0), 40.0, facing=-1, head_turn=1.0)
    assert nl_l < 500.0 and fl_l < nl_l and mx_l < 490.0

    bg = build_background_cache("sunny_sky")
    sc = SceneSpec(
        narration="Stop rushing.",
        subtitle="Stop rushing.",
        action="fall",
        prop="goal_steps",
        theme="sunny_sky",
        backdrop="sunny_meadow",
        hero_emotion="determined",
        camera="wide",
        style="cartoon_3d",
    )
    for t in (1.2, 2.4, 3.6, 4.7, 5.5):
        img = render_scene_frame(bg, sc, "GOAL TOO HIGH?", t, 5.8, story_style="cartoon_3d")
        assert img.size == (WIDTH, HEIGHT)


def test_white_hairless_head_and_dynamic_goal_steps_audio(tmp_path: Path):
    import numpy as np

    # Default cartoon_3d character renders a clean smooth white head (no black hair cap pixels above brow)
    bg = build_background_cache("sunny_sky")
    sc = SceneSpec(
        narration="Walk.",
        subtitle="Walk.",
        action="walk",
        prop="none",
        theme="sunny_sky",
        backdrop="sunny_meadow",
        hero_emotion="focused",
        camera="wide",
        style="cartoon_3d",
    )
    img = render_scene_frame(bg, sc, "", 0.4, 3.0, story_style="cartoon_3d")
    # Sample upper head region around (char_x ~ 306, head top) to confirm no dark hair cap dominates
    arr = np.array(img)
    head_band = arr[830:920, 250:370]
    white_px = int(np.sum((head_band[:, :, 0] > 235) & (head_band[:, :, 1] > 235) & (head_band[:, :, 2] > 230)))
    assert white_px > 400, f"Expected smooth white head pixels in cartoon_3d, found {white_px}"

    # Verify sub-scene adaptive audio builds peak energy at the trophy celebration drop (after progress=0.42)
    cues = [
        {"start": 0.0, "end": 5.8, "action": "fall", "emotion": "sad", "prop": "goal_steps"},
        {"start": 5.8, "end": 12.3, "action": "climb", "emotion": "focused", "prop": "goal_steps"},
        {"start": 12.3, "end": 18.5, "action": "celebrate", "emotion": "winning", "prop": "goal_steps"},
        {"start": 18.5, "end": 22.5, "is_quote": True},
    ]
    wav_path = tmp_path / "goal_steps_dyn.wav"
    synthesize_ambient_wav(wav_path, duration_sec=22.5, sample_rate=24000, rich_pulse=True, music_style="sad_piano", stereo=True, scene_cues=cues)
    with wave.open(str(wav_path), "rb") as wf:
        pcm = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
    stereo = pcm.reshape(-1, 2)
    sad_rms = float(np.sqrt(np.mean(stereo[int(3.6 * 24000):int(5.1 * 24000)] ** 2)))
    drop_rms = float(np.sqrt(np.mean(stereo[int(14.9 * 24000):int(17.5 * 24000)] ** 2)))
    assert drop_rms > sad_rms * 1.15, f"Expected peak drop energy > sad retreat ({drop_rms:.4f} vs {sad_rms:.4f})"
