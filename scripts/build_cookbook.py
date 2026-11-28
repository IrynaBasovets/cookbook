from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parent.parent


def main():
    subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "generate_recipe.py")],
        cwd=ROOT,
        check=True,
    )
    command = [
        "pdflatex",
        "-synctex=1",
        "-interaction=nonstopmode",
        "-file-line-error",
        "-halt-on-error",
        "cookbook.tex",
    ]
    for _ in range(2):
        subprocess.run(command, cwd=ROOT, check=True)


if __name__ == "__main__":
    main()
