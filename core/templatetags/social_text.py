import re
from django import template
from django.utils.html import conditional_escape,format_html
from django.utils.safestring import mark_safe

register=template.Library()
MENTION=re.compile(r"(?<![\w])@([A-Za-z0-9_.]{3,150})")

@register.filter
def social_text(value):
    text=str(value or "")
    output=[];last=0
    for match in MENTION.finditer(text):
        output.append(conditional_escape(text[last:match.start()]))
        username=match.group(1)
        output.append(format_html('<a class="mention" href="/u/{}/">@{}</a>',username,username))
        last=match.end()
    output.append(conditional_escape(text[last:]))
    return mark_safe("".join(str(part) for part in output))
