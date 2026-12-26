from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from .models import Workout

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
# LIFT FORMS
# -------------------------
# Sanity limits for one logged lift. Weight 0 is allowed for bodyweight exercises.
MAX_WEIGHT_LB = 2000
MAX_REPS = 100
MAX_SETS = 20
MAX_RIR = 10


class ExerciseNameForm(forms.Form):
    exercise_name = forms.CharField(label="Exercise", max_length=80)


class SetForm(forms.Form):
    """One set."""
    weight = forms.DecimalField(min_value=0, max_value=MAX_WEIGHT_LB, max_digits=6, decimal_places=2,
                                widget=forms.NumberInput(attrs={"step": "0.5", "inputmode": "decimal"}))
    reps = forms.IntegerField(min_value=1, max_value=MAX_REPS, widget=forms.NumberInput(attrs={"inputmode": "numeric"}))
    rir = forms.IntegerField(label="RIR", min_value=0, max_value=MAX_RIR, required=False,
                             widget=forms.NumberInput(attrs={"inputmode": "numeric"}))
    is_warmup = forms.BooleanField(label="Warm-up", required=False)


class LiftEntryForm(ExerciseNameForm):
    """Quick form: every set is the same."""
    weight = SetForm.base_fields["weight"]
    reps = SetForm.base_fields["reps"]
    sets = forms.IntegerField(min_value=1, max_value=MAX_SETS, initial=3)
    rir = SetForm.base_fields["rir"]

    def rows(self):
        d = self.cleaned_data
        return [{"weight": d["weight"], "reps": d["reps"], "rir": d["rir"]}] * d["sets"]


class BaseSetFormSet(forms.BaseFormSet):
    def rows(self):
        return [f.cleaned_data for f in self.forms if f.has_changed()]      # rows left blank are skipped


SetFormSet = forms.formset_factory(SetForm, formset=BaseSetFormSet, extra=0, min_num=1, validate_min=True,
                                   max_num=MAX_SETS, validate_max=True, absolute_max=MAX_SETS)
