"""Keyboard reference drawn once on demand, outside the scene compositor."""

import pygame as pg


MIX = (
    ("Tab", "See every scene, search and pick"),
    ("Left / Right", "Browse the next scene"),
    ("Space", "Take the cue now or shuffle"),
    ("Enter / P", "Take on the next bar / phrase"),
    ("T", "Cycle transition styles"),
    ("A", "Toggle automatic changes"),
    ("R", "Reroll the current scene"),
    ("F5", "Reload the current preset"),
)
OUTPUT = (
    ("H", "Toggle performance HUD"),
    ("M", "Toggle audio meters"),
    ("F11", "Toggle fullscreen"),
    ("B", "Toggle blackout"),
    ("G", "Toggle gentle motion"),
    ("1 - 4", "Select a macro"),
    ("- / =", "Decrease or increase the macro"),
    ("Esc / Q", "Quit outside free flight"),
)
CAMERA = (
    ("C", "Cut to the next shot"),
    ("V", "Toggle the automatic director"),
    ("[ / ]", "Narrow or widen view (also scroll)"),
    ("Comma / Period", "Slow down or speed up"),
    ("/", "Reverse travel"),
    ("PgUp / PgDn", "Raise or lower the camera"),
    ("9 / 0", "Roll left or right"),
    ("Home", "Reset the camera and return to track"),
)
FLIGHT = (
    ("F", "Enter or leave free flight"),
    ("Right drag", "Enter free flight and look around"),
    ("W / S", "Move forward or backward"),
    ("A / D", "Strafe left or right"),
    ("Q / E", "Descend or ascend"),
    ("Shift", "Hold to boost"),
    ("Esc", "Return to the track"),
)

ABILITIES = (
    ("5 / 6 / 7", "Fire a scene ability. Hold to sustain"),
    ("Y", "Toggle automatic abilities"),
    ("J", "Fuse in the cue or a random scene"),
    ("K", "Cycle fusion styles"),
    ("N", "Toggle wild mode"),
    ("L", "Change the aircraft (worlds)"),
)
RACK = (
    ("X", "Cycle lenses (Shift goes back)"),
    ("Z", "Cycle looks (Shift goes back)"),
    ("Up / Down", "Adjust the lens amount"),
    ("Backspace", "Clear lens, look, fusion and wild"),
    ("U", "Save this moment"),
    ("I", "Recall the next saved moment"),
    ("F12", "Save a picture to captures"),
)


def help_panel():
    panel = pg.Surface((2260, 946), pg.SRCALPHA)
    pg.draw.rect(panel, (7, 11, 24, 242), panel.get_rect(), border_radius=32)
    pg.draw.rect(panel, "#394355", panel.get_rect(), 2, border_radius=32)
    title = pg.font.Font(None, 57)
    heading = pg.font.Font(None, 31)
    body = pg.font.Font(None, 35)
    key = pg.font.Font(None, 30)
    panel.blit(title.render("Keyboard controls", True, "#f4f8ff"), (50, 32))
    hint = body.render("?   Show or hide      Esc   Close help", True, "#b7c5dd")
    panel.blit(hint, (2210 - hint.get_width(), 42))
    pg.draw.line(panel, "#303c53", (50, 98), (2210, 98), 2)
    pg.draw.line(panel, "#303c53", (770, 126), (770, 902), 2)
    pg.draw.line(panel, "#303c53", (1494, 126), (1494, 902), 2)
    for x, y, color, label, items in (
        (50, 125, "#66ede3", "SCENES & TRANSITIONS", MIX),
        (50, 530, "#ffb586", "OUTPUT & MACROS", OUTPUT),
        (814, 125, "#83caff", "WORLD CAMERA", CAMERA),
        (814, 530, "#d6a3ff", "FREE FLIGHT", FLIGHT),
        (1538, 125, "#ffe27a", "ABILITIES & FUSION", ABILITIES),
        (1538, 530, "#ff9ecf", "LENSES, LOOKS & MOMENTS", RACK),
    ):
        panel.blit(heading.render(label, True, color), (x, y))
        for i, (keys, action) in enumerate(items):
            cap = pg.Rect(x, y + 37 + 42*i, 178, 34)
            pg.draw.rect(panel, "#202b41", cap, border_radius=7)
            shortcut = key.render(keys, True, color)
            panel.blit(shortcut, shortcut.get_rect(center=cap.center))
            text = body.render(action, True, "#e2e9f6")
            panel.blit(text, text.get_rect(midleft=(cap.right + 22, cap.centery)))
    return panel
