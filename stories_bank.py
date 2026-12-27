"""Built-in motivational stickman story parables and JSON loader."""

from __future__ import annotations

import json
from pathlib import Path

from stickman_engine import SceneSpec, StorySpec

BUILTIN_STORIES: list[StorySpec] = [
    StorySpec(
        id="three-feet-from-gold",
        title="He Quit 3 Feet Before His Breakthrough #Shorts",
        hook="99% quit right here",
        description="Two miners dug for months. One walked away three feet from the breakthrough. Consistency outlasts intensity.",
        tags=["motivation", "stickman", "consistency", "nevergiveup", "shorts"],
        scenes=[
            SceneSpec("He dug into dark stone for months, chasing a promise nobody else believed.", "dig", "rock_wall", "dark_gold"),
            SceneSpec("Every swing hurt. Every night felt empty. Eventually, doubt got louder than hope.", "think", "rock_wall", "storm_blue"),
            SceneSpec("He dropped his pickaxe and walked away, unaware the diamonds were inches behind the rock.", "walk", "diamonds", "ember_red"),
            SceneSpec("Don't quit in the silent middle. One more honest day might break the wall.", "breakthrough", "diamonds", "dawn_amber"),
        ],
    ),
    StorySpec(
        id="invisible-backpack",
        title="Drop the Weight Nobody Sees #Shorts",
        hook="Why you feel so tired",
        description="You aren't lazy—you're carrying yesterday's regrets into today's climb. Put the weight down.",
        tags=["mindset", "stickman", "selfimprovement", "focus", "shorts"],
        scenes=[
            SceneSpec("Every step felt ten times heavier than it looked to everyone watching.", "carry", "boulder", "storm_blue"),
            SceneSpec("Not because the hill was steep, but because he carried old regrets on his back.", "think", "boulder", "ember_red"),
            SceneSpec("The moment he finally forgave himself, the invisible stone hit the ground.", "walk", "none", "dawn_amber"),
            SceneSpec("Travel light. Tomorrow needs your energy, not yesterday's weight.", "run", "summit", "dark_gold"),
        ],
    ),
    StorySpec(
        id="sharpen-the-axe",
        title="Why Hard Work Alone Loses #Shorts",
        hook="Work smarter, not just harder",
        description="Two builders swung all day. Only one stopped to sharpen the blade. Skill beats blind exhaustion.",
        tags=["discipline", "stickman", "productivity", "success", "shorts"],
        scenes=[
            SceneSpec("For hours he swung at the hardest obstacle in his path with dull effort.", "dig", "axe_tree", "ember_red"),
            SceneSpec("Exhaustion isn't progress. So he paused for ten quiet minutes to sharpen his skill.", "sharpen", "axe_tree", "storm_blue"),
            SceneSpec("When he stepped back up, one clean strike achieved what hours of panic couldn't.", "breakthrough", "axe_tree", "dark_gold"),
            SceneSpec("Slow down to sharpen your mind. Then strike with precision.", "celebrate", "summit", "dawn_amber"),
        ],
    ),
    StorySpec(
        id="compete-with-yesterday",
        title="Your Only Real Opponent #Shorts",
        hook="Stop racing strangers",
        description="Comparing your chapter one to someone else's chapter twenty steals your focus. Beat yesterday's version of you.",
        tags=["mindset", "stickman", "growth", "motivation", "shorts"],
        scenes=[
            SceneSpec("He kept sprinting while looking sideways, exhausted by everybody else's pace.", "run", "shadow_self", "storm_blue"),
            SceneSpec("Then he stopped and stared at the only rival that ever mattered: yesterday's self.", "think", "shadow_self", "dark_gold", second_character=True),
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
        scenes=[
            SceneSpec("Under hard concrete, there are no cheers, no spotlights, and no instant rewards.", "think", "seed_concrete", "storm_blue"),
            SceneSpec("Day after day, quiet discipline pushes upward against everything telling it to stop.", "climb", "seed_concrete", "dark_gold"),
            SceneSpec("And one morning, the same stone that buried it cracks wide open.", "breakthrough", "seed_concrete", "dawn_amber"),
            SceneSpec("Your quiet nights are building roots nobody can break.", "celebrate", "seed_concrete", "dark_gold"),
        ],
    ),
    StorySpec(
        id="stairs-from-failures",
        title="Use Every Mistake as a Step #Shorts",
        hook="Failed again? Good.",
        description="Every setback drops a brick in front of you—trip over it, or stack it into stairs.",
        tags=["failure", "stickman", "resilience", "mindset", "shorts"],
        scenes=[
            SceneSpec("Every mistake felt like another heavy block dropped straight across his road.", "carry", "boulder", "ember_red"),
            SceneSpec("He could stare at the wall and complain—or start stacking every lesson beneath his feet.", "think", "stairs", "storm_blue"),
            SceneSpec("Mistake by mistake, the rubble turned into a staircase nobody else could climb.", "climb", "stairs", "dark_gold"),
            SceneSpec("Stand on what tried to stop you. The view is higher from here.", "celebrate", "summit", "dawn_amber"),
        ],
    ),
    StorySpec(
        id="value-your-hours",
        title="The Price You Never Get Back #Shorts",
        hook="Watch where today goes",
        description="You can earn money twice. You never spend the same hour twice. Guard your attention.",
        tags=["time", "stickman", "focus", "discipline", "shorts"],
        scenes=[
            SceneSpec("He traded his brightest hours for cheap distractions that vanished by midnight.", "walk", "hourglass", "ember_red"),
            SceneSpec("Then he watched the sand drop—and realized money returns, but hours never do.", "think", "hourglass", "storm_blue"),
            SceneSpec("So he locked the noise out and protected two focused hours every single morning.", "sharpen", "hourglass", "dark_gold"),
            SceneSpec("Guard your mornings. That's where your future is actually built.", "celebrate", "summit", "dawn_amber"),
        ],
    ),
    StorySpec(
        id="mountain-in-fog",
        title="You Don't Need to See the Whole Mountain #Shorts",
        hook="Just take the next step",
        description="Overthinking the whole journey freezes you. Momentum only asks for the next visible step.",
        tags=["action", "stickman", "clarity", "motivation", "shorts"],
        scenes=[
            SceneSpec("He stood frozen at the bottom, terrified because the summit was hidden in fog.", "think", "mountain", "storm_blue"),
            SceneSpec("You don't need to see mile ten to walk mile one. Just look at the next stone.", "walk", "mountain", "dark_gold"),
            SceneSpec("Step after step, the fog cleared—not before he moved, but because he moved.", "climb", "mountain", "dawn_amber"),
            SceneSpec("Clarity follows action. Start moving before you feel ready.", "celebrate", "summit", "dark_gold"),
        ],
    ),
    StorySpec(
        id="nobody-is-coming",
        title="The Day Everything Finally Changed #Shorts",
        hook="Stop waiting for rescue",
        description="Everything shifted the moment he stopped waiting for motivation and built a system.",
        tags=["selfdiscipline", "stickman", "habits", "motivation", "shorts"],
        scenes=[
            SceneSpec("For years he waited for Monday, for luck, for somebody else to open the door.", "think", "none", "storm_blue"),
            SceneSpec("Nothing changed until he realized nobody was coming to build his life for him.", "walk", "none", "ember_red"),
            SceneSpec("No applause. Just waking up early, showing up daily, and keeping promises to himself.", "run", "stairs", "dark_gold"),
            SceneSpec("Be the rescue you waited for. Start today.", "celebrate", "summit", "dawn_amber"),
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
                narration=s["narration"],
                action=s.get("action", "walk"),
                prop=s.get("prop", "none"),
                theme=s.get("theme", "dark_gold"),
                caption=s.get("caption", ""),
                min_duration=float(s.get("min_duration", 3.2)),
                second_character=bool(s.get("second_character", False)),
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
                voice=item.get("voice", "en-US-AndrewMultilingualNeural"),
                voice_rate=item.get("voice_rate", "+6%"),
            )
        )
    return stories
