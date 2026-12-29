"""Training and eating basics by goal. Every point names the study in evidence.py that it comes from.

Wording must stay no stronger than the study's own finding (see the workout-library-and-evidence playbook).
"""
from . import evidence

GOALS = [
    {"id": "lose", "name": "Losing weight", "intro": "Lose fat while keeping the muscle and strength you have.", "points": [
        ("Lose slowly", "In trained athletes who kept lifting, aiming for about 0.7% of body weight a week led to more lean mass than "
         "aiming for 1.4%. For a 180 lb person, 0.7% is about 1.3 lb a week.", "weight_loss_rate"),
        ("Eat more protein", "In young men on a hard diet with hard training, 2.4 g of protein per kg of body weight a day (about 1.1 g per lb) "
         "beat 1.2 g per kg for lean mass and fat loss.", "protein_deficit"),
        ("Keep lifting", "Lift weights while you lose weight. In both of the studies above, people trained hard the whole time, so "
         "the results don't tell you what happens without training.", "weight_loss_rate"),
    ]},
    {"id": "bulk", "name": "Bulking", "intro": "Gain muscle without adding more fat than you need to.", "points": [
        ("Use a small surplus", "A review for natural bodybuilders suggests eating about 10 to 20% above maintenance and gaining about "
         "0.25 to 0.5% of body weight a week if you are a beginner or intermediate.", "off_season"),
        ("Faster isn't clearly better", "In a small 8-week study, gaining weight faster mainly added fat rather than muscle or strength.", "surplus_size"),
        ("Get enough protein", "Across 49 trials, extra protein stopped adding muscle beyond about 1.6 g per kg of body weight a day "
         "(about 0.7 g per lb).", "protein_gain"),
        ("Do enough sets", "More weekly sets per muscle went with more growth. Roughly 10 or more is a reasonable target.", "volume"),
    ]},
    {"id": "strength", "name": "Strength", "intro": "Lift more weight on the lifts you care about.", "points": [
        ("Lift heavy", "Heavier training raised one-rep max more than lighter training, even though muscle growth was similar.", "load"),
        ("Rest longer between sets", "Trained men who rested 3 minutes gained more squat and bench strength than those who rested 1 minute.", "rest"),
        ("Pick a split you'll stick to", "With the same total sets, split and full-body routines built similar strength.", "split_vs_full"),
    ]},
    {"id": "maintain", "name": "Maintenance", "intro": "Keep what you've built when life gets busy.", "points": [
        ("You can do less, but keep it heavy", "A review found that younger people can keep strength and muscle for up to 32 weeks on as little as one "
         "session a week and one set per exercise, if the weight stays as heavy.", "minimal_dose"),
        ("Older adults may need more", "Adults aged 60 to 75 did not hold on to their muscle growth on a third of their earlier training. "
         "Adults aged 20 to 35 did.", "maintenance_dose"),
        ("Stay active overall", "The World Health Organization advises adults to get 150 to 300 minutes of moderate activity a week, plus regular "
         "muscle-strengthening work.", "who_activity"),
    ]},
]


def pages():
    studies = {**evidence.DRAFT_STUDIES, **evidence.STUDIES}
    return [{**g, "points": [{"title": t, "text": text, "study": studies[key]} for t, text, key in g["points"]]} for g in GOALS]
