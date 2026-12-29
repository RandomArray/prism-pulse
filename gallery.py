"""A searchable wall of scene pictures. It knows nothing about OpenGL: `picture` returns a pygame surface."""

import json

import pygame as pg

from presets import BUILTIN


def thumbnail(preset):
    """Where a scene keeps its picture. Prism Worlds has no folder of its own."""
    return BUILTIN / f"{preset.id}.jpg" if preset.path is None else preset.path.parent / "thumb.jpg"


class Favorites:
    """Scene ids the VJ has starred, kept in a small JSON file."""

    def __init__(self, path):
        self.path, self.keys = path, set()
        try:
            saved = json.loads(path.read_text(encoding="utf-8"))
            self.keys = {key for key in saved if isinstance(key, str)} if isinstance(saved, list) else set()
        except (OSError, ValueError):
            pass

    def toggle(self, key):
        self.keys ^= {key}
        try:
            self.path.write_text(json.dumps(sorted(self.keys), indent=1) + "\n", encoding="utf-8")
        except OSError:
            pass    # still works for this session


class Gallery:
    def __init__(self, catalog, favorites=None):
        self.catalog = catalog
        self.favorites = favorites
        self.starred_only = False
        self.open = self.dirty = False
        self.query, self.index, self.top = "", 0, 0
        self.shown = list(catalog)
        self.active = None
        self.columns, self.rows = 4, 3
        self.cells = []             # (rectangle, position in `shown`) for the mouse
        self.pictures = {}
        self.tile = None

    def show(self, active):
        self.open, self.active, self.query = True, active, ""
        self.starred_only = False
        self._search()
        self.index = self.shown.index(active) if active in self.shown else 0
        self.top = 0

    def close(self):
        self.open = False

    def _search(self):
        words = self.query.lower().split()
        self.shown = [key for key, preset in self.catalog.items()
                      if all(word in " ".join((key, preset.title, *(preset.abilities or ()))).lower() for word in words)
                      and (not self.starred_only or key in self.stars)]
        if words:                   # scenes named that way come before those with such an ability
            self.shown.sort(key=lambda key: not all(word in self.catalog[key].title.lower() for word in words))
        self.index = self.top = 0
        self.dirty = True

    @property
    def stars(self):
        return self.favorites.keys if self.favorites else set()

    def _star(self, index):
        if self.favorites and index is not None and 0 <= index < len(self.shown):
            self.favorites.toggle(self.shown[index])
            if self.starred_only:
                self._search()
                self.index = max(0, min(index, len(self.shown) - 1))
            self.dirty = True

    def _move(self, amount):
        if self.shown:
            self.index = min(len(self.shown) - 1, max(0, self.index + amount))
        self.dirty = True

    def _hit(self, point):
        return next((i for rect, i in self.cells if rect.collidepoint(point)), None)

    def handle(self, event):
        """Take a key or mouse event. Returns the scene to play once one is chosen."""
        if event.type == pg.KEYDOWN:
            moves = {pg.K_LEFT: -1, pg.K_RIGHT: 1, pg.K_UP: -self.columns, pg.K_DOWN: self.columns,
                     pg.K_PAGEUP: -self.columns * self.rows, pg.K_PAGEDOWN: self.columns * self.rows,
                     pg.K_HOME: -len(self.shown), pg.K_END: len(self.shown)}
            letter = getattr(event, "unicode", "")
            if event.key == pg.K_TAB:
                self.close()
            elif event.key == pg.K_F2:
                self._star(self.index)
            elif event.key == pg.K_F3:
                self.starred_only = not self.starred_only
                self._search()
            elif event.key == pg.K_ESCAPE:
                if self.query or self.starred_only:
                    self.query, self.starred_only = "", False
                    self._search()
                else:
                    self.close()
            elif event.key in (pg.K_RETURN, pg.K_KP_ENTER):
                return self._choose(self.index)
            elif event.key in moves:
                self._move(moves[event.key])
            elif event.key == pg.K_BACKSPACE:
                self.query = self.query[:-1]
                self._search()
            elif letter and letter.isprintable() and len(self.query) < 40:
                self.query += letter
                self._search()
        elif event.type == pg.MOUSEWHEEL:
            self._move(-event.y * self.columns)
        elif event.type == pg.MOUSEMOTION:
            hit = self._hit(event.pos)
            if hit is not None and hit != self.index:
                self.index, self.dirty = hit, True
        elif event.type == pg.MOUSEBUTTONDOWN and event.button == 3:
            self._star(self._hit(event.pos))
        elif event.type == pg.MOUSEBUTTONDOWN and event.button == 1:
            return self._choose(self._hit(event.pos))
        return None

    def _choose(self, index):
        if index is None or not 0 <= index < len(self.shown):
            return None
        self.close()
        return self.shown[index]

    @staticmethod
    def _draw_star(panel, center, radius):
        points = [pg.Vector2(0, -radius * (.42 if i % 2 else 1.)).rotate(i * 36) + center for i in range(10)]
        pg.draw.circle(panel, (6, 9, 20, 190), center, radius * 1.3)
        pg.draw.polygon(panel, "#ffe27a", points)

    def _picture(self, key, size):
        if self.tile != size:
            self.tile = size
            self.pictures.clear()
        if key not in self.pictures:
            try:
                picture = pg.transform.smoothscale(pg.image.load(str(thumbnail(self.catalog[key]))).convert(24), size)
            except (pg.error, OSError):
                picture = None
            self.pictures[key] = picture
        return self.pictures[key]

    def picture(self, size):
        """Draw the wall at the window's size."""
        width, height = size
        unit = min(width / 1600, height / 900)
        panel = pg.Surface(size, pg.SRCALPHA)
        panel.fill((6, 9, 20, 236))
        large, medium, small = (pg.font.Font(None, max(14, round(points * unit))) for points in (48, 30, 25))
        edge, gap = round(48 * unit), round(20 * unit)
        panel.blit(large.render("Favorites" if self.starred_only else "Scenes", True, "#f4f8ff"), (edge, round(30 * unit)))
        search = self.query + "|" if self.query else "Type to search"
        label = medium.render(search, True, "#66ede3" if self.query else "#8b9ab5")
        panel.blit(label, (edge + round((210 if self.starred_only else 170) * unit), round(39 * unit)))
        count = len(self.shown)
        hint = f"{count} {'scene' if count == 1 else 'scenes'}     Enter  Play     F2  Favorite     F3  {'All scenes' if self.starred_only else 'Favorites'}     Tab  Close"
        hint = small.render(hint, True, "#b7c5dd")
        panel.blit(hint, (width - edge - hint.get_width(), round(42 * unit)))
        top, foot = round(92 * unit), small.get_height() + round(14 * unit)
        self.columns = max(2, min(6, round((width - 2 * edge) / (290 * unit))))
        wide = (width - 2 * edge - gap * (self.columns - 1)) // self.columns
        tall = wide * 9 // 16
        self.rows = max(1, (height - top - gap // 2) // (tall + foot))
        row = self.index // self.columns
        self.top = max(0, min(max(self.top, row - self.rows + 1), row))
        self.cells = []
        if not self.shown:
            panel.blit(medium.render("No favorites here yet. Press F3 to see every scene, then F2 to add one." if self.starred_only else
                                     "No scene matches. Press Esc to clear the search.", True, "#e2e9f6"), (edge, top + gap))
        first = self.top * self.columns
        for i in range(first, min(count, first + self.rows * self.columns)):
            key = self.shown[i]
            column, line = (i - first) % self.columns, (i - first) // self.columns
            rect = pg.Rect(edge + column * (wide + gap), top + line * (tall + foot), wide, tall)
            picture = self._picture(key, (wide, tall))
            if picture is None:
                pg.draw.rect(panel, "#202b41", rect)
            else:
                panel.blit(picture, rect)
            chosen = i == self.index
            if key in self.stars:
                self._draw_star(panel, (rect.right - round(24 * unit), rect.y + round(24 * unit)), 15 * unit)
            if chosen:
                pg.draw.rect(panel, "#66ede3", rect.inflate(6, 6), max(2, round(4 * unit)), border_radius=4)
            title = self.catalog[key].title + ("   Playing" if key == self.active else "")
            text = small.render(title, True, "#ffffff" if chosen else "#ffb586" if key == self.active else "#c3cfe4")
            panel.blit(text, (rect.x, rect.bottom + round(6 * unit)), (0, 0, wide, text.get_height()))
            self.cells.append((rect, i))
        lines = -(-count // self.columns)
        if lines > self.rows:
            track = pg.Rect(width - edge // 2, top, max(3, round(5 * unit)), self.rows * (tall + foot) - foot)
            pg.draw.rect(panel, "#202b41", track, border_radius=3)
            thumb = pg.Rect(track.x, track.y + track.h * self.top // lines, track.w, track.h * self.rows // lines)
            pg.draw.rect(panel, "#66ede3", thumb, border_radius=3)
        self.dirty = False
        return panel
