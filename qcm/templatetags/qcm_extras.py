from django import template

register = template.Library()


@register.filter
def duration_label(seconds):
    """Durée lisible : « 45 s », « 2 min 05 s », « 1 h 02 min »."""
    try:
        seconds = max(0, int(seconds))
    except (TypeError, ValueError):
        return ""
    hours, rest = divmod(seconds, 3600)
    minutes, secs = divmod(rest, 60)
    if hours:
        return f"{hours} h {minutes:02d} min"
    if minutes:
        return f"{minutes} min {secs:02d} s"
    return f"{secs} s"
