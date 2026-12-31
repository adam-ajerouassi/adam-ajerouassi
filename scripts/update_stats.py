"""Redraws stats.svg and languages.svg for the profile README.

Languages are measured on the lines that PROFILE_USER wrote (git blame), so
teammates' code is not counted. Needs only Python and git, no packages.
"""
import json, os, re, subprocess, sys, tempfile, urllib.request
from collections import Counter

USER = os.environ.get("PROFILE_USER", "adam-ajerouassi")
NAME = "Adam Ajerouassi"
TOKEN = os.environ.get("GITHUB_TOKEN", "")
# Always counted. Other public repos you own or commit to are found automatically.
ALWAYS = [
    "adam-ajerouassi/Hat-AKT26",
    "younesselhachimi/Online-BookStore",
    "Youssefbenhammouda/DBMS-IndexFive",
]
SKIP = {f"{USER}/{USER}".lower()}          # this profile repo

LANGS = {  # extension: (name, colour)
    ".java": ("Java", "#b07219"), ".py": ("Python", "#3572A5"), ".jl": ("Julia", "#a270ba"),
    ".cu": ("CUDA", "#76B900"), ".cuh": ("CUDA", "#76B900"), ".c": ("C", "#8a8a8a"),
    ".cpp": ("C++", "#f34b7d"), ".cc": ("C++", "#f34b7d"), ".hpp": ("C++", "#f34b7d"), ".h": ("C++", "#f34b7d"),
    ".sql": ("SQL", "#e38c00"), ".js": ("JavaScript", "#f1e05a"), ".jsx": ("JavaScript", "#f1e05a"),
    ".ts": ("TypeScript", "#3178c6"), ".tsx": ("TypeScript", "#3178c6"), ".html": ("HTML", "#e34c26"),
    ".css": ("CSS", "#663399"), ".sh": ("Shell", "#89e051"), ".slurm": ("Shell", "#89e051"),
    ".ps1": ("PowerShell", "#5391FE"), ".rs": ("Rust", "#dea584"), ".go": ("Go", "#00ADD8"),
    ".kt": ("Kotlin", "#A97BFF"), ".r": ("R", "#198CE7"), ".m": ("MATLAB", "#e16737"),
}
COLOUR = dict(LANGS.values())
GENERATED = re.compile(r"(^|/)(dist|build|node_modules|vendor|assets)/|\.min\.")


def api(url, body=None):
    req = urllib.request.Request(
        "https://api.github.com/" + url,
        data=json.dumps(body).encode() if body else None,
        headers={"Authorization": f"Bearer {TOKEN}", "Accept": "application/vnd.github+json", "User-Agent": USER},
    )
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def git(repo, *args):
    return subprocess.run(["git", "-C", repo, *args], capture_output=True, check=True).stdout.decode("utf8", "replace")


def account():
    """Numbers and repo list from GitHub."""
    q = """query($u:String!){user(login:$u){
      contributionsCollection{contributionCalendar{totalContributions}}
      pullRequests{totalCount}
      repositories(first:100,ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC){nodes{nameWithOwner}}
      repositoriesContributedTo(first:100,contributionTypes:[COMMIT],privacy:PUBLIC){nodes{nameWithOwner}}}}"""
    answer = api("graphql", {"query": q, "variables": {"u": USER}})
    if answer.get("errors"):
        raise RuntimeError(answer["errors"])
    u = answer["data"]["user"]
    commits = api(f"search/commits?q=author:{USER}&per_page=100&sort=author-date")
    emails = {c["commit"]["author"]["email"].lower() for c in commits["items"]}
    found = [n["nameWithOwner"] for k in ("repositories", "repositoriesContributedTo") for n in u[k]["nodes"]]
    repos = list({r.lower(): r for r in ALWAYS + found if r.lower() not in SKIP}.values())
    return {
        "commits": commits["total_count"],
        "year": u["contributionsCollection"]["contributionCalendar"]["totalContributions"],
        "prs": u["pullRequests"]["totalCount"],
    }, repos, emails


def my_lines(repo, path, emails):
    """The lines of one file that were last written by me."""
    out, mine = [], False
    for line in git(repo, "blame", "-w", "--line-porcelain", "HEAD", "--", path).split("\n"):
        if line.startswith("author-mail "):
            mail = line[13:-1].lower()
            mine = mail in emails or mail.endswith(f"{USER.lower()}@users.noreply.github.com")
        elif line.startswith("\t") and mine:
            out.append(line[1:])
    return out


def measure(repo, emails):
    """Characters I wrote in this repo, by language."""
    total = Counter()
    for path in git(repo, "ls-files", "-z").split("\0"):
        ext = os.path.splitext(path)[1].lower()
        if GENERATED.search(path) or (ext != ".ipynb" and ext not in LANGS):
            continue
        lines = my_lines(repo, path, emails)
        if ext != ".ipynb":
            total[LANGS[ext][0]] += sum(len(l) + 1 for l in lines)
            continue
        try:  # notebooks: count the code cells only, not text or outputs
            nb = json.load(open(os.path.join(repo, path), encoding="utf8"))
        except (ValueError, OSError):
            continue
        name = "Julia" if "julia" in json.dumps(nb.get("metadata", {})).lower() else "Python"
        code = set()
        for cell in nb.get("cells", []):
            if cell["cell_type"] == "code":
                s = cell["source"]
                code |= {x.rstrip("\n") for x in (s if isinstance(s, list) else s.splitlines()) if x.strip()}
        for l in lines:
            try:
                text = json.loads(l.strip().rstrip(","))
            except ValueError:
                continue
            if isinstance(text, str) and text.rstrip("\n") in code:
                total[name] += len(text)
    return total


# ---------------------------------------------------------------- drawing
FONT = """font-family="'Segoe UI',Ubuntu,'Helvetica Neue',Sans-Serif\""""
BG, TITLE, ICON, TEXT, BORDER = "#282a36", "#ff6e96", "#79dafa", "#f8f8f2", "#e4e2e2"
ICONS = {
    "commits": '<path d="m.427 1.927 1.215 1.215a8.002 8.002 0 1 1-1.6 5.685.75.75 0 1 1 1.493-.154 6.5 6.5 0 1 0 1.18-4.458l1.358 1.358A.25.25 0 0 1 3.896 6H.25A.25.25 0 0 1 0 5.75V2.104a.25.25 0 0 1 .427-.177ZM7.75 4a.75.75 0 0 1 .75.75v2.992l2.028.812a.75.75 0 0 1-.557 1.392l-2.5-1A.751.751 0 0 1 7 8.25v-3.5A.75.75 0 0 1 7.75 4Z"/>',
    "year": '<path d="M1.5 1.75V13.5h13.75a.75.75 0 0 1 0 1.5H.75a.75.75 0 0 1-.75-.75V1.75a.75.75 0 0 1 1.5 0Zm14.28 2.53-5.25 5.25a.75.75 0 0 1-1.06 0L7 7.06 4.28 9.78a.751.751 0 0 1-1.042-.018.751.751 0 0 1-.018-1.042l3.25-3.25a.75.75 0 0 1 1.06 0L10 7.94l4.72-4.72a.751.751 0 0 1 1.042.018.751.751 0 0 1 .018 1.042Z"/>',
    "prs": '<path d="M1.5 3.25a2.25 2.25 0 1 1 3 2.122v5.256a2.251 2.251 0 1 1-1.5 0V5.372A2.25 2.25 0 0 1 1.5 3.25Zm5.677-.177L9.573.677A.25.25 0 0 1 10 .854V2.5h1A2.5 2.5 0 0 1 13.5 5v5.628a2.251 2.251 0 1 1-1.5 0V5a1 1 0 0 0-1-1h-1v1.646a.25.25 0 0 1-.427.177L7.177 3.427a.25.25 0 0 1 0-.354ZM3.75 2.5a.75.75 0 1 0 0 1.5.75.75 0 0 0 0-1.5Zm0 9.5a.75.75 0 1 0 0 1.5.75.75 0 0 0 0-1.5Zm8.25.75a.75.75 0 1 0 1.5 0 .75.75 0 0 0-1.5 0Z"/>',
    "teams": '<path d="M2 2.5A2.5 2.5 0 0 1 4.5 0h8.75a.75.75 0 0 1 .75.75v12.5a.75.75 0 0 1-.75.75h-2.5a.75.75 0 0 1 0-1.5h1.75v-2h-8a1 1 0 0 0-.714 1.7.75.75 0 1 1-1.072 1.05A2.495 2.495 0 0 1 2 11.5Zm10.5-1h-8a1 1 0 0 0-1 1v6.708A2.486 2.486 0 0 1 4.5 9h8ZM5 12.25a.25.25 0 0 1 .25-.25h3.5a.25.25 0 0 1 .25.25v3.25a.25.25 0 0 1-.4.2l-1.45-1.087a.249.249 0 0 0-.3 0L5.4 15.7a.25.25 0 0 1-.4-.2Z"/>',
    "github": '<path d="M6.766 11.328c-2.063-.25-3.516-1.734-3.516-3.656 0-.781.281-1.625.75-2.188-.203-.515-.172-1.609.063-2.062.625-.078 1.468.25 1.968.703.594-.187 1.219-.281 1.985-.281.765 0 1.39.094 1.953.265.484-.437 1.344-.765 1.969-.687.218.422.25 1.515.046 2.047.5.593.766 1.39.766 2.203 0 1.922-1.453 3.375-3.547 3.64.531.344.89 1.094.89 1.954v1.625c0 .468.391.734.86.547C13.781 14.359 16 11.53 16 8.03 16 3.61 12.406 0 7.984 0 3.563 0 0 3.61 0 8.031a7.88 7.88 0 0 0 5.172 7.422c.422.156.828-.125.828-.547v-1.25c-.219.094-.5.156-.75.156-1.031 0-1.64-.562-2.078-1.609-.172-.422-.36-.672-.719-.719-.187-.015-.25-.093-.25-.187 0-.188.313-.328.625-.328.453 0 .844.281 1.25.86.313.452.64.655 1.031.655s.641-.14 1-.5c.266-.265.47-.5.657-.656"/>',
}


def card(w, h, title, body, label):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{label}">'
            f'<rect x=".5" y=".5" width="{w-1}" height="{h-1}" rx="4.5" fill="{BG}" stroke="{BORDER}"/>'
            f'<text x="25" y="35" {FONT} font-size="18" font-weight="600" fill="{TITLE}">{title}</text>{body}</svg>')


def stats_card(n):
    rows = [("commits", "Total Commits:"), ("year", "Contributions (1 year):"), ("prs", "Total PRs:"), ("teams", "Team Projects:")]
    b = ""
    for i, (k, label) in enumerate(rows):
        y = 72 + i * 30
        style = f'y="{y}" {FONT} font-size="14" font-weight="700" fill="{TEXT}"'
        b += (f'<g transform="translate(25 {y-13})" fill="{ICON}">{ICONS[k]}</g>'
              f'<text x="50" {style}>{label}</text><text x="230" {style}>{n[k]:,}</text>')
    b += (f'<circle cx="370" cy="108" r="42" fill="none" stroke="{TITLE}" stroke-width="6"/>'
          f'<g transform="translate(344 82) scale(3.25)" fill="{TEXT}">{ICONS["github"]}</g>')
    return card(450, 195, f"{NAME}'s GitHub Stats", b, f"{NAME} GitHub stats")


def languages_card(total):
    top = [(k, v) for k, v in total.most_common(8) if v]
    whole = sum(v for _, v in top)
    b, x = '<clipPath id="r"><rect x="25" y="55" width="325" height="8" rx="4"/></clipPath><g clip-path="url(#r)">', 25
    for k, v in top:
        w = 325 * v / whole
        b += f'<rect x="{x:.2f}" y="55" width="{w+.3:.2f}" height="8" fill="{COLOUR[k]}"/>'
        x += w
    b += "</g>"
    for i, (k, v) in enumerate(top):
        cx, y = 30 + (i % 2) * 165, 92 + (i // 2) * 27
        b += (f'<circle cx="{cx}" cy="{y-4}" r="5" fill="{COLOUR[k]}"/>'
              f'<text x="{cx+12}" y="{y}" {FONT} font-size="12.5" fill="{TEXT}">{k} {100*v/whole:.2f}%</text>')
    return card(375, 195, "Most Used Languages", b, "Most used languages: " + ", ".join(k for k, _ in top))


def main():
    numbers, repos, emails = account()
    total, teams = Counter(), 0
    with tempfile.TemporaryDirectory() as tmp:
        for i, name in enumerate(repos):
            folder = os.path.join(tmp, str(i))
            try:
                subprocess.run(["git", "clone", "-q", f"https://github.com/{name}.git", folder], check=True, timeout=300)
                mine = measure(folder, emails)
                people = {e for e in git(folder, "log", "--format=%ae").lower().split() if "[bot]" not in e} - emails
            except subprocess.SubprocessError as e:
                if name in ALWAYS:
                    raise                      # keep yesterday's cards rather than draw wrong ones
                print(f"skipped {name}: {e}")
                continue
            print(name, dict(mine))
            total += mine
            others = {p for p in people if not p.endswith(f"{USER.lower()}@users.noreply.github.com")}
            teams += bool(others and +mine)
    if not total:
        sys.exit("No lines found, cards left unchanged")
    numbers["teams"] = teams
    # both cards are written only once everything above has worked
    open("stats.svg", "w", encoding="utf8").write(stats_card(numbers))
    open("languages.svg", "w", encoding="utf8").write(languages_card(total))
    print(numbers)


if __name__ == "__main__":
    main()
