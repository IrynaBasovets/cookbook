import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import generate_recipe


RECIPE = """\
title: Example
prep_time: 10 minutes
cook_time: 20 minutes
servings: 2
ingredients:
  - amount: 1
    name: apple
instructions:
  - title: Preparation
    steps:
      - Prepare the apple.
notes: Serve warm.
"""


class GenerateRecipeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.recipes = self.root / "recipes"
        self.recipes.mkdir()
        self.root_patch = patch.object(generate_recipe, "ROOT", self.root)
        self.root_patch.start()
        self.addCleanup(self.root_patch.stop)

    def test_parts_and_recipes_are_discovered_and_sorted(self):
        dinner = self.recipes / "01-dinner"
        dinner.mkdir()
        (dinner / "z.yml").write_text(RECIPE.replace("Example", "Last"), encoding="utf-8")
        (dinner / "a.yaml").write_text(RECIPE.replace("Example", "First"), encoding="utf-8")
        desserts = self.recipes / "02-desserts"
        desserts.mkdir()
        (desserts / "appeltaart.yaml").write_text(RECIPE, encoding="utf-8")
        (self.recipes / "Sides & Snacks").mkdir()

        generate_recipe.main()

        output = (self.root / "recipe-data.tex").read_text(encoding="utf-8")
        self.assertLess(output.index(r"\part{Dinner}"), output.index(r"\part{Desserts}"))
        self.assertLess(output.index(r"\part{Desserts}"), output.index(r"\part{Sides \& Snacks}"))
        self.assertLess(output.index(r"{First}"), output.index(r"{Last}"))
        self.assertEqual(output.count(r"\input{recipe-template.tex}"), 3)

    def test_prefixed_folder_without_title_raises(self):
        (self.recipes / "01-").mkdir()
        with self.assertRaisesRegex(ValueError, "must have a title"):
            generate_recipe.main()
        self.assertFalse((self.root / "recipe-data.tex").exists())

    def test_loose_recipes_raise_instead_of_being_ignored(self):
        (self.recipes / "dinner").mkdir()
        (self.recipes / "loose.yaml").write_text(RECIPE, encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Move recipes into a part folder"):
            generate_recipe.main()
        self.assertFalse((self.root / "recipe-data.tex").exists())

    def test_no_recipes_raises(self):
        (self.recipes / "dinner").mkdir()
        with self.assertRaisesRegex(ValueError, "No YAML recipes found"):
            generate_recipe.main()


if __name__ == "__main__":
    unittest.main()
