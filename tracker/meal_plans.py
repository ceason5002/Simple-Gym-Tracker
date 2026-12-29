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
    "tuna": ("Tuna, canned in water, drained", 171986, 116, 25.5, 0.0, 0.82),
    "egg": ("Eggs, hard-boiled", 173424, 155, 12.6, 1.12, 10.6),
    "yogurt": ("Greek yogurt, plain nonfat", 170894, 59, 10.2, 3.6, 0.39),
    "tofu": ("Tofu, firm", 172475, 144, 17.3, 2.78, 8.72),
    "milk": ("Milk, 2%", 171267, 50, 3.3, 4.8, 1.98),
    "lentils": ("Lentils, cooked", 172421, 116, 9.02, 20.1, 0.38),
    "black_beans": ("Black beans, cooked", 173735, 132, 8.86, 23.7, 0.54),
    "oats": ("Oats, dry", 173904, 379, 13.2, 67.7, 6.52),
    "rice": ("White rice, cooked", 168878, 130, 2.69, 28.2, 0.28),
    "quinoa": ("Quinoa, cooked", 168917, 120, 4.4, 21.3, 1.92),
    "bread": ("Whole-wheat bread", 172688, 252, 12.4, 42.7, 3.5),
    "sweet_potato": ("Sweet potato, baked", 168483, 90, 2.01, 20.7, 0.15),
    "banana": ("Banana", 173944, 89, 1.09, 22.8, 0.33),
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

# (food, starting grams, lever). Portions on lever "p", "c" or "f" grow and shrink to hit protein, carbs or fat;
# "" stays as written.
MENUS = {
    "lose": [
        ("Breakfast", [("yogurt", 250, "p"), ("blueberries", 100, ""), ("oats", 35, "c"), ("almonds", 12, "f")]),
        ("Lunch", [("chicken", 150, "p"), ("spinach", 80, ""), ("tomato", 100, ""), ("black_beans", 80, "c"), ("olive_oil", 7, "f")]),
        ("Dinner", [("tuna", 130, "p"), ("sweet_potato", 150, "c"), ("broccoli", 180, ""), ("olive_oil", 7, "f")]),
        ("Snack", [("apple", 150, ""), ("almonds", 12, "f")]),
    ],
    "maintain": [
        ("Breakfast", [("oats", 60, "c"), ("yogurt", 200, "p"), ("banana", 110, ""), ("peanut_butter", 15, "f")]),
        ("Lunch", [("chicken", 140, "p"), ("rice", 180, "c"), ("broccoli", 120, ""), ("olive_oil", 8, "f")]),
        ("Dinner", [("tuna", 130, "p"), ("quinoa", 180, "c"), ("spinach", 60, ""), ("avocado", 60, "f")]),
        ("Snack", [("apple", 150, ""), ("almonds", 15, "f")]),
    ],
    "gain": [
        ("Breakfast", [("oats", 80, "c"), ("milk", 250, ""), ("banana", 120, ""), ("peanut_butter", 18, "f")]),
        ("Lunch", [("chicken", 160, "p"), ("rice", 250, "c"), ("carrots", 80, ""), ("olive_oil", 8, "f")]),
        ("Snack", [("yogurt", 200, "p"), ("bread", 60, "c"), ("blueberries", 80, ""), ("almonds", 15, "f")]),
        ("Dinner", [("chicken", 140, "p"), ("sweet_potato", 250, "c"), ("broccoli", 120, ""), ("olive_oil", 8, "f")]),
    ],
    "vegetarian": [
        ("Breakfast", [("yogurt", 250, "p"), ("oats", 60, "c"), ("blueberries", 80, ""), ("almonds", 18, "f")]),
        ("Lunch", [("tofu", 150, "p"), ("rice", 180, "c"), ("broccoli", 120, ""), ("olive_oil", 8, "f")]),
        ("Dinner", [("lentils", 150, "c"), ("yogurt", 200, "p"), ("spinach", 80, ""), ("tomato", 100, ""), ("olive_oil", 8, "f")]),
        ("Snack", [("yogurt", 200, "p"), ("apple", 120, "")]),
    ],
}
STYLES = {"mixed": "Mixed", "vegetarian": "Vegetarian"}
MACROS = ("calories", "protein", "carbs", "fat")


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


def _solve(matrix, wanted):
    """Three equations, three unknowns (Cramer's rule). None when there is no single answer."""
    def det(m):
        (a, b, c), (d, e, f), (g, h, i) = m
        return a * (e * i - f * h) - b * (d * i - f * g) + c * (d * h - e * g)
    whole = det(matrix)
    if abs(whole) < 1e-9:
        return None
    return [det([[wanted[r] if c == col else matrix[r][c] for c in range(3)] for r in range(3)]) / whole for col in range(3)]


def build(goal, style, targets):
    """A sample day sized to `targets`. Never totals less than the app's calorie floor."""
    menu = MENUS["vegetarian" if style == "vegetarian" else goal]
    items = [(food, grams, lever) for _, foods in menu for food, grams, lever in foods]
    fixed = _totals([(f, g) for f, g, lever in items if not lever])
    levers = [_totals([(f, g) for f, g, lever in items if lever == k]) for k in "pcf"]
    scale = _solve([[lever[m] for lever in levers] for m in (1, 2, 3)],
                   [getattr(targets, k) - fixed[m] for m, k in ((1, "protein"), (2, "carbs"), (3, "fat"))]) or [1, 1, 1]
    scale = dict(zip("pcf", (min(4, max(0.25, s)) for s in scale)), **{"": 1})     # keep portions on a real plate

    def portion(food, grams, lever):
        step = 1 if food in ("olive_oil", "almonds", "peanut_butter") else 5
        return max(step, round(grams * scale[lever] / step) * step)

    for _ in range(400):                   # rounding or a low typed-in target must not go under the floor
        rows = [(food, portion(food, grams, lever)) for food, grams, lever in items]
        if _totals(rows)[0] >= nutrition.MIN_CALORIES:
            break
        scale["c"] += 0.02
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
            "close": all(abs(s["total"] - s["target"]) <= max(5, s["target"] * 0.07) for s in summary),
            "raised": targets.calories < nutrition.MIN_CALORIES}
