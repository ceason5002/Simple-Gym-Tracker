"""Research behind the suggestions.

Each study entry was checked against its abstract or PubMed record. Wording stays close to what the
study measured (mostly small trials in untrained people), so the app never overstates a finding.
"""
from . import drafts

STUDIES = {
    "volume": {
        "cite": "Schoenfeld, Ogborn & Krieger, 2017 · Journal of Sports Sciences",
        "kind": "Meta-analysis of 15 studies",
        "finding": "More weekly sets per muscle produced more muscle growth in a graded, dose-response way. "
                   "Groups doing roughly 10 or more sets per muscle per week tended to grow the most.",
        "url": "https://core.ac.uk/download/200371264.pdf",
    },
    "frequency": {
        "cite": "Schoenfeld, Ogborn & Krieger, 2016 · Sports Medicine",
        "kind": "Meta-analysis of 10 studies",
        "finding": "Training each muscle at least twice a week produced more growth than once a week "
                   "(effect size 0.49 vs 0.30). Higher-frequency groups often also did more total sets.",
        "url": "https://doi.org/10.1007/s40279-016-0543-8",
    },
    "incline_press": {
        "cite": "J Electromyogr Kinesiol, 2022",
        "kind": "Training study, 13 men, ultrasound",
        "finding": "The 45° incline bench press grew the upper (clavicular) chest more, while the flat bench press "
                   "grew the mid and lower (sternocostal) chest more.",
        "url": "https://pubmed.ncbi.nlm.nih.gov/36334406/",
    },
    "pushup": {
        "cite": "Kikuchi & Nakazato, 2017 · J Exerc Sci Fit",
        "kind": "8-week trial, 18 untrained men",
        "finding": "Push-ups and bench press at a similar load grew chest and triceps thickness similarly.",
        "url": "https://pubmed.ncbi.nlm.nih.gov/29541130/",
    },
    "overhead_triceps": {
        "cite": "Maeo et al., 2023 · Eur J Sport Sci",
        "kind": "12-week trial, 21 adults, MRI",
        "finding": "Triceps extensions with the arm overhead grew the whole triceps about 1.4x more than the same "
                   "exercise with the arm at the side (+19.9% vs +13.9%), mostly from the long head.",
        "url": "https://pubmed.ncbi.nlm.nih.gov/35819335/",
    },
    "seated_leg_curl": {
        "cite": "Maeo et al., 2021 · Med Sci Sports Exerc",
        "kind": "12-week trial, 20 adults, MRI",
        "finding": "Seated leg curls (hips bent) grew the hamstrings more than lying leg curls: about +14% vs +9% "
                   "in whole-hamstring volume.",
        "url": "https://pubmed.ncbi.nlm.nih.gov/33009197/",
    },
    "hip_thrust_squat": {
        "cite": "Plotkin et al., 2023 · Frontiers in Physiology",
        "kind": "9-week trial, 34 untrained adults, MRI",
        "finding": "Hip thrusts and back squats grew the glutes similarly. Squats also grew the quads more.",
        "url": "https://pubmed.ncbi.nlm.nih.gov/37877099/",
    },
    "one_rep_max": {
        "cite": "Reynolds, Gordon & Robergs, 2006 · J Strength Cond Res",
        "kind": "70 adults tested at 1, 5, 10 and 20 reps on chest press and leg press",
        "finding": "One-rep max could be estimated from longer sets, most accurately from 5 reps. The authors advise using "
                   "no more than 10 reps, and list the Epley formula for sets of 10 or fewer.",
        "url": "https://www.unm.edu/~rrobergs/478RMStrengthPrediction.pdf",
    },
    "long_length_quads": {
        "cite": "Pedrosa et al., 2022 · Eur J Sport Sci",
        "kind": "Leg extension trial in untrained women",
        "finding": "Leg extensions focused on the knee-bent (stretched) half of the movement produced favourable quad "
                   "growth, especially near the knee.",
        "url": "https://examine.com/research-feed/study/1Y43rd/",
    },
}

# Checked against their PubMed records on 2026-12-29. Used by education.py; not on the live site until approved (drafts.py).
DRAFT_STUDIES = {
    "weight_loss_rate": {
        "cite": "Garthe et al., 2011 · Int J Sport Nutr Exerc Metab",
        "kind": "Randomized trial, 24 athletes, 5 to 9 weeks on average",
        "finding": "Athletes who lifted while aiming to lose 0.7% of body weight a week gained lean mass (+2.1%). Those aiming for "
                   "1.4% did not (-0.2%).",
        "url": "https://pubmed.ncbi.nlm.nih.gov/21558571/",
    },
    "protein_deficit": {
        "cite": "Longland et al., 2016 · Am J Clin Nutr",
        "kind": "4-week randomized trial, 40 young men",
        "finding": "On about 40% fewer calories than needed, with training 6 days a week, 2.4 g/kg of protein a day led to more lean mass (+1.2 kg vs "
                   "+0.1 kg) and more fat loss (-4.8 kg vs -3.5 kg) than 1.2 g/kg.",
        "url": "https://pubmed.ncbi.nlm.nih.gov/26817506/",
    },
    "off_season": {
        "cite": "Iraki et al., 2019 · Sports",
        "kind": "Narrative review for natural bodybuilders",
        "finding": "Recommends eating about 10 to 20% above maintenance, gaining about 0.25 to 0.5% of body weight a week (less if "
                   "advanced), and 1.6 to 2.2 g/kg of protein a day.",
        "url": "https://pubmed.ncbi.nlm.nih.gov/31247944/",
    },
    "surplus_size": {
        "cite": "Helms et al., 2023 · Sports Medicine - Open",
        "kind": "8-week randomized trial, 17 trained lifters finished",
        "finding": "Faster weight gain mainly added fat rather than strength or muscle. The largest surplus did raise bench press "
                   "more, and the biceps may have benefited slightly.",
        "url": "https://pubmed.ncbi.nlm.nih.gov/37914977/",
    },
    "protein_gain": {
        "cite": "Morton et al., 2018 · Br J Sports Med",
        "kind": "Meta-analysis of 49 trials, 1,863 adults",
        "finding": "Extra protein increased muscle and strength gains from lifting, with no further muscle gain beyond a total of "
                   "about 1.6 g/kg a day.",
        "url": "https://pubmed.ncbi.nlm.nih.gov/28698222/",
    },
    "load": {
        "cite": "Schoenfeld et al., 2017 · J Strength Cond Res",
        "kind": "Meta-analysis of 21 studies, all sets taken to failure",
        "finding": "Loads above 60% of one-rep max raised one-rep max more than lighter loads. Muscle growth was similar.",
        "url": "https://pubmed.ncbi.nlm.nih.gov/28834797/",
    },
    "rest": {
        "cite": "Schoenfeld et al., 2016 · J Strength Cond Res",
        "kind": "8-week trial, 21 trained young men",
        "finding": "Resting 3 minutes between sets raised squat and bench press one-rep max more than resting 1 minute, and grew the "
                   "front of the thigh more.",
        "url": "https://pubmed.ncbi.nlm.nih.gov/26605807/",
    },
    "split_vs_full": {
        "cite": "Ramos-Campo et al., 2024 · J Strength Cond Res",
        "kind": "Meta-analysis of 14 studies, 392 adults",
        "finding": "Split and full-body routines gave similar strength and muscle gains when total volume was the same, so the "
                   "choice can come down to preference.",
        "url": "https://pubmed.ncbi.nlm.nih.gov/38595233/",
    },
    "minimal_dose": {
        "cite": "Spiering et al., 2021 · J Strength Cond Res",
        "kind": "Narrative review",
        "finding": "Younger people kept strength and muscle size for up to 32 weeks on as little as 1 session a week and 1 set per "
                   "exercise, as long as the weight stayed heavy. Older people may need up to 2 sessions and 2 to 3 sets.",
        "url": "https://pubmed.ncbi.nlm.nih.gov/33629972/",
    },
    "maintenance_dose": {
        "cite": "Bickel et al., 2011 · Med Sci Sports Exerc",
        "kind": "Randomized trial, 70 adults, 16 weeks of training then 32 weeks of less or none",
        "finding": "Cutting training to a third or a ninth kept the muscle growth of adults aged 20 to 35, but not of adults aged "
                   "60 to 75. Strength was largely kept in both groups.",
        "url": "https://pubmed.ncbi.nlm.nih.gov/21131862/",
    },
    "who_activity": {
        "cite": "Bull et al., 2020 · Br J Sports Med",
        "kind": "World Health Organization guidelines",
        "finding": "Adults should do 150 to 300 minutes of moderate activity a week, or 75 to 150 minutes of vigorous activity, "
                   "and regular muscle-strengthening activity.",
        "url": "https://pubmed.ncbi.nlm.nih.gov/33239350/",
    },
}
if drafts.shown("education"):
    STUDIES.update(DRAFT_STUDIES)

# exercise id -> (study key, how it applies to this exercise)
EXERCISE_EVIDENCE = {
    "incline_bench": ("incline_press", "Best pick here for the upper chest."),
    "incline_db_press": ("incline_press", "Incline pressing targets the upper chest."),
    "bench_press": ("incline_press", "Flat pressing targets the mid and lower chest. Pair with an incline press."),
    "db_bench": ("incline_press", "Flat pressing targets the mid and lower chest. Pair with an incline press."),
    "pushup": ("pushup", "A solid bench press alternative when you have no equipment."),
    "overhead_ext": ("overhead_triceps", "Arm overhead stretches the long head, which grew more."),
    "tricep_pushdown": ("overhead_triceps", "Pushdowns work, but add an overhead extension for more growth."),
    "skull_crusher": ("overhead_triceps", "Letting the bar travel behind your head adds more stretch."),
    "leg_curl": ("seated_leg_curl", "Choose the seated machine over the lying one if your gym has both."),
    "hip_thrust": ("hip_thrust_squat", "Equal to squats for glute growth, with less load on the knees and back."),
    "squat": ("hip_thrust_squat", "Grows glutes as well as hip thrusts do, and your quads too."),
    "leg_extension": ("long_length_quads", "Control the bottom half of each rep, where the quads are stretched."),
}

WEEKLY_SET_TARGET = 10      # from the volume meta-analysis above
WEEKLY_FREQ_TARGET = 2      # from the frequency meta-analysis above


def for_exercise(ex_id):
    pair = EXERCISE_EVIDENCE.get(ex_id)
    if not pair:
        return None
    key, how = pair
    return {**STUDIES[key], "key": key, "how": how}
