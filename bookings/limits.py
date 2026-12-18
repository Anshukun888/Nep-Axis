"""Limits on booking requests and wrong passwords from one internet connection."""

import ipaddress
import time

from django.conf import settings
from django.db import transaction
from django.db.models import F

from .models import RequestCount


def visitor_address(request):
    """The visitor's connection. All of one IPv6 network (/64) counts as one, because its owner can use any address in it."""
    if settings.BEHIND_PROXY:
        # The proxy adds the real address at the end. Anything before it can be faked.
        text = request.META.get("HTTP_X_FORWARDED_FOR", "").split(",")[-1].strip()
    else:
        text = request.META.get("REMOTE_ADDR", "")
    try:
        address = ipaddress.ip_address(text)
    except ValueError:
        return text[:45] or "unknown"
    if address.version == 6 and address.ipv4_mapped:
        return str(address.ipv4_mapped)
    if address.version == 6:
        return str(ipaddress.ip_network(f"{address}/64", strict=False))
    return str(address)


@transaction.atomic
def count(key, wait):
    """Add one to the count of this key and return it. The count starts again `wait` seconds after the first one."""
    now = time.time()
    RequestCount.objects.filter(ends__lte=now).delete()  # Old counts are of no use
    row, made = RequestCount.objects.select_for_update().get_or_create(key=key, defaults={"ends": now + wait})
    RequestCount.objects.filter(pk=row.pk).update(count=F("count") + 1)
    return row.count + 1


def take_back(key):
    """Undo one count, such as a right password."""
    RequestCount.objects.filter(key=key, count__gt=0, ends__gt=time.time()).update(count=F("count") - 1)
