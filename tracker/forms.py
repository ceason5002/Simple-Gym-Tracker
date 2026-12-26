from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from .models import Workout, Exercise, LiftEntry

# -------------------------
# SIGN UP FORM (KEEP THIS)
# -------------------------
class SignUpForm(forms.ModelForm):
    password1 = forms.CharField(label="Password", widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}))
    password2 = forms.CharField(label="Confirm password", widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}))

    class Meta:
        model = User
        fields = ["username", "email"]

    def clean_password1(self):
        pw = self.cleaned_data.get("password1")
        validate_password(pw)
        return pw

    def clean(self):
        cleaned = super().clean()
        p1 = cleaned.get("password1")
        p2 = cleaned.get("password2")
        if p1 and p2 and p1 != p2:
            self.add_error("password2", "Passwords do not match.")
        return cleaned

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data["password1"])
        if commit:
            user.save()
        return user


# -------------------------
# NEW WORKOUT FORM
# -------------------------
class WorkoutForm(forms.ModelForm):
    class Meta:
        model = Workout
        fields = ["name"]


# -------------------------
# NEW LIFT ENTRY FORM
# -------------------------
# Sanity limits for one logged lift. Weight 0 is allowed for bodyweight exercises.
MAX_WEIGHT_LB = 2000
MAX_REPS = 100
MAX_SETS = 20


class LiftEntryForm(forms.Form):
    exercise_name = forms.CharField(label="Exercise", max_length=80)
    weight = forms.DecimalField(min_value=0, max_value=MAX_WEIGHT_LB, max_digits=6, decimal_places=2)
    reps = forms.IntegerField(min_value=1, max_value=MAX_REPS)
    sets = forms.IntegerField(min_value=1, max_value=MAX_SETS, initial=3)
