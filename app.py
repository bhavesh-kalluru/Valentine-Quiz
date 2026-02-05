import json
from dataclasses import dataclass
from typing import Dict, List, Tuple, Any
import streamlit as st
from statistics import mean
from datetime import date
import zipfile
import io


CATEGORIES = [
    "Communication & Conflict",
    "Quality Time & Rituals",
    "Values & Future",
    "Affection & Appreciation",
    "Adventure & Growth",
    "Lifestyle & Logistics",
]

STYLE_TAGS = [
    "direct", "gentle", "planner", "spontaneous",
    "words", "actions", "touch", "time", "gifts", "service"
]

STAGES = ["dating/new", "long-term", "married", "long distance"]
VIBES = ["funny", "romantic", "nerdy", "minimalist", "spicy-but-clean"]
TIME_CHOICES = ["5 min", "10 min", "15 min"]


def round_int(x: float) -> int:
    return int(round(x))


def detect_style_tags(text: str, guidance: List[Dict[str, Any]]) -> List[str]:
    """Pick up to 2 tags based on keyword signals (lightweight; not 'diagnostic')."""
    t = (text or "").lower()
    scores: List[Tuple[int, str]] = []
    for g in guidance:
        tag = g["tag"]
        signals = g.get("signals", [])
        hits = 0
        for sig in signals:
            if sig.lower() in t:
                hits += 1
        if hits > 0:
            scores.append((hits, tag))
    scores.sort(reverse=True)
    return [tag for _, tag in scores[:2]]


def vibe_tone(vibe: str) -> Dict[str, str]:
    vibe = vibe or "romantic"
    if vibe == "funny":
        return {"sparkle": "with a wink and a high-five", "signoff": "Now go be adorable."}
    if vibe == "nerdy":
        return {"sparkle": "with charming data energy", "signoff": "Proceed to the cuddle protocol."}
    if vibe == "minimalist":
        return {"sparkle": "clean, calm, and real", "signoff": "Simple. Sweet. Yours."}
    if vibe == "spicy-but-clean":
        return {"sparkle": "with playful spark (PG-rated, promise)", "signoff": "Go flirt responsibly."}
    return {"sparkle": "with a little romance in the margins", "signoff": "Keep choosing each other."}


QUIZ = {
    "meta": {
        "title": "Valentine’s Day Couple Quiz",
        "instructions_for_couple": (
            "Grab snacks, set a timer for your chosen pace, and answer in parallel—no coaching, no debating mid-question. "
            "For multiple-choice, pick the option that feels most true most days (not your “best day” self). "
            "For short answers, keep it sweet and specific: 1–3 sentences each. "
            "When you’re done, swap answers, give each other one appreciative high-five, then score it together."
        )
    },
    "questions": [
        # Communication & Conflict
        {
            "question_id": "Q01",
            "category": "Communication & Conflict",
            "type": "multiple_choice",
            "text": "When a small misunderstanding pops up, what helps you two reset fastest?",
            "options": {
                "A": "Say it plainly right away, then move on.",
                "B": "Take a breather, then return with calmer words.",
                "C": "Talk it out with a quick plan so it doesn’t repeat.",
                "D": "Break the tension with humor, then circle back if needed."
            },
            "scoring_map": {
                "A": {"alignment_score": 3, "style_tag": "direct"},
                "B": {"alignment_score": 3, "style_tag": "gentle"},
                "C": {"alignment_score": 3, "style_tag": "planner"},
                "D": {"alignment_score": 2, "style_tag": "spontaneous"}
            }
        },
        {
            "question_id": "Q02",
            "category": "Communication & Conflict",
            "type": "multiple_choice",
            "text": "If one of you is annoyed but not ready to talk, what’s the kindest default move?",
            "options": {
                "A": "Ask one clear question: “Want to talk now or later?”",
                "B": "Offer space and a small comfort (tea, blanket, meme).",
                "C": "Name the next step: “Let’s pick a time tonight to check in.”",
                "D": "Do something normal together first (walk, dishes) and let it soften."
            },
            "scoring_map": {
                "A": {"alignment_score": 3, "style_tag": "direct"},
                "B": {"alignment_score": 3, "style_tag": "service"},
                "C": {"alignment_score": 3, "style_tag": "planner"},
                "D": {"alignment_score": 2, "style_tag": "time"}
            }
        },
        {
            "question_id": "Q03",
            "category": "Communication & Conflict",
            "type": "short_answer",
            "text": "Finish this sentence: “When we disagree, I feel most cared for when you ________.”",
            "rubric": {
                "alignment_scoring": {
                    "0": "Answers clash hard; no compromise language.",
                    "1": "Different needs but respect is present.",
                    "2": "Compatible needs or a clear compromise.",
                    "3": "Very aligned + includes a repair ritual."
                },
                "style_tags_guidance": [
                    {"tag": "direct", "signals": ["say", "clear", "straight", "name it", "honest"]},
                    {"tag": "gentle", "signals": ["soft", "kind", "tone", "reassure", "calm"]},
                    {"tag": "planner", "signals": ["plan", "time", "schedule", "next step", "agreement"]},
                    {"tag": "time", "signals": ["walk", "sit together", "together", "hang out"]},
                    {"tag": "touch", "signals": ["hug", "cuddle", "hold hands", "kiss"]},
                    {"tag": "service", "signals": ["make", "do", "help", "take care", "handle"]},
                    {"tag": "words", "signals": ["tell me", "say", "affirm", "reassure", "apologize"]},
                    {"tag": "actions", "signals": ["show", "prove", "follow through", "change"]}
                ],
                "conversion_rule": "Pick 1–2 style_tags per person from their wording. Score alignment 0–3 by how compatible the two answers are."
            }
        },

        # Quality Time & Rituals
        {
            "question_id": "Q04",
            "category": "Quality Time & Rituals",
            "type": "multiple_choice",
            "text": "Your ideal “weekday reconnect” looks like:",
            "options": {
                "A": "A 10–15 minute check-in chat (eyes, not phones).",
                "B": "Doing a task together (cook, tidy, errands) while talking.",
                "C": "A planned mini-ritual (walk, show episode, tea time).",
                "D": "A spontaneous little hang—whatever happens, happens."
            },
            "scoring_map": {
                "A": {"alignment_score": 3, "style_tag": "words"},
                "B": {"alignment_score": 3, "style_tag": "service"},
                "C": {"alignment_score": 3, "style_tag": "planner"},
                "D": {"alignment_score": 2, "style_tag": "spontaneous"}
            }
        },
        {
            "question_id": "Q05",
            "category": "Quality Time & Rituals",
            "type": "multiple_choice",
            "text": "If you have a free hour together, which choice feels most like “us”?",
            "options": {
                "A": "Deep talk + a cozy corner.",
                "B": "Do something productive, then celebrate with snacks.",
                "C": "A shared hobby/game/date-ish activity.",
                "D": "An impulsive outing or mini-adventure."
            },
            "scoring_map": {
                "A": {"alignment_score": 3, "style_tag": "time"},
                "B": {"alignment_score": 2, "style_tag": "actions"},
                "C": {"alignment_score": 3, "style_tag": "time"},
                "D": {"alignment_score": 2, "style_tag": "spontaneous"}
            }
        },
        {
            "question_id": "Q06",
            "category": "Quality Time & Rituals",
            "type": "short_answer",
            "text": "Name one tiny ritual you’d love to make “official” for the next month (keep it easy).",
            "rubric": {
                "alignment_scoring": {
                    "0": "Incompatible effort/vibe; no bridge.",
                    "1": "Different but workable and low-effort.",
                    "2": "Common core or similar cadence.",
                    "3": "Matches closely + realistic cadence."
                },
                "style_tags_guidance": [
                    {"tag": "planner", "signals": ["every", "weekly", "schedule", "set time", "routine"]},
                    {"tag": "spontaneous", "signals": ["whenever", "surprise", "random", "in the moment"]},
                    {"tag": "time", "signals": ["together", "date", "walk", "no phones", "hang out"]},
                    {"tag": "service", "signals": ["cook", "prep", "help", "do", "clean"]},
                    {"tag": "words", "signals": ["check-in", "talk", "share", "gratitude"]},
                    {"tag": "touch", "signals": ["cuddle", "hug", "massage"]}
                ],
                "conversion_rule": "Assign 1–2 tags per person. Score 0–3 by cadence + effort similarity."
            }
        },

        # Values & Future
        {
            "question_id": "Q07",
            "category": "Values & Future",
            "type": "multiple_choice",
            "text": "When you imagine the next year, what feels most exciting to build together?",
            "options": {
                "A": "Better communication and fewer ‘guess what I meant’ moments.",
                "B": "A cozy home vibe—comfort, routines, and support.",
                "C": "A shared plan (trip, project, milestone) with steps.",
                "D": "More stories: trying new things and collecting memories."
            },
            "scoring_map": {
                "A": {"alignment_score": 3, "style_tag": "words"},
                "B": {"alignment_score": 3, "style_tag": "time"},
                "C": {"alignment_score": 3, "style_tag": "planner"},
                "D": {"alignment_score": 3, "style_tag": "spontaneous"}
            }
        },
        {
            "question_id": "Q08",
            "category": "Values & Future",
            "type": "multiple_choice",
            "text": "A decision feels ‘good and right’ when:",
            "options": {
                "A": "We talk it through clearly and both feel heard.",
                "B": "It protects our peace and closeness.",
                "C": "It makes practical sense and we can map the next steps.",
                "D": "It leaves room for joy and flexibility."
            },
            "scoring_map": {
                "A": {"alignment_score": 3, "style_tag": "direct"},
                "B": {"alignment_score": 3, "style_tag": "gentle"},
                "C": {"alignment_score": 3, "style_tag": "planner"},
                "D": {"alignment_score": 2, "style_tag": "spontaneous"}
            }
        },
        {
            "question_id": "Q09",
            "category": "Values & Future",
            "type": "short_answer",
            "text": "What’s one value you hope your relationship is known for—and one small way to show it this week?",
            "rubric": {
                "alignment_scoring": {
                    "0": "Values clash strongly; no bridge.",
                    "1": "Values differ but can complement; ideas are vague.",
                    "2": "Compatible values + concrete action.",
                    "3": "Very aligned value + specific and doable actions."
                },
                "style_tags_guidance": [
                    {"tag": "words", "signals": ["say", "tell", "affirm", "check-in", "compliment"]},
                    {"tag": "actions", "signals": ["follow through", "do it", "change", "show up"]},
                    {"tag": "service", "signals": ["help", "handle", "take care", "do a chore"]},
                    {"tag": "time", "signals": ["date", "walk", "together", "call", "hang out"]},
                    {"tag": "planner", "signals": ["schedule", "plan", "steps", "calendar"]},
                    {"tag": "spontaneous", "signals": ["surprise", "random", "impromptu"]}
                ],
                "conversion_rule": "Assign 1–2 tags from the ‘show it’ idea. Score 0–3 by compatibility + concreteness."
            }
        },

        # Affection & Appreciation
        {
            "question_id": "Q10",
            "category": "Affection & Appreciation",
            "type": "multiple_choice",
            "text": "When you’re having a rough day, the comfort that lands best is:",
            "options": {
                "A": "A hug / physical closeness.",
                "B": "Kind words and reassurance.",
                "C": "Help with something practical.",
                "D": "Uninterrupted time together (even quiet time)."
            },
            "scoring_map": {
                "A": {"alignment_score": 3, "style_tag": "touch"},
                "B": {"alignment_score": 3, "style_tag": "words"},
                "C": {"alignment_score": 3, "style_tag": "service"},
                "D": {"alignment_score": 3, "style_tag": "time"}
            }
        },
        {
            "question_id": "Q11",
            "category": "Affection & Appreciation",
            "type": "multiple_choice",
            "text": "What kind of compliment feels most “real” to you?",
            "options": {
                "A": "Specific praise about who I am (character, effort, values).",
                "B": "A sweet note/text I can reread.",
                "C": "A thoughtful gesture that proves you noticed.",
                "D": "A small gift or surprise that says ‘I was thinking of you.’"
            },
            "scoring_map": {
                "A": {"alignment_score": 3, "style_tag": "words"},
                "B": {"alignment_score": 3, "style_tag": "words"},
                "C": {"alignment_score": 3, "style_tag": "actions"},
                "D": {"alignment_score": 3, "style_tag": "gifts"}
            }
        },
        {
            "question_id": "Q12",
            "category": "Affection & Appreciation",
            "type": "short_answer",
            "text": "What’s one tiny thing your partner does that makes you feel loved (and you want more of)?",
            "rubric": {
                "alignment_scoring": {
                    "0": "Hard mismatch and tough to deliver.",
                    "1": "Different but low-effort and respectful.",
                    "2": "Compatible and specific.",
                    "3": "Easy sweet exchange loop."
                },
                "style_tags_guidance": [
                    {"tag": "touch", "signals": ["hug", "kiss", "cuddle", "hold hands", "massage"]},
                    {"tag": "words", "signals": ["say", "tell", "compliment", "reassure", "text"]},
                    {"tag": "service", "signals": ["help", "do", "handle", "take care", "fix"]},
                    {"tag": "time", "signals": ["together", "date", "hang", "call", "listen"]},
                    {"tag": "gifts", "signals": ["gift", "surprise", "treat", "little thing"]},
                    {"tag": "actions", "signals": ["follow through", "show up", "remember", "commit"]}
                ],
                "conversion_rule": "Assign 1–2 tags from the ‘tiny thing.’ Score 0–3 by compatibility + doability."
            }
        },

        # Adventure & Growth
        {
            "question_id": "Q13",
            "category": "Adventure & Growth",
            "type": "multiple_choice",
            "text": "A perfect ‘try something new’ day would be:",
            "options": {
                "A": "A planned outing with reservations and a timeline.",
                "B": "A spontaneous ‘let’s go’ adventure with no agenda.",
                "C": "A new skill together (recipe, class, game strategy).",
                "D": "A cozy challenge: puzzles, DIY, or a themed night in."
            },
            "scoring_map": {
                "A": {"alignment_score": 3, "style_tag": "planner"},
                "B": {"alignment_score": 3, "style_tag": "spontaneous"},
                "C": {"alignment_score": 3, "style_tag": "actions"},
                "D": {"alignment_score": 2, "style_tag": "time"}
            }
        },
        {
            "question_id": "Q14",
            "category": "Adventure & Growth",
            "type": "multiple_choice",
            "text": "When one of you wants to level up, the best partner energy is:",
            "options": {
                "A": "Cheerleading with words: hype + reminders.",
                "B": "Helping with practical support (prep, logistics).",
                "C": "Quiet solidarity: I’m beside you, no pressure.",
                "D": "Let’s make a plan and track progress together."
            },
            "scoring_map": {
                "A": {"alignment_score": 3, "style_tag": "words"},
                "B": {"alignment_score": 3, "style_tag": "service"},
                "C": {"alignment_score": 3, "style_tag": "gentle"},
                "D": {"alignment_score": 3, "style_tag": "planner"}
            }
        },
        {
            "question_id": "Q15",
            "category": "Adventure & Growth",
            "type": "short_answer",
            "text": "Pick one: something you want to learn together OR a place you’d love to explore. What’s the first tiny step?",
            "rubric": {
                "alignment_scoring": {"0": "No overlap.", "1": "Different goals, small steps.", "2": "Related goals.", "3": "Same goal + compatible steps."},
                "style_tags_guidance": [
                    {"tag": "planner", "signals": ["book", "schedule", "research", "calendar"]},
                    {"tag": "spontaneous", "signals": ["just go", "wing it", "see what happens"]},
                    {"tag": "time", "signals": ["together", "date", "set aside time"]},
                    {"tag": "service", "signals": ["I’ll handle", "I’ll prep", "setup"]},
                    {"tag": "words", "signals": ["encourage", "talk about", "share ideas"]},
                    {"tag": "actions", "signals": ["practice", "start", "build", "try"]}
                ],
                "conversion_rule": "Assign 1–2 tags from the ‘tiny step.’ Score 0–3 by overlap + realism."
            }
        },

        # Lifestyle & Logistics
        {
            "question_id": "Q16",
            "category": "Lifestyle & Logistics",
            "type": "multiple_choice",
            "text": "On a busy week, what keeps the relationship feeling steady?",
            "options": {
                "A": "A clear plan for the week (who does what, when we connect).",
                "B": "Little spontaneous check-ins and surprises.",
                "C": "Acts of support: lighten each other’s load.",
                "D": "A nightly “two good things” moment before sleep."
            },
            "scoring_map": {
                "A": {"alignment_score": 3, "style_tag": "planner"},
                "B": {"alignment_score": 2, "style_tag": "spontaneous"},
                "C": {"alignment_score": 3, "style_tag": "service"},
                "D": {"alignment_score": 3, "style_tag": "words"}
            }
        },
        {
            "question_id": "Q17",
            "category": "Lifestyle & Logistics",
            "type": "multiple_choice",
            "text": "If you’re coordinating plans, your ideal approach is:",
            "options": {
                "A": "Decide quickly and lock it in.",
                "B": "Share a few options and choose together.",
                "C": "Make a light plan but leave wiggle room.",
                "D": "Keep it open until the last minute and follow the mood."
            },
            "scoring_map": {
                "A": {"alignment_score": 3, "style_tag": "direct"},
                "B": {"alignment_score": 3, "style_tag": "gentle"},
                "C": {"alignment_score": 3, "style_tag": "planner"},
                "D": {"alignment_score": 2, "style_tag": "spontaneous"}
            }
        },
        {
            "question_id": "Q18",
            "category": "Lifestyle & Logistics",
            "type": "short_answer",
            "text": "What’s one small ‘life admin’ thing that, if handled smoothly, would make your week easier as a couple?",
            "rubric": {
                "alignment_scoring": {"0": "No compromise.", "1": "Workable.", "2": "Compatible.", "3": "Shared target + system."},
                "style_tags_guidance": [
                    {"tag": "service", "signals": ["do", "handle", "help", "take over", "share chores"]},
                    {"tag": "actions", "signals": ["follow through", "consistent", "finish"]},
                    {"tag": "planner", "signals": ["schedule", "list", "routine", "system", "calendar"]},
                    {"tag": "direct", "signals": ["clear", "ask", "decide", "confirm"]},
                    {"tag": "time", "signals": ["set aside", "quick sync", "weekly check-in"]}
                ],
                "conversion_rule": "Assign 1–2 tags. Score 0–3 by overlap + system-ness."
            }
        },
    ]
}


@dataclass
class AnswerEvidence:
    alignment_score: float
    tags_a: List[str]
    tags_b: List[str]


def score_mc(question: Dict[str, Any], a_choice: str, b_choice: str) -> AnswerEvidence:
    smap = question["scoring_map"]
    alignment = (smap[a_choice]["alignment_score"] + smap[b_choice]["alignment_score"]) / 2.0
    return AnswerEvidence(alignment_score=alignment,
                          tags_a=[smap[a_choice]["style_tag"]],
                          tags_b=[smap[b_choice]["style_tag"]])


def score_short(question: Dict[str, Any], a_text: str, b_text: str, rubric_score: int) -> AnswerEvidence:
    guidance = question["rubric"].get("style_tags_guidance", [])
    return AnswerEvidence(
        alignment_score=float(rubric_score),
        tags_a=detect_style_tags(a_text, guidance),
        tags_b=detect_style_tags(b_text, guidance)
    )


def compute_category_scores(evidence_by_qid: Dict[str, AnswerEvidence], questions: List[Dict[str, Any]]) -> Dict[str, int]:
    raw = {c: 0.0 for c in CATEGORIES}
    for q in questions:
        raw[q["category"]] += evidence_by_qid[q["question_id"]].alignment_score
    return {c: round_int((raw[c] / 9.0) * 100.0) for c in CATEGORIES}


def top_n_items(d: Dict[str, int], n: int, reverse=True) -> List[Tuple[str, int]]:
    return sorted(d.items(), key=lambda x: x[1], reverse=reverse)[:n]


def count_tags(evidence_list: List[List[str]]) -> Dict[str, int]:
    counts = {t: 0 for t in STYLE_TAGS}
    for tags in evidence_list:
        for t in tags:
            if t in counts:
                counts[t] += 1
    return counts


def compute_love_language_guess(tag_counts: Dict[str, int]) -> List[str]:
    ranked = sorted(tag_counts.items(), key=lambda x: (-x[1], x[0]))
    top = [t for t, c in ranked if c > 0][:2]
    if len(top) < 2:
        for t in STYLE_TAGS:
            if t not in top:
                top.append(t)
            if len(top) == 2:
                break
    return top[:2]


def build_date_ideas(strengths: List[str], growth: List[str]) -> List[Dict[str, Any]]:
    pool = [
        ("Two-Person Trivia Night", "Make 20 questions about your shared world and keep score with dramatic announcer voices.", "$", True),
        ("Cook-Off: Same Ingredients Edition", "Pick 5 pantry items and each make a mini-dish. Winner gets a forehead kiss.", "$$", True),
        ("Playlist Time Machine", "Swap 5 songs that explain you, then tell the story behind each one.", "$", True),
        ("Puzzle + Cozy Commentary", "Do a puzzle and narrate your lives like a documentary.", "$", True),
        ("The ‘New Spot’ Walk", "Walk somewhere new and each point out 3 tiny things you love.", "$", False),
        ("Bookstore / Library Date", "Pick one item for your partner and write a tiny note inside a bookmark.", "$", False),
        ("Dessert Tour", "Split two desserts at two places. Yes, this is science.", "$$", False),
        ("Photo Scavenger Hunt", "Find 10 small themes (heart shape, best window, cutest dog) and take pics.", "$", False),
    ]
    s1 = strengths[0] if strengths else "your natural chemistry"
    g1 = growth[0] if growth else "your next sweet skill-up"
    out = []
    for title, why, cost, indoors in pool:
        out.append({
            "title": title,
            "why_it_matches": f"{why} This leans into {s1} and gives a tiny, low-pressure moment to practice {g1}.",
            "cost": cost,
            "indoors": indoors
        })
    return out


def strength_card(cat: str) -> Dict[str, str]:
    titles = {
        "Communication & Conflict": ("Your Repair Game Is Strong",
                                    "You tend to find your way back to each other—quickly and kindly.",
                                    "Do a 10-minute reset ritual: ‘meant vs heard,’ then one tiny next step."),
        "Quality Time & Rituals": ("You Make ‘Us Time’ Happen",
                                  "You value reconnecting in ways that feel real and consistent.",
                                  "Pick one micro-ritual for a week: 10 minutes, no phones."),
        "Values & Future": ("Same Team Energy",
                            "You’re building toward similar ‘what matters’ goals.",
                            "Write a ‘one-year postcard’: 3 bullets future-you thanks you for."),
        "Affection & Appreciation": ("You Speak Love Fluently",
                                     "You’re good at making each other feel seen in your own styles.",
                                     "Do a tiny praise swap: one specific compliment + one appreciation."),
        "Adventure & Growth": ("Built-In Co-Op Mode",
                               "You’re open to new experiences and cheering each other on.",
                               "Try one mini-new thing this week (15 minutes)."),
        "Lifestyle & Logistics": ("Life Admin, But Make It Cute",
                                  "You’re building teamwork that keeps real life from eating romance.",
                                  "Do a 7-minute weekly sync: plans, help, fun."),
    }
    t, w, m = titles.get(cat, ("A Sweet Strength", "You have something good going.", "Try one tiny habit this week."))
    return {"title": t, "why_it_fits": w, "micro_challenge": m}


def growth_card(cat: str) -> Dict[str, str]:
    titles = {
        "Communication & Conflict": ("Different Conflict Styles, Same Goal",
                                    "You may reset differently—this is a translation moment, not a problem.",
                                    "Try ‘now or later?’ + a 20-minute timebox + a warm ending."),
        "Quality Time & Rituals": ("Time Together Needs a Tiny Shape",
                                  "Without a little structure, connection can feel uneven.",
                                  "Schedule one micro-date (30–60 min) with a silly name."),
        "Values & Future": ("Same Love, Different Priorities",
                            "You might be emphasizing different north stars right now.",
                            "Trade one 10-minute value-action each like Valentine coupons."),
        "Affection & Appreciation": ("Love Signals Might Be Crossing Mid-Air",
                                     "You may give love one way and receive it another—normal and fixable.",
                                     "Ask for one tiny thing (under 2 minutes) and do it 3 times this week."),
        "Adventure & Growth": ("Pace Differences (Not Passion Differences)",
                               "Planner vs spark can be a great combo with a little coordination.",
                               "Do a ‘plan + surprise’ date: first half planned, second half surprise."),
        "Lifestyle & Logistics": ("The Calendar Is Trying It",
                                  "Logistics can feel unromantic—until teamwork makes everything lighter.",
                                  "Do a 10-minute load-share chat and each own one task for 7 days."),
    }
    t, r, a = titles.get(cat, ("A Gentle Growth Spot", "A normal difference you can grow through.", "Try one small experiment this week."))
    return {"title": t, "gentle_reframe": r, "try_this_this_week": a}


def build_report_json(name_a: str, name_b: str, stage: str, vibe: str,
                      category_scores: Dict[str, int], overall: int,
                      tags_a_counts: Dict[str, int], tags_b_counts: Dict[str, int]) -> Dict[str, Any]:
    strengths = [c for c, _ in top_n_items(category_scores, 3, True)]
    growth = [c for c, _ in top_n_items(category_scores, 2, False)]

    a_top2 = compute_love_language_guess(tags_a_counts)
    b_top2 = compute_love_language_guess(tags_b_counts)

    tone = vibe_tone(vibe)

    return {
        "couple": {"a": name_a, "b": name_b, "stage": stage, "vibe": vibe},
        "scores": {
            "overall": overall,
            "by_category": [{"category": c, "score": category_scores.get(c, 0)} for c in CATEGORIES]
        },
        "highlights": {
            "shared_strengths": [strength_card(c) for c in strengths],
            "growth_spots": [growth_card(c) for c in growth]
        },
        "love_language_guess": {
            "a": {"top_2": a_top2, "evidence": f"Most frequent tags: {a_top2[0]} + {a_top2[1]}."},
            "b": {"top_2": b_top2, "evidence": f"Most frequent tags: {b_top2[0]} + {b_top2[1]}."}
        },
        "date_ideas": build_date_ideas(strengths, growth),
        "conversation_starters": [
            "What’s one tiny moment recently that made you feel really ‘with me’?",
            "If our relationship had a theme song this month, what would the chorus be about?",
            "What’s a small habit we do that we should never retire?",
            "When you’re stressed, what kind of support feels easiest to receive—words, time, help, or space?",
            "What’s one ‘future us’ thing you’d love to be true by this time next year?"
        ],
        "chart_data": {"radar_labels": CATEGORIES, "radar_values": [category_scores.get(c, 0) for c in CATEGORIES]},
        "closing_note": (
            f"This report is a snapshot, not a verdict {tone['sparkle']}. "
            f"Keep the parts that feel true, laugh at the parts that feel slightly off, and use it as a reason to be extra kind to each other. "
            f"{tone['signoff']}"
        )
    }


def build_report_markdown(report: Dict[str, Any]) -> str:
    a = report["couple"]["a"]
    b = report["couple"]["b"]
    stage = report["couple"]["stage"]
    vibe = report["couple"]["vibe"]
    overall = report["scores"]["overall"]
    by_cat = {x["category"]: x["score"] for x in report["scores"]["by_category"]}

    strengths = report["highlights"]["shared_strengths"]
    growth = report["highlights"]["growth_spots"]

    summary = (
        f"{a} and {b} are showing strong momentum in **{strengths[0]['title']}** and **{strengths[1]['title']}**. "
        f"Your sweetest ‘next level’ is **{growth[0]['title']}**—not because anything is wrong, but because it’ll make the good stuff feel even easier."
    )

    table_rows = "\n".join([f"| {c} | {by_cat.get(c,0)}/100 |" for c in CATEGORIES])

    date_lines = []
    for i, d in enumerate(report["date_ideas"], start=1):
        date_lines.append(
            f"{i}. **{d['title']}** — {d['why_it_matches']} *(Cost: {d['cost']}, Indoors: {str(d['indoors']).lower()})*"
        )

    strength_md = []
    for i, s in enumerate(strengths, start=1):
        strength_md.append(
            f"### {i}) {s['title']}\n"
            f"**Why it fits:** {s['why_it_fits']}\n\n"
            f"**Micro-challenge:** {s['micro_challenge']}\n"
        )

    growth_md = []
    for i, g in enumerate(growth, start=1):
        growth_md.append(
            f"### {i}) {g['title']}\n"
            f"**Gentle reframe:** {g['gentle_reframe']}\n\n"
            f"**Try this this week:** {g['try_this_this_week']}\n"
        )

    ll_a = report["love_language_guess"]["a"]["top_2"]
    ll_b = report["love_language_guess"]["b"]["top_2"]
    ev_a = report["love_language_guess"]["a"]["evidence"]
    ev_b = report["love_language_guess"]["b"]["evidence"]

    starters = "\n".join([f"- {s}" for s in report["conversation_starters"]])

    return f"""# 💘 {a} + {b} — Valentine’s Compatibility Report

**Relationship stage:** {stage}  
**Vibe:** {vibe}

---

## Title page

### The “Us” File
A sweet little snapshot of what’s working, what’s growing, and what you two are building—together.

**Date:** {date.today().isoformat()}

---

## Overall compatibility

# **{overall}/100**

{summary}

---

## Category scores

| Category | Score |
|---|---:|
{table_rows}

---

## Shared strengths (your greatest hits)

{chr(10).join(strength_md)}

---

## Sweet spots to grow (aka: future glow-ups)

{chr(10).join(growth_md)}

---

## Love-language guess (playful hypothesis)

*Disclaimer: This is a friendly “based on the vibes” guess from your style tags—not a fact, not a label, and definitely not a personality tax.*

**{a} — Top 2:** {ll_a[0]}, {ll_a[1]}  
**Evidence:** {ev_a}

**{b} — Top 2:** {ll_b[0]}, {ll_b[1]}  
**Evidence:** {ev_b}

---

## 8 date ideas that fit your vibe

{chr(10).join(date_lines)}

---

## Conversation starters (cute, not scary)

{starters}

---

## Closing note

{report["closing_note"]}
"""


st.set_page_config(page_title="Valentine’s Couple Quiz", page_icon="💘", layout="wide")

st.title("💘 Valentine’s Day Couple Quiz + Compatibility Report")
st.caption("Warm, witty, wholesome. No shaming. Just insight, sparkles, and teamwork.")

with st.expander("How to take the quiz"):
    st.write(QUIZ["meta"]["instructions_for_couple"])

c1, c2 = st.columns(2)
with c1:
    name_a = st.text_input("Partner A name", value="[NAME_A]")
with c2:
    name_b = st.text_input("Partner B name", value="[NAME_B]")

c3, c4, c5 = st.columns(3)
with c3:
    stage = st.selectbox("Relationship stage", STAGES, index=0)
with c4:
    vibe = st.selectbox("Preferred vibe", VIBES, index=1)
with c5:
    _time_choice = st.selectbox("Time to complete", TIME_CHOICES, index=1)

notes = st.text_area("Optional context notes (inside jokes, shared interests, etc.)", value="none")

st.divider()
st.subheader("📝 Quiz")

evidence_by_qid: Dict[str, AnswerEvidence] = {}
all_tags_a: List[List[str]] = []
all_tags_b: List[List[str]] = []

for q in QUIZ["questions"]:
    qid = q["question_id"]
    cat = q["category"]
    st.markdown(f"### {qid} — {cat}")
    st.write(q["text"])

    if q["type"] == "multiple_choice":
        labels = [f"{k}. {v}" for k, v in q["options"].items()]
        left, right = st.columns(2)
        with left:
            a_pick = st.radio(f"{name_a} chooses:", labels, key=f"{qid}_A").split(".")[0]
        with right:
            b_pick = st.radio(f"{name_b} chooses:", labels, key=f"{qid}_B").split(".")[0]
        ev = score_mc(q, a_pick, b_pick)
    else:
        left, right = st.columns(2)
        with left:
            a_text = st.text_area(f"{name_a} answer:", key=f"{qid}_A_text")
        with right:
            b_text = st.text_area(f"{name_b} answer:", key=f"{qid}_B_text")
        st.caption("Rubric scoring (0–3): pick a score together based on how compatible the two answers are.")
        rubric_score = st.slider(f"{qid} alignment score", 0, 3, 2, key=f"{qid}_rubric")
        ev = score_short(q, a_text, b_text, rubric_score)

    evidence_by_qid[qid] = ev
    all_tags_a.append(ev.tags_a)
    all_tags_b.append(ev.tags_b)
    st.divider()

if st.button("💌 Generate compatibility report", type="primary"):
    category_scores = compute_category_scores(evidence_by_qid, QUIZ["questions"])
    overall = round_int(mean(category_scores.values()))
    tags_a_counts = count_tags(all_tags_a)
    tags_b_counts = count_tags(all_tags_b)

    report = build_report_json(name_a, name_b, stage, vibe, category_scores, overall, tags_a_counts, tags_b_counts)
    report_json_str = json.dumps(report, ensure_ascii=False, indent=2)
    report_md_str = build_report_markdown(report)

    st.success("Report generated! 🎉")
    st.metric("Overall compatibility", f"{overall}/100")
    st.json(report, expanded=False)

    st.subheader("📄 Download")
    d1, d2, d3 = st.columns(3)
    with d1:
        st.download_button("Download report JSON", report_json_str.encode("utf-8"), "report.json", "application/json")
    with d2:
        st.download_button("Download report Markdown", report_md_str.encode("utf-8"), "report.md", "text/markdown")
    with d3:
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("report.json", report_json_str)
            z.writestr("report.md", report_md_str)
        st.download_button("Download both as ZIP", buf.getvalue(), "valentines_report_bundle.zip", "application/zip")

    st.subheader("🖨️ Preview (Markdown)")
    st.markdown(report_md_str)
