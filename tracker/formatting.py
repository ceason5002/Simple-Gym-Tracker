"""Turning numbers and dates into text for people."""


def plain_weight(weight):
    """A Decimal without padding zeros: 450.00 -> "450", 132.50 -> "132.5"."""
    return f"{weight.normalize():f}"


def short_date(day, year=False):
    """"Dec 8" or "Dec 8, 2026". (strftime's "%-d" does the same but crashes on Windows.)"""
    return f"{day:%b} {day.day}" + (f", {day.year}" if year else "")
