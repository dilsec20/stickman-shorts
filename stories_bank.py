"""Built-in motivational stickman story parables (visual-only & narrated) and JSON loader."""

from __future__ import annotations

import json
from pathlib import Path

from stickman_engine import SceneSpec, StorySpec

BUILTIN_STORIES: list[StorySpec] = [
    StorySpec(
        id="who-escapes-the-trap",
        title="Who Escapes? Ego vs Discipline #Shorts",
        hook="WHO ESCAPES THE TRAP?",
        description="Ego and comfort keep scrolling. Discipline keeps moving quietly until the door opens.",
        tags=["discipline", "motivation", "stickman", "mindset", "shorts"],
        mode="visual",
        scenes=[
            SceneSpec(
                theme="dark_gold",
                duration=5.5,
                multi_track=[
                    {"label": "EGO", "color": "purple", "action": "kneel", "metric_label": "FOCUS", "start_pct": 42, "end_pct": 12},
                    {"label": "EXCUSES", "color": "red", "action": "bow", "metric_label": "FOCUS", "start_pct": 35, "end_pct": 18},
                    {"label": "DISCIPLINE", "color": "blue", "action": "run", "metric_label": "FOCUS", "start_pct": 65, "end_pct": 98, "highlight": True, "quote": "Keep moving."},
                    {"label": "MOTIVATION", "color": "gold", "action": "walk", "metric_label": "FOCUS", "start_pct": 85, "end_pct": 34},
                ],
            ),
            SceneSpec(
                action="breakthrough",
                prop="diamonds",
                theme="dawn_amber",
                duration=5.0,
                weather="sparks",
                label="DISCIPLINE WINS",
            ),
        ],
    ),
    StorySpec(
        id="hard-work-beats-shortcuts",
        title="Hard Work Outlasts Every Shortcut #Shorts",
        description="Shortcuts look easy at first—until the shortcut runs out. Consistent daily effort reaches the summit.",
        tags=["motivation", "stickman", "discipline", "hardwork", "shorts"],
        mode="visual",
        scenes=[
            SceneSpec(
                action="climb",
                prop="money_stairs",
                theme="dark_gold",
                duration=4.5,
                weather="sparks",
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
            ),
            SceneSpec(
                action="dig",
                prop="brick_wall",
                theme="storm_blue",
                duration=5.0,
                weather="rain",
                split_screen={
                    "top_label": "COMFORT",
                    "top_action": "walk",
                    "top_prop": "vip_door",
                    "top_hand_prop": "briefcase",
                    "top_color": "gray",
                    "bottom_label": "DISCIPLINE",
                    "bottom_action": "dig",
                    "bottom_prop": "brick_wall",
                    "bottom_color": "white",
                },
            ),
            SceneSpec(
                action="stand_tall",
                prop="sunbeam",
                theme="dawn_amber",
                duration=5.5,
                split_screen={
                    "top_label": "EXCUSES",
                    "top_action": "kneel",
                    "top_prop": "none",
                    "top_hand_prop": "none",
                    "top_color": "gray",
                    "bottom_label": "CONSISTENCY",
                    "bottom_action": "celebrate",
                    "bottom_prop": "sunbeam",
                    "bottom_color": "white",
                },
            ),
        ],
    ),
    StorySpec(
        id="dont-follow-the-crowd",
        title="Stop Following a Blind Crowd #Shorts",
        description="Most people walk off the cliff simply because everyone else is walking that way. Take off the blindfold.",
        tags=["mindset", "stickman", "focus", "discipline", "shorts"],
        mode="visual",
        scenes=[
            SceneSpec(
                action="walk",
                prop="blindfold_cliff",
                theme="ember_red",
                duration=5.0,
                crowd_count=4,
                label="THE CROWD",
            ),
            SceneSpec(
                action="pull_blindfold",
                prop="blindfold_cliff",
                theme="storm_blue",
                duration=4.5,
                crowd_count=3,
                speech_bubble="WHY AM I FOLLOWING THEM?",
            ),
            SceneSpec(
                action="stand_tall",
                prop="sunbeam",
                theme="dawn_amber",
                duration=5.0,
                label="CHOOSE YOUR OWN PATH",
                weather="sparks",
            ),
        ],
    ),
    StorySpec(
        id="silent-nights-build-champions",
        title="The Best Revenge Is Quiet Success #Shorts",
        description="Let them doubt you while you study and build in silence. Your results will speak.",
        tags=["success", "stickman", "resilience", "motivation", "shorts"],
        mode="visual",
        scenes=[
            SceneSpec(
                action="bow",
                prop="none",
                theme="ember_red",
                duration=4.5,
                second_character=True,
                speech_bubble="YOU WILL NEVER MAKE IT.",
            ),
            SceneSpec(
                action="study",
                prop="desk_books",
                theme="storm_blue",
                duration=5.5,
                label="SILENT NIGHTS",
            ),
            SceneSpec(
                action="celebrate",
                prop="summit",
                theme="dawn_amber",
                duration=5.0,
                weather="confetti",
                label="PROVE YOURSELF RIGHT",
            ),
        ],
    ),
    StorySpec(
        id="three-feet-from-gold",
        title="He Quit 3 Feet Before His Breakthrough #Shorts",
        hook="99% quit right here",
        description="Two miners dug for months. One walked away three feet from the breakthrough. Consistency outlasts intensity.",
        tags=["motivation", "stickman", "consistency", "nevergiveup", "shorts"],
        mode="narrated",
        scenes=[
            SceneSpec("He dug into dark stone for months, chasing a promise nobody else believed.", "dig", "rock_wall", "dark_gold"),
            SceneSpec("Every swing hurt. Eventually, doubt got louder than hope.", "kneel", "rock_wall", "storm_blue"),
            SceneSpec("He dropped his pickaxe and walked away, inches from the diamonds.", "walk", "diamonds", "ember_red"),
            SceneSpec("Don't quit in the silent middle. One more honest day breaks the wall.", "breakthrough", "diamonds", "dawn_amber"),
        ],
    ),
    StorySpec(
        id="invisible-backpack",
        title="Drop the Weight Nobody Sees #Shorts",
        hook="Why you feel so tired",
        description="You aren't lazy—you're carrying yesterday's regrets into today's climb. Put the weight down.",
        tags=["mindset", "stickman", "selfimprovement", "focus", "shorts"],
        mode="narrated",
        scenes=[
            SceneSpec("Every step felt ten times heavier than it looked to everyone watching.", "carry", "boulder", "storm_blue"),
            SceneSpec("Not because the hill was steep, but because he carried old regrets on his back.", "think", "boulder", "ember_red"),
            SceneSpec("The moment he forgave himself, the invisible stone hit the ground.", "walk", "none", "dawn_amber"),
            SceneSpec("Travel light. Tomorrow needs your energy, not yesterday's weight.", "run", "summit", "dark_gold"),
        ],
    ),
    StorySpec(
        id="sharpen-the-axe",
        title="Why Hard Work Alone Loses #Shorts",
        hook="Work smarter, not just harder",
        description="Two builders swung all day. Only one stopped to sharpen the blade. Skill beats blind exhaustion.",
        tags=["discipline", "stickman", "productivity", "success", "shorts"],
        mode="narrated",
        scenes=[
            SceneSpec("For hours he swung at the hardest obstacle in his path with dull effort.", "dig", "axe_tree", "ember_red"),
            SceneSpec("Exhaustion isn't progress. He paused for ten quiet minutes to sharpen his skill.", "sharpen", "axe_tree", "storm_blue"),
            SceneSpec("One clean strike achieved what hours of panic couldn't.", "breakthrough", "axe_tree", "dark_gold"),
            SceneSpec("Slow down to sharpen your mind. Then strike with precision.", "celebrate", "summit", "dawn_amber"),
        ],
    ),
    StorySpec(
        id="compete-with-yesterday",
        title="Your Only Real Opponent #Shorts",
        hook="Stop racing strangers",
        description="Comparing your chapter one to someone else's chapter twenty steals your focus. Beat yesterday's version of you.",
        tags=["mindset", "stickman", "growth", "motivation", "shorts"],
        mode="narrated",
        scenes=[
            SceneSpec("He kept sprinting while looking sideways, exhausted by everybody else's pace.", "run", "shadow_self", "storm_blue"),
            SceneSpec("Then he stopped and stared at the only rival that mattered: yesterday's self.", "think", "shadow_self", "dark_gold", second_character=True),
            SceneSpec("One percent sharper today. One honest step further than last night.", "climb", "stairs", "dawn_amber"),
            SceneSpec("Beat who you were yesterday, and nobody can touch your momentum.", "celebrate", "summit", "dark_gold"),
        ],
    ),
    StorySpec(
        id="seed-through-concrete",
        title="Growth Looks Silent Before It Breaks Through #Shorts",
        hook="Nobody claps underground",
        description="A seed pushes through dark dirt long before anyone sees a leaf. Keep building in silence.",
        tags=["patience", "stickman", "discipline", "motivation", "shorts"],
        mode="narrated",
        scenes=[
            SceneSpec("Under hard concrete, there are no cheers, no spotlights, and no instant rewards.", "think", "seed_concrete", "storm_blue"),
            SceneSpec("Day after day, quiet discipline pushes upward against everything telling it to stop.", "climb", "seed_concrete", "dark_gold"),
            SceneSpec("One morning, the same stone that buried it cracks wide open.", "breakthrough", "seed_concrete", "dawn_amber"),
            SceneSpec("Your quiet nights are building roots nobody can break.", "celebrate", "seed_concrete", "dark_gold"),
        ],
    ),
    StorySpec(
        id="stairs-from-failures",
        title="Use Every Mistake as a Step #Shorts",
        hook="Failed again? Good.",
        description="Every setback drops a brick in front of you—trip over it, or stack it into stairs.",
        tags=["failure", "stickman", "resilience", "mindset", "shorts"],
        mode="narrated",
        scenes=[
            SceneSpec("Every mistake felt like another heavy block dropped across his road.", "carry", "boulder", "ember_red"),
            SceneSpec("He could complain—or stack every lesson beneath his feet.", "think", "stairs", "storm_blue"),
            SceneSpec("Mistake by mistake, the rubble turned into a staircase nobody else could climb.", "climb", "stairs", "dark_gold"),
            SceneSpec("Stand on what tried to stop you. The view is higher from here.", "celebrate", "summit", "dawn_amber"),
        ],
    ),
]


def load_stories_from_json(path: Path) -> list[StorySpec]:
    """Load StorySpec list from a JSON file generated by daily trend research."""
    raw = json.loads(path.read_text(encoding="utf-8"))
    items = raw if isinstance(raw, list) else raw.get("stories", [])
    stories: list[StorySpec] = []
    for item in items:
        scenes = [
            SceneSpec(
                narration=s.get("narration", ""),
                action=s.get("action", "walk"),
                prop=s.get("prop", "none"),
                theme=s.get("theme", "dark_gold"),
                caption=s.get("caption", ""),
                min_duration=float(s.get("min_duration", 3.2)),
                duration=float(s.get("duration", 4.2)),
                second_character=bool(s.get("second_character", False)),
                crowd_count=int(s.get("crowd_count", 0)),
                label=s.get("label", ""),
                speech_bubble=s.get("speech_bubble", ""),
                weather=s.get("weather", "none"),
                split_screen=s.get("split_screen"),
                multi_track=s.get("multi_track"),
            )
            for s in item["scenes"]
        ]
        stories.append(
            StorySpec(
                id=item["id"],
                title=item["title"],
                hook=item.get("hook", ""),
                description=item.get("description", item["title"]),
                tags=list(item.get("tags", ["motivation", "stickman", "shorts"])),
                scenes=scenes,
                voice=item.get("voice", "en-US-AndrewNeural"),
                voice_rate=item.get("voice_rate", "+6%"),
                mode=item.get("mode", "narrated"),
                watermark=item.get("watermark", "@StickMindShorts"),
                show_progress_bar=bool(item.get("show_progress_bar", False)),
            )
        )
    return stories
