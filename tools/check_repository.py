"""Read-only consistency checks for documentation and authored assets."""

from pathlib import Path
import re
import sys

import content


def main():
    root = Path(__file__).resolve().parents[1]
    errors = []
    manifest, ingredients, pairs, _ = content.load_package(root)
    if (root / "docs/03-ingredients-and-rules.md").read_text(
        encoding="utf-8"
    ) != content.render_catalogue(manifest, ingredients, pairs):
        errors.append("Generated catalogue differs from canonical JSON")
    markdown = [*root.glob("*.md"), *sorted((root / "docs").rglob("*.md"))]
    sources = [
        *markdown,
        *sorted((root / "content").rglob("*.json")),
        *sorted((root / "schemas").glob("*.json")),
        *sorted((root / "tools").glob("*.py")),
        *sorted((root / "tests").glob("*.py")),
        *sorted((root / "src").rglob("*.py")),
        *sorted((root / "configs").glob("*.json")),
    ]
    for path in [
        *sorted((root / "configs").glob("*.json")),
        *sorted((root / "schemas").glob("*.json")),
        *sorted((root / "docs").glob("*.json")),
    ]:
        content.read_json(path)
    sources.extend(
        p
        for p in (root / "src/dungeon_gourmet/web").glob("*")
        if p.suffix in {".html", ".css", ".js", ".mjs"}
    )
    sources.extend((root / "tests").glob("*.mjs"))
    for path in sources:
        text = path.read_text(encoding="utf-8")
        if re.search(r"[\u3400-\u9fff]", text):
            errors.append(f"Non-English CJK text in {path.relative_to(root)}")
        if path.suffix == ".md":
            for target in re.findall(r"\]\(([^)]+)\)", text):
                if target.startswith(("http:", "https:", "#", "mailto:")):
                    continue
                target = target.split("#", 1)[0]
                if target and not (path.parent / target).exists():
                    errors.append(f"Broken link in {path.relative_to(root)}: {target}")
    # Only an approved public reference belongs in future agent instructions.
    player = (root / "docs/player-reference.md").read_text(encoding="utf-8")
    if re.search(
        r"\b(?:mean|std|neutralize_base_damage|boiled_clear|heat_hazard)\b", player
    ):
        errors.append("Player reference contains internal effect terminology")
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    print(
        f"Repository checks passed: {len(markdown)} Markdown documents, {len(ingredients)} ingredients, {len(pairs)} interactions; English text, local links, generated-source parity, and player-reference boundary."
    )
    print(
        "Automated checks supplement manual review; they do not prove English prose quality, task balance, or runtime isolation."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
