"""Sample days of eating, with portions sized to the user's own calorie and macro targets.

FOODS are USDA FoodData Central (SR Legacy) values per 100 g, looked up by the id given. Check there before editing.
"""
import copy

from . import nutrition

USDA_URL = "https://fdc.nal.usda.gov/food-details/{}/nutrients"

# key: (name, USDA id, calories, protein, carbs, fat) per 100 g
FOODS = {
    "chicken": ("Chicken breast, roasted", 171477, 165, 31.0, 0.0, 3.57),
    "salmon": ("Salmon, cooked", 175168, 206, 22.1, 0.0, 12.4),
    "cod": ("Cod, cooked", 171956, 105, 22.8, 0.0, 0.86),
    "turkey": ("Turkey breast, roasted", 171496, 147, 30.1, 0.0, 2.08),
    "beef": ("Ground beef, 95% lean, cooked", 171791, 174, 26.3, 0.0, 6.8),
    "cottage_cheese": ("Cottage cheese, 2%", 172182, 81, 10.4, 4.76, 2.27),
    "yogurt": ("Greek yogurt, plain nonfat", 170894, 59, 10.2, 3.6, 0.39),
    "tofu": ("Tofu, firm", 172475, 144, 17.3, 2.78, 8.72),
    "tempeh": ("Tempeh", 174272, 192, 20.3, 7.64, 10.8),
    "edamame": ("Edamame, cooked", 168411, 121, 11.9, 8.91, 5.2),
    "milk": ("Milk, 2%", 171267, 50, 3.3, 4.8, 1.98),
    "lentils": ("Lentils, cooked", 172421, 116, 9.02, 20.1, 0.38),
    "black_beans": ("Black beans, cooked", 173735, 132, 8.86, 23.7, 0.54),
    "oats": ("Oats, dry", 173904, 379, 13.2, 67.7, 6.52),
    "brown_rice": ("Brown rice, cooked", 169704, 123, 2.74, 25.6, 0.97),
    "pasta": ("Pasta, cooked", 169737, 158, 5.8, 30.9, 0.93),
    "potato": ("Potato, baked with skin", 170093, 93, 2.5, 21.2, 0.13),
    "quinoa": ("Quinoa, cooked", 168917, 120, 4.4, 21.3, 1.92),
    "bread": ("Whole-wheat bread", 172688, 252, 12.4, 42.7, 3.5),
    "banana": ("Banana", 173944, 89, 1.09, 22.8, 0.33),
    "orange": ("Orange", 169097, 47, 0.94, 11.8, 0.12),
    "apple": ("Apple", 171688, 52, 0.26, 13.8, 0.17),
    "blueberries": ("Blueberries", 171711, 57, 0.74, 14.5, 0.33),
    "broccoli": ("Broccoli, cooked", 169967, 35, 2.38, 7.18, 0.41),
    "spinach": ("Spinach, raw", 168462, 23, 2.86, 3.63, 0.39),
    "carrots": ("Carrots, raw", 170393, 41, 0.93, 9.58, 0.24),
    "tomato": ("Tomato, raw", 170457, 18, 0.88, 3.89, 0.2),
    "almonds": ("Almonds", 170567, 579, 21.2, 21.6, 49.9),
    "peanut_butter": ("Peanut butter", 172470, 598, 22.2, 22.3, 51.4),
    "avocado": ("Avocado", 171705, 160, 2.0, 8.53, 14.7),
    "olive_oil": ("Olive oil", 171413, 884, 0.0, 0.0, 100),
}

# The most of each food in one meal, so a big target adds to several foods instead of one giant portion
MAX_GRAMS = {
    "chicken": 200, "salmon": 180, "cod": 220, "turkey": 180, "beef": 180, "yogurt": 250, "cottage_cheese": 200, "tofu": 200,
    "tempeh": 150, "edamame": 150, "lentils": 250, "black_beans": 200, "oats": 100, "brown_rice": 300, "pasta": 300,
    "potato": 300, "quinoa": 250, "bread": 100, "almonds": 40, "peanut_butter": 35, "avocado": 100, "olive_oil": 15,
}

# (food, starting grams, lever). Portions on lever "p", "c" or "f" grow and shrink to hit protein, carbs or fat;
# "" stays as written.
MENUS = {
    "lose": [
        ("Breakfast", [("yogurt", 180, "p"), ("oats", 40, "c"), ("blueberries", 100, ""), ("almonds", 12, "f")]),
        ("Lunch", [("chicken", 120, "p"), ("black_beans", 90, "c"), ("spinach", 80, ""), ("tomato", 100, ""), ("olive_oil", 7, "f")]),
        ("Dinner", [("cod", 140, "p"), ("potato", 170, "c"), ("broccoli", 180, ""), ("olive_oil", 7, "f")]),
        ("Snack", [("cottage_cheese", 100, "p"), ("apple", 150, "")]),
    ],
    "maintain": [
        ("Breakfast", [("oats", 55, "c"), ("yogurt", 150, "p"), ("banana", 110, ""), ("peanut_butter", 12, "f")]),
        ("Lunch", [("turkey", 100, "p"), ("quinoa", 150, "c"), ("tomato", 100, ""), ("avocado", 50, "f"), ("orange", 140, "")]),
        ("Dinner", [("salmon", 120, ""), ("brown_rice", 160, "c"), ("broccoli", 120, "")]),
        ("Snack", [("cottage_cheese", 100, "p"), ("bread", 50, "c"), ("blueberries", 80, ""), ("almonds", 10, "f")]),
    ],
    "gain": [
        ("Breakfast", [("oats", 70, "c"), ("milk", 250, ""), ("banana", 120, ""), ("peanut_butter", 16, "f")]),
        ("Lunch", [("chicken", 110, "p"), ("pasta", 200, "c"), ("tomato", 150, ""), ("olive_oil", 8, "f")]),
        ("Snack", [("yogurt", 150, "p"), ("bread", 60, "c"), ("blueberries", 80, ""), ("almonds", 14, "f")]),
        ("Dinner", [("beef", 110, "p"), ("potato", 200, "c"), ("black_beans", 100, "c"), ("broccoli", 120, ""), ("olive_oil", 6, "f")]),
        ("Evening snack", [("cottage_cheese", 100, "p"), ("orange", 140, "")]),
    ],
    "vegetarian": [
        ("Breakfast", [("yogurt", 160, "p"), ("oats", 50, "c"), ("blueberries", 80, ""), ("almonds", 12, "f")]),
        ("Lunch", [("tofu", 110, "p"), ("edamame", 70, "p"), ("brown_rice", 140, "c"), ("broccoli", 120, ""), ("olive_oil", 4, "f")]),
        ("Snack", [("cottage_cheese", 120, "p"), ("bread", 40, "c"), ("apple", 150, ""), ("peanut_butter", 8, "f")]),
        ("Dinner", [("tempeh", 60, "p"), ("lentils", 110, "c"), ("potato", 120, "c"), ("spinach", 80, ""), ("tomato", 100, ""), ("olive_oil", 4, "f")]),
    ],
}
STYLES = {"mixed": "Mixed", "vegetarian": "Vegetarian"}
MACROS = ("calories", "protein", "carbs", "fat")
CLOSE = (0.05, 0.1, 0.2, 0.2)      # how far off each may be; carbs and fat can trade places if calories and protein hold


def targets_for(profile, goal):
    """The user's own targets for their goal, or what they would be for another goal (typed-in numbers don't carry over)."""
    p = copy.copy(profile)                 # never saved
    if goal != p.goal:
        p.goal = goal
        p.calorie_override = p.protein_override = p.carbs_override = p.fat_override = None
    t = nutrition.compute_targets(p)
    if not t.complete and not p.calorie_override:       # no stats yet: show the usual example adjusted for the goal
        t.calories += nutrition.GOAL_CALORIE_DELTA[goal]
        t.fat = p.fat_override or round(t.calories * nutrition.FAT_SHARE / 9)
        t.carbs = p.carbs_override or max(0, round((t.calories - t.protein * 4 - t.fat * 9) / 4))
    return t


def _amounts(food, grams):
    return [v * grams / 100 for v in FOODS[food][2:]]


def _totals(rows):
    return [sum(col) for col in zip(*(_amounts(f, g) for f, g in rows))]


def _sized(items, scale, room):
    """Portions in whole steps. No food passes its maximum, which grows a little (`room`) for big calorie targets."""
    rows = []
    for food, grams, lever in items:
        step = 1 if food in ("olive_oil", "almonds", "peanut_butter") else 5
        if lever:
            grams = min(grams * scale[lever], MAX_GRAMS[food] * room)
        rows.append((food, max(step, int(grams / step + 0.5) * step)))
    return rows


def _fit(items, targets):
    """Grow or shrink the protein, carb and fat foods in turn until each total is as near its target as it can get.
    Calories go last because they matter most: carbs give way first, then fat, then protein."""
    scale, room = dict.fromkeys("pcf", 1.0), min(1.4, max(1, targets.calories / 2500))
    calories = max(targets.calories, nutrition.MIN_CALORIES)

    def tune(lever, macro, wanted):
        low, high = 0.25, 8.0              # more food always means more of every macro, so halving the gap works
        for _ in range(16):
            scale[lever] = (low + high) / 2
            if _totals(_sized(items, scale, room))[macro] < wanted:
                low = scale[lever]
            else:
                high = scale[lever]
        scale[lever] = high

    for _ in range(8):
        tune("p", 1, targets.protein)
        tune("c", 2, targets.carbs)
        tune("f", 3, targets.fat)
    for lever in "cfp":
        if abs(_totals(_sized(items, scale, room))[0] - calories) > calories * 0.02:
            tune(lever, 0, calories)
    for lever in "cfp":                    # rounding must not leave the day under the calorie floor
        if _totals(_sized(items, scale, room))[0] < nutrition.MIN_CALORIES:
            tune(lever, 0, nutrition.MIN_CALORIES)
    return _sized(items, scale, room)


def build(goal, style, targets):
    """A sample day sized to `targets`. Never totals less than the app's calorie floor."""
    menu = MENUS["vegetarian" if style == "vegetarian" else goal]
    rows = _fit([item for _, foods in menu for item in foods], targets)
    meals, i = [], 0
    for name, foods in menu:
        part = rows[i:i + len(foods)]
        i += len(foods)
        meals.append({"name": name, "calories": round(_totals(part)[0]), "foods": [
            {"name": FOODS[f][0], "grams": g, "oz": round(g / 28.35, 1), "url": USDA_URL.format(FOODS[f][1])} for f, g in part]})
    total = dict(zip(MACROS, (round(v) for v in _totals(rows))))
    summary = [{"label": k.capitalize(), "unit": "kcal" if k == "calories" else "g", "total": total[k], "target": getattr(targets, k)}
               for k in MACROS]
    return {"meals": meals, "total": total, "summary": summary,
            "close": all(abs(s["total"] - s["target"]) <= max(5, s["target"] * share) for s, share in zip(summary, CLOSE)),
            "raised": targets.calories < nutrition.MIN_CALORIES}
