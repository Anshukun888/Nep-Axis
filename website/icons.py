"""Line icons for the cards and the footer: the name in the admin, then the drawing on a 24 by 24 grid."""

ICONS = {
    "star": ("Star", "M12 2.5l2.9 6 6.6.9-4.8 4.6 1.2 6.5-5.9-3.1-5.9 3.1 1.2-6.5-4.8-4.6 6.6-.9z"),
    "dollar": ("Dollar sign", "M12 2v20M17 5.5H9.5a3.25 3.25 0 0 0 0 6.5h5a3.25 3.25 0 0 1 0 6.5H6"),
    "checklist": ("Checklist", "M9 11l3 3 9-9M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11"),
    "camera": (
        "Camera",
        "M22 18a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h3l2-3h6l2 3h3a2 2 0 0 1 2 2z"
        "M16 13a4 4 0 1 1-8 0 4 4 0 0 1 8 0",
    ),
    "drop": ("Drop", "M12 2.7l5.7 5.7a8 8 0 1 1-11.4 0z"),
    "calendar": (
        "Calendar",
        "M5 4h14a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2zM16 2v4M8 2v4M3 10h18",
    ),
    "repeat": ("Repeat", "M17 2l4 4-4 4M3 11v-1a4 4 0 0 1 4-4h14M7 22l-4-4 4-4M21 13v1a4 4 0 0 1-4 4H3"),
    "shield": ("Shield", "M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"),
    "pin": ("Map pin", "M20 10c0 6.5-8 12-8 12s-8-5.5-8-12a8 8 0 0 1 16 0zM15 10a3 3 0 1 1-6 0 3 3 0 0 1 6 0"),
}
ICON_CHOICES = [(name, label) for name, (label, _) in ICONS.items()]
