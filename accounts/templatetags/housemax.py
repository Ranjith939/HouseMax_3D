from decimal import Decimal, InvalidOperation

from django import template

register = template.Library()


@register.filter
def inr(value):
    """Format a number as Indian rupees with lakh grouping: 107817 -> ₹1,07,817."""
    try:
        amount = Decimal(value)
    except (InvalidOperation, TypeError, ValueError):
        return value
    negative = amount < 0
    rupees = str(int(abs(amount).quantize(Decimal("1"))))
    if len(rupees) > 3:
        head, tail = rupees[:-3], rupees[-3:]
        groups = []
        while len(head) > 2:
            groups.insert(0, head[-2:])
            head = head[:-2]
        if head:
            groups.insert(0, head)
        rupees = ",".join(groups) + "," + tail
    return f"{'-' if negative else ''}₹{rupees}"


@register.simple_tag(takes_context=True)
def active(context, prefix):
    """'is-active' when the current path starts with prefix (exact match for '/')."""
    path = context["request"].path
    hit = path == "/" if prefix == "/" else path.startswith(prefix)
    return "is-active" if hit else ""


@register.inclusion_tag("partials/_icon.html")
def icon(name, size=20, classes=""):
    return {"name": name, "size": size, "classes": classes}


@register.filter
def stars(rating):
    try:
        return round(float(rating))
    except (TypeError, ValueError):
        return 0


@register.filter
def in_set(value, collection):
    return value in (collection or ())


@register.simple_tag(takes_context=True)
def active_any(context, prefixes):
    path = context["request"].path
    return "is-active" if any(path.startswith(p) for p in prefixes) else ""
