"""Generate cookbook parts from immediate subfolders of recipes.

Each folder becomes a part, ordered by folder name; its YAML files become
chapters, ordered by filename. Add another folder to add another part.
Use prefixes such as 01- and 02- to order parts without showing them in titles.
"""

from pathlib import Path
import re

import yaml


ROOT = Path(__file__).resolve().parent.parent


def required_text(data, key, location):
    value = data.get(key)
    if isinstance(value, bool) or not isinstance(value, (str, int, float)):
        raise ValueError(f"{location}.{key} must be a string or number")
    text = str(value).strip()
    if not text:
        raise ValueError(f"{location}.{key} must not be empty")
    return text


def escape_latex(text):
    replacements = {
        "\\": r"\textbackslash{}",
        "&": r"\&",
        "%": r"\%",
        "$": r"\$",
        "#": r"\#",
        "_": r"\_",
        "{": r"\{",
        "}": r"\}",
        "~": r"\textasciitilde{}",
        "^": r"\textasciicircum{}",
    }
    return "".join(replacements.get(character, character) for character in text)


def load_recipe(path):
    with path.open(encoding="utf-8") as recipe_file:
        recipe = yaml.safe_load(recipe_file)
    if not isinstance(recipe, dict):
        raise ValueError(f"{path} must contain a mapping")

    fields = {
        key: escape_latex(required_text(recipe, key, str(path)))
        for key in ("title", "prep_time", "cook_time", "servings", "notes")
    }

    ingredients = recipe.get("ingredients")
    if not isinstance(ingredients, list) or not ingredients:
        raise ValueError(f"{path}: ingredients must be a non-empty list")
    ingredient_rows = []
    for index, ingredient in enumerate(ingredients, start=1):
        location = f"{path}: ingredients[{index}]"
        if not isinstance(ingredient, dict):
            raise ValueError(f"{location} must be a mapping")
        amount = escape_latex(required_text(ingredient, "amount", location))
        name = escape_latex(required_text(ingredient, "name", location))
        ingredient_rows.append(f"{amount} & {name} " + r"\\")

    instruction_sections = recipe.get("instructions")
    if not isinstance(instruction_sections, list) or not instruction_sections:
        raise ValueError(f"{path}: instructions must be a non-empty list")
    rendered_sections = []
    for index, section in enumerate(instruction_sections, start=1):
        location = f"{path}: instructions[{index}]"
        if not isinstance(section, dict):
            raise ValueError(f"{location} must be a mapping")
        title = escape_latex(required_text(section, "title", location))
        steps = section.get("steps")
        if not isinstance(steps, list) or not steps:
            raise ValueError(f"{location}.steps must be a non-empty list")
        rendered_steps = [
            r"\item " + escape_latex(required_text({"step": step}, "step", location))
            for step in steps
        ]
        rendered_sections.append(
            "\n".join(
                [
                    rf"\subsection{{{title}}}",
                    r"\begin{enumerate}",
                    *rendered_steps,
                    r"\end{enumerate}",
                ]
            )
        )

    return fields, ingredient_rows, rendered_sections


def render_recipe(path):
    fields, ingredient_rows, rendered_sections = load_recipe(path)
    definitions = [
        rf"\newcommand{{\RecipeTitle}}{{{fields['title']}}}",
        rf"\newcommand{{\RecipePrepTime}}{{{fields['prep_time']}}}",
        rf"\newcommand{{\RecipeCookTime}}{{{fields['cook_time']}}}",
        rf"\newcommand{{\RecipeServings}}{{{fields['servings']}}}",
        r"\newcommand{\RecipeIngredientRows}{" + "\n" + "\n".join(ingredient_rows) + "\n}",
        r"\newcommand{\RecipeInstructionSections}{" + "\n" + "\n".join(rendered_sections) + "\n}",
        rf"\newcommand{{\RecipeNotes}}{{{fields['notes']}}}",
    ]
    return "\n".join(
        [r"\begingroup", *definitions, r"\input{recipe-template.tex}", r"\clearpage", r"\endgroup"]
    )


def main():
    recipes_dir = ROOT / "recipes"
    entries = list(recipes_dir.iterdir())
    loose_recipes = [path for path in entries
                     if path.is_file() and path.suffix.lower() in {".yaml", ".yml"}]
    if loose_recipes:
        raise ValueError(f"Move recipes into a part folder: {', '.join(map(str, loose_recipes))}")

    folders = sorted(
        (path for path in entries if path.is_dir() and not path.name.startswith(".")),
        key=lambda path: (path.name.casefold(), path.name),
    )
    if not folders:
        raise ValueError(f"No recipe part folders found in {recipes_dir}")

    rendered_parts = []
    recipe_count = 0
    for folder in folders:
        title = re.sub(r"^[0-9]+-", "", folder.name).strip()
        if not title:
            raise ValueError(f"Recipe part folder must have a title after its prefix: {folder}")
        paths = sorted(
            (path for path in folder.iterdir()
             if path.is_file() and path.suffix.lower() in {".yaml", ".yml"}),
            key=lambda path: (path.name.casefold(), path.name),
        )
        recipe_count += len(paths)
        rendered_parts.append(
            "\n".join([rf"\part{{{escape_latex(title[0].upper() + title[1:])}}}",
                       *(render_recipe(path) for path in paths)])
        )
    if not recipe_count:
        raise ValueError(f"No YAML recipes found in part folders in {recipes_dir}")

    (ROOT / "recipe-data.tex").write_text(
        "% Generated from the recipes folder. Edit the YAML files instead.\n"
        + "\n".join(rendered_parts)
        + "\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
