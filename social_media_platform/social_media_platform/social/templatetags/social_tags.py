import re

from django import template
from django.urls import reverse
from django.utils import timezone
from django.utils.html import conditional_escape
from django.utils.safestring import mark_safe

register = template.Library()

HASHTAG = re.compile(r"(?<![&\w])#(\w{2,40})")
MENTION = re.compile(r"(?<![\w@])@(\w{2,150})")


@register.filter(needs_autoescape=True)
def linkify(text, autoescape=True):
    """Escape the text, then turn #hashtags and @mentions into links and keep line breaks."""
    escaped = conditional_escape(text) if autoescape else text
    explore = reverse("explore")
    out = HASHTAG.sub(lambda m: f'<a class="tag" href="{explore}?q=%23{m.group(1)}">#{m.group(1)}</a>', str(escaped))
    out = MENTION.sub(lambda m: f'<a class="tag" href="/u/{m.group(1)}/">@{m.group(1)}</a>', out)
    return mark_safe(out.replace("\r\n", "\n").replace("\n", "<br>"))


@register.filter
def ago(value):
    """Short relative time: just now, 5m, 3h, 2d, then 'Nov 28'."""
    if not value:
        return ""
    seconds = int((timezone.now() - value).total_seconds())
    if seconds < 60:
        return "just now"
    if seconds < 3600:
        return f"{seconds // 60}m"
    if seconds < 86400:
        return f"{seconds // 3600}h"
    if seconds < 7 * 86400:
        return f"{seconds // 86400}d"
    local = timezone.localtime(value)
    return f"{local:%b} {local.day}"
