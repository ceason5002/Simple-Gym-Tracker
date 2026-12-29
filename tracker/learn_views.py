"""Education by goal, and sample meal plans. Both wait for review: see drafts.py."""
from django.contrib.auth.decorators import login_required
from django.http import Http404
from django.shortcuts import render

from . import drafts, education, meal_plans, nutrition
from .models import NutritionProfile


@login_required
def learn(request):
    if not drafts.shown("education"):
        raise Http404
    return render(request, "learn.html", {"goals": education.pages(), "draft": drafts.waiting("education")})


@login_required
def meal_plan(request):
    if not drafts.shown("meal_plans"):
        raise Http404
    profile = NutritionProfile.objects.get_or_create(user=request.user)[0]
    goals = dict(NutritionProfile.GOAL_CHOICES)
    goal = request.GET.get("goal")
    goal = goal if goal in goals else profile.goal
    style = request.GET.get("style")
    style = style if style in meal_plans.STYLES else "mixed"
    targets = meal_plans.targets_for(profile, goal)
    return render(request, "nutrition/meal_plan.html", {
        "goals": goals, "goal": goal, "styles": meal_plans.STYLES, "style": style, "targets": targets,
        "plan": meal_plans.build(goal, style, targets), "own_goal": goal == profile.goal, "floor": nutrition.MIN_CALORIES,
        "draft": drafts.waiting("meal_plans"),
    })
