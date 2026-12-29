import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame as pg

from gallery import Favorites, Gallery, thumbnail
from presets import Deck, discover


def press(gallery, key, letter=""):
    return gallery.handle(pg.event.Event(pg.KEYDOWN, key=key, unicode=letter, mod=0))


class GalleryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pg.display.init()
        pg.font.init()
        pg.display.set_mode((64, 64))
        cls.catalog = discover([])

    @classmethod
    def tearDownClass(cls):
        pg.quit()

    def setUp(self):
        self.gallery = Gallery(self.catalog)
        self.gallery.show("rose-window")

    def test_opens_on_the_scene_that_is_playing(self):
        self.assertEqual(self.gallery.shown[self.gallery.index], "rose-window")
        self.gallery.picture((1600, 900))
        self.assertIn(self.gallery.index, [i for _, i in self.gallery.cells])

    def test_typing_finds_scenes_by_title_and_ability(self):
        for letter in "total ecl":
            press(self.gallery, ord(letter), letter)
        # One scene has the name, another has an ability called that. The name comes first.
        self.assertEqual(self.gallery.shown, ["total-eclipse", "living-sun"])
        self.assertEqual(press(self.gallery, pg.K_RETURN), "total-eclipse")
        self.assertFalse(self.gallery.open)

    def test_an_empty_search_result_is_harmless(self):
        press(self.gallery, pg.K_z, "zzzz")
        self.gallery.picture((640, 360))
        press(self.gallery, pg.K_DOWN)
        self.assertIsNone(press(self.gallery, pg.K_RETURN))
        self.assertTrue(self.gallery.open)
        press(self.gallery, pg.K_ESCAPE)
        self.assertEqual(len(self.gallery.shown), len(self.catalog))
        press(self.gallery, pg.K_ESCAPE)
        self.assertFalse(self.gallery.open)

    def test_moving_stays_in_range_and_scrolls_the_choice_into_view(self):
        for size in ((320, 200), (1056, 640), (1920, 1080), (900, 1600)):
            with self.subTest(size=size):
                for key in (pg.K_HOME, pg.K_UP, pg.K_END, pg.K_DOWN, pg.K_PAGEUP, pg.K_LEFT):
                    press(self.gallery, key)
                    self.assertEqual(self.gallery.picture(size).get_size(), size)
                    self.assertIn(self.gallery.index, [i for _, i in self.gallery.cells])

    def test_a_click_plays_the_scene_under_the_mouse(self):
        self.gallery.picture((1600, 900))
        rect, index = self.gallery.cells[2]
        wanted = self.gallery.shown[index]
        event = pg.event.Event(pg.MOUSEBUTTONDOWN, button=1, pos=rect.center)
        self.assertEqual(self.gallery.handle(event), wanted)

    def test_favorites_are_saved_filtered_and_shuffled(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "favorites.json"
            gallery = Gallery(self.catalog, Favorites(path))
            gallery.show("koi-pond")
            press(gallery, pg.K_F2)
            press(gallery, pg.K_HOME)
            press(gallery, pg.K_F2)
            starred = {"koi-pond", gallery.shown[0]}
            self.assertEqual(Favorites(path).keys, starred)
            press(gallery, pg.K_F3)
            self.assertEqual(set(gallery.shown), starred)
            gallery.picture((1600, 900))
            deck = Deck(self.catalog, 1)
            take = dict(requested=True, on_beat=False, locked=False, auto_due=False)
            deck.take("koi-pond", **take)
            deck.favorites = gallery.stars
            self.assertEqual({deck.take("koi-pond", **take) for _ in range(6)}, starred)
            # Removing the last one leaves a helpful empty wall, and shuffling covers every scene again.
            press(gallery, pg.K_F2)
            press(gallery, pg.K_F2)
            self.assertEqual(gallery.shown, [])
            gallery.picture((1600, 900))
            press(gallery, pg.K_F2)
            self.assertGreater(len({deck.take("koi-pond", **take) for _ in range(20)}), 15)
            path.write_text("not json", encoding="utf-8")
            self.assertEqual(Favorites(path).keys, set())

    def test_every_built_in_scene_has_a_picture(self):
        missing = [key for key, preset in self.catalog.items() if not thumbnail(preset).is_file()]
        self.assertEqual(missing, [], "run: python thumbnails.py")


if __name__ == "__main__":
    unittest.main()
