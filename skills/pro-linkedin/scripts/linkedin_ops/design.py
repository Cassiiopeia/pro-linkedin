"""design: a spec of real pictures > three plain banner directions and one tile per project (no painted art)
Spec: {"line", "lines"?, "color"?, "projects": [{"name", "title"?, "screens": [paths], "logo"?, "color"?, "live"?}]}"""
import json
import shutil
import sys
import tempfile
from pathlib import Path

from linkedin_ops import banner, banner_lines, design_html

RULES_FILE = Path(__file__).with_name("design_rules.json")


def load_rules() -> dict:
    return json.loads(RULES_FILE.read_text(encoding="utf-8"))


def validate_spec(spec: dict, rules: dict) -> list[str]:
    """Spec problems before any browser starts"""
    problems, line = [], str(spec.get("line", "")).strip()
    if not line:
        problems.append("line is empty (one short line about what the user does)")
    elif len(line.split()) > rules["max_line_words"] and not spec.get("lines"):
        problems.append(f"line has more than {rules['max_line_words']} words")
    if spec.get("lines") and " ".join(spec["lines"]).split() != line.split():
        problems.append("lines must be exactly the line, only broken differently")
    projects = spec.get("projects") or []
    if not projects:
        problems.append("projects is empty (at least one project with a real screen)")
    for project in projects:
        name = project.get("name") or "(no name)"
        if not project.get("screens"):
            problems.append(f"{name}: no screen; use a store screenshot or a site capture, never painted art")
        if len(str(project.get("title", "")).split()) > rules["max_title_words"]:
            problems.append(f"{name}: title has more than {rules['max_title_words']} words")
        for path in [*project.get("screens", []), *([project["logo"]] if project.get("logo") else [])]:
            if not Path(path).is_file():
                problems.append(f"{name}: picture not found: {path}")
    return problems


def _list_names(projects: list[dict], rules: dict) -> list[str]:
    """Live products first (name, where it is live)"""
    ordered = sorted(projects, key=lambda project: not project.get("live"))
    return [project["name"] for project in ordered[:rules["banner"]["max_list_names"]]]


def _shoot(page: str, work: Path, name: str, target: Path, size: tuple[int, int]) -> dict:
    """page > measured text box and a PNG of exactly `size`"""
    path = work / f"{name}.html"
    path.write_text(page, encoding="utf-8")
    measured = banner.measure(path, work / "profile")
    banner.chrome_run([f"--window-size={size[0]},{size[1]}", f"--virtual-time-budget={banner.MEASURE_BUDGET_MILLISECONDS}",
                       f"--screenshot={target}", path.as_uri()], work / "profile")
    if banner.png_size(target) != size:
        raise RuntimeError(f"{target.name} is not {size[0]}x{size[1]}")
    return measured


def build(spec: dict, out_folder: str) -> dict:
    """spec > checks > banner-<direction>.png x3 and tile-N.png"""
    rules, banner_rules = load_rules(), banner.load_rules()
    problems = validate_spec(spec, rules)
    if problems:
        return {"ok": False, "code": "bad_design_spec", "summary": "; ".join(problems), "problems": problems,
                "next": "fix the spec (real pictures only) and run `design` again"}
    lines = spec.get("lines") or banner_lines.choose_lines(spec["line"].strip(), banner_rules)
    out = Path(out_folder)
    out.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix="pro-linkedin-design-"))
    try:
        projects = spec["projects"]
        first_screens = [banner.image_data_uri(project["screens"][0]) for project in projects]
        banners = []
        for direction in rules["directions"]:
            single = [spec["line"].strip()] if direction == "list" else lines
            view = {**spec, "lines": single, "list_names": _list_names(projects, rules)}
            target = out / f"banner-{direction}.png"
            measured = _shoot(design_html.banner_page(direction, view, rules, banner_rules, first_screens), work, direction,
                              target, (banner_rules["width"], banner_rules["height"]))
            checks = banner.check_safe_zones(measured, banner_rules)
            banners.append({"direction": direction, "png": str(target), "failed": [c["name"] for c in checks if not c["passed"]]})
        tiles = []
        for number, project in enumerate(projects, 1):
            target = out / f"tile-{number}.png"
            screens = [banner.image_data_uri(path) for path in project["screens"]]
            logo = banner.image_data_uri(project["logo"]) if project.get("logo") else ""
            _shoot(design_html.tile_page(project, rules, banner_rules["font_family"], screens, logo), work, f"tile-{number}",
                   target, (rules["tile"]["width"], rules["tile"]["height"]))
            tiles.append({"project": project["name"], "png": str(target)})
    finally:
        shutil.rmtree(work, ignore_errors=True)
    unsafe = [item["direction"] for item in banners if item["failed"]]
    return {"ok": not unsafe, "code": "ok" if not unsafe else "banner_text_unsafe", "banners": banners, "tiles": tiles,
            "summary": f"{len(banners)} banners and {len(tiles)} tiles in {out}" + (f"; text unsafe: {', '.join(unsafe)}" if unsafe else ""),
            "next": "look at every picture (SKILL.md, the looks checklist), show the 3 banners, let the user pick"}


def design_command(args) -> dict:
    """design: spec JSON in, pictures out"""
    raw = sys.stdin.read() if args.input == "-" else open(args.input, encoding="utf-8").read()
    return build(json.loads(raw), args.out)
