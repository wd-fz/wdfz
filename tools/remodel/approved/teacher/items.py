"""Expose the teacher settings to the shared camera and comparison tools."""

from boy.items import ITEMS as BASE, TEMPLATE_COMMIT as TEMPLATE_COMMIT
from config import CONFIG

ITEMS = {**BASE, "r06": CONFIG}
