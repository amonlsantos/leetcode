#!/usr/bin/env python3
"""Sincroniza as submissões aceitas do LeetCode com este repositório.

Segue o formato da extensão LeetSync:
    <id>-<slug>/<slug>.<ext>
    <id>-<slug>/README.md   (enunciado do problema)

Para cada problema e linguagem, usa a submissão aceita mais recente. Arquivos
iguais ao que já está no repo são ignorados. Cada problema novo ou alterado
vira um commit com a data da submissão.

Variáveis de ambiente:
    LEETCODE_SESSION, LEETCODE_CSRF_TOKEN  (obrigatórias)
    DRY_RUN=1                              só mostra o que faria
"""
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

BASE = "https://leetcode.com"
ROOT = Path(__file__).resolve().parents[2]
DRY_RUN = os.environ.get("DRY_RUN") == "1"

EXT = {
    "python": "py", "python3": "py", "pythondata": "py", "pandas": "py",
    "typescript": "ts", "javascript": "js", "java": "java", "cpp": "cpp",
    "c": "c", "csharp": "cs", "golang": "go", "rust": "rs", "kotlin": "kt",
    "swift": "swift", "ruby": "rb", "scala": "scala", "php": "php",
    "dart": "dart", "elixir": "ex", "erlang": "erl", "racket": "rkt",
    "mysql": "sql", "mssql": "sql", "oraclesql": "sql", "postgresql": "sql",
    "bash": "sh",
}
BADGE = {"Easy": "brightgreen", "Medium": "orange", "Hard": "red"}


def env(name):
    value = os.environ.get(name, "").strip()
    if not value:
        sys.exit(f"Erro: variável {name} não definida.")
    return value


SESSION = env("LEETCODE_SESSION")
CSRF = env("LEETCODE_CSRF_TOKEN")
HEADERS = {
    "Cookie": f"LEETCODE_SESSION={SESSION}; csrftoken={CSRF}",
    "X-CSRFToken": CSRF,
    "Referer": BASE + "/",
    "Origin": BASE,
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) leetcode-sync",
    "Content-Type": "application/json",
}


def request(path, body=None, tries=4):
    data = json.dumps(body).encode() if body is not None else None
    for attempt in range(tries):
        req = urllib.request.Request(BASE + path, data=data, headers=HEADERS)
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                return json.load(resp)
        except urllib.error.HTTPError as e:
            if e.code in (401, 403):
                sys.exit(f"Erro {e.code}: cookies inválidos ou expirados. "
                         "Atualize LEETCODE_SESSION e LEETCODE_CSRF_TOKEN.")
            if attempt == tries - 1:
                raise
        except urllib.error.URLError:
            if attempt == tries - 1:
                raise
        time.sleep(2 ** attempt * 2)


def graphql(query, variables):
    result = request("/graphql/", {"query": query, "variables": variables})
    if result.get("errors"):
        raise RuntimeError(result["errors"])
    return result["data"]


def accepted_submissions():
    """Submissão aceita mais recente por (slug, linguagem)."""
    latest = {}
    offset, last_key = 0, ""
    while True:
        page = request(f"/api/submissions/?offset={offset}&limit=20&lastkey={last_key}")
        if "submissions_dump" not in page:
            sys.exit("Resposta inesperada da API (login falhou?): "
                     + json.dumps(page)[:300])
        for sub in page["submissions_dump"]:
            if sub.get("status_display") != "Accepted":
                continue
            key = (sub["title_slug"], sub["lang"])
            if key not in latest or sub["timestamp"] > latest[key]["timestamp"]:
                latest[key] = sub
        if not page.get("has_next"):
            break
        offset += 20
        last_key = page.get("last_key", "")
        time.sleep(1)
    return list(latest.values())


def submission_code(sub):
    if sub.get("code"):
        return sub["code"]
    data = graphql(
        "query($id: Int!) { submissionDetails(submissionId: $id) { code } }",
        {"id": int(sub["id"])},
    )
    return data["submissionDetails"]["code"]


def question(slug):
    data = graphql(
        """query($slug: String!) { question(titleSlug: $slug) {
             questionFrontendId title difficulty content } }""",
        {"slug": slug},
    )
    return data["question"]


def readme(q, slug):
    color = BADGE.get(q["difficulty"], "lightgrey")
    return (
        f'<h2><a href="{BASE}/problems/{slug}">{q["title"]}</a></h2> '
        f"<img src='https://img.shields.io/badge/Difficulty-{q['difficulty']}-{color}' "
        f"alt='Difficulty: {q['difficulty']}' /><hr>{q['content'] or ''}"
    )


def git(*args, env_extra=None):
    e = dict(os.environ, **(env_extra or {}))
    return subprocess.run(["git", *args], cwd=ROOT, check=True, env=e,
                          capture_output=True, text=True).stdout


def main():
    subs = sorted(accepted_submissions(), key=lambda s: s["timestamp"])
    print(f"{len(subs)} soluções aceitas encontradas.")
    questions, changed = {}, 0

    for sub in subs:
        slug, lang = sub["title_slug"], sub["lang"]
        ext = EXT.get(lang, lang)
        if slug not in questions:
            questions[slug] = question(slug)
            time.sleep(0.5)
        q = questions[slug]
        folder = ROOT / f"{q['questionFrontendId']}-{slug}"
        solution = folder / f"{slug}.{ext}"
        code = submission_code(sub)

        if solution.exists() and solution.read_text().strip() == code.strip():
            continue

        action = "Atualiza" if solution.exists() else "Adiciona"
        print(f"{action}: {folder.name}/{solution.name}")
        changed += 1
        if DRY_RUN:
            continue

        folder.mkdir(exist_ok=True)
        solution.write_text(code)
        paths = [str(solution.relative_to(ROOT))]
        readme_path = folder / "README.md"
        if not readme_path.exists():
            readme_path.write_text(readme(q, slug))
            paths.append(str(readme_path.relative_to(ROOT)))

        date = f"@{sub['timestamp']} +0000"
        git("add", *paths)
        git("commit", "-q", "-m", f"{q['title']} ({lang}) - LeetCode Sync",
            env_extra={"GIT_AUTHOR_DATE": date, "GIT_COMMITTER_DATE": date})

    print(f"{changed} arquivo(s) {'a sincronizar' if DRY_RUN else 'sincronizado(s)'}.")


if __name__ == "__main__":
    main()
