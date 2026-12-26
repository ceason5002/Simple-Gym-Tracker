# Playbook: pages and UI

References: `templates/base.html`, `static/styles.css`, `templates/nutrition/dashboard.html`,
`templates/suggestions.html`.

## Template skeleton

```django
{% extends "base.html" %}
{% load static %}
{% block head %}<link rel="stylesheet" href="{% static '<feature>.css' %}">{% endblock %}
{% block content %}
  <header class="reveal" style="margin-top:32px">
    <span class="eyebrow" style="display:flex"><span class="dot"></span>Section label</span>
    <h1>Page title</h1>
    <p class="muted">One-line description.</p>
  </header>
  <section class="card reveal" aria-labelledby="...">...</section>
{% endblock %}
```

## Theming

- Users pick a theme; `base.html` writes `--bg --card --text --muted --accent --border` from
  `theme_vars`. Derived tokens (`--glow`, `--accent-soft`, `--surface`, `--input-bg`) are computed
  in `styles.css`.
- Use only these tokens and `color-mix()` on them. No hard-coded hex colors in feature CSS,
  except fixed semantic colors a feature already defines (like NutrientAI's macro ring colors).
- Check at least one light and one dark theme.

## Reuse before writing new CSS

`.card`, `.pill` / `.pill.ghost`, `.badge`, `.chip`, `.tiles` / `.tile`, `.table` inside
`.table-wrap`, `.empty`, `.msg`, `.muted`, `.reveal` (staggered entrance), form inputs (styled globally).

## Interaction patterns

- Modal flows use `<dialog>` with an `is-closing` class for the exit animation, close on backdrop
  click, and handle `cancel` (Esc). See the add-food sheet and water dialog.
- Feedback via a single `#toast` with `role="status" aria-live="polite"`.
- Inline form errors in an element with `role="alert"`, cleared when the user edits.

## Accessibility and motion

- Every icon-only button has `aria-label`; decorative SVGs have `aria-hidden="true"`.
- Sections use `aria-labelledby` pointing at their heading.
- Wrap animations so `prefers-reduced-motion: reduce` disables them (global rule exists in `styles.css`).
- Visible `:focus-visible` outlines on custom controls.

## Layout

- Mobile first. Check about 375px wide. Existing breakpoints: 520px (nav trims), 560px, 640px, 760px.
- Every nav item stays visible on phones. Check about 320px and 375px wide after adding one.

## Copy

- Sentence case, plain language, short.
- Any page giving training or nutrition advice keeps the disclaimer line
  ("general guidance, not medical advice").
