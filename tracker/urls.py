from django.urls import path
from . import views, nutrition_views as nv, suggestions_views as sv, assistant_views as av, lifts_views as lv, learn_views as ev

urlpatterns = [
    path("", views.home, name="home"),
    path("signup/", views.signup_view, name="signup"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),

    path("dashboard/", views.dashboard, name="dashboard"),
    path("workouts/create/", views.create_workout, name="create_workout"),
    path("workouts/<int:workout_id>/", views.workout_detail, name="workout_detail"),
    path("workouts/copy/", lv.copy_new, name="copy_split"),
    path("workouts/<int:workout_id>/copy/", lv.copy_into, name="copy_into"),
    path("workouts/<int:workout_id>/split/", lv.set_split, name="set_split"),
    path("workouts/<int:workout_id>/muscles/", lv.muscles, name="muscles"),
    path("lifts/maxes/", lv.maxes, name="maxes"),
    path("lifts/maxes/<int:max_id>/delete/", lv.delete_max, name="delete_max"),
    path("lifts/progress/<int:exercise_id>/", lv.progress, name="exercise_progress"),
    path("entries/add/", views.add_entry, name="add_entry"),
    path("entries/<int:entry_id>/edit/", views.edit_entry, name="edit_entry"),
    path("entries/<int:entry_id>/delete/", views.delete_entry, name="delete_entry"),
    path("settings/theme/", views.theme_settings, name="theme_settings"),
    path("settings/timezone/", views.set_timezone, name="set_timezone"),
    path("settings/training-days/", views.set_weekly_target, name="set_weekly_target"),
    path("learn/", ev.learn, name="learn"),

    # Suggested workouts
    path("suggestions/", sv.suggestions, name="suggestions"),
    path("suggestions/follow/", sv.follow_program, name="follow_program"),
    path("suggestions/start/", sv.start_workout, name="start_workout"),
    path("suggestions/api/videos/", sv.api_videos, name="suggestions_api_videos"),

    # Coach chat
    path("coach/api/ask/", av.api_ask, name="coach_api_ask"),

    # NutrientAI
    path("nutrition/", nv.nutrition_dashboard, name="nutrition"),
    path("nutrition/settings/", nv.nutrition_settings, name="nutrition_settings"),
    path("nutrition/meal-plan/", ev.meal_plan, name="nutrition_meal_plan"),
    path("nutrition/api/day/", nv.api_day, name="nutrition_api_day"),
    path("nutrition/api/search/", nv.api_search, name="nutrition_api_search"),
    path("nutrition/api/barcode/<str:code>/", nv.api_barcode, name="nutrition_api_barcode"),
    path("nutrition/api/log/", nv.api_log_add, name="nutrition_api_log_add"),
    path("nutrition/api/log/<int:entry_id>/delete/", nv.api_log_delete, name="nutrition_api_log_delete"),
    path("nutrition/api/saved/", nv.api_saved_add, name="nutrition_api_saved_add"),
    path("nutrition/api/saved/<int:food_id>/delete/", nv.api_saved_delete, name="nutrition_api_saved_delete"),
    path("nutrition/api/water/", nv.api_water_add, name="nutrition_api_water_add"),
    path("nutrition/api/water/undo/", nv.api_water_undo, name="nutrition_api_water_undo"),
]
