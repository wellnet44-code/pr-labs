
import os
import shutil
import subprocess
from pathlib import Path

REPO = "https://github.com/wellnet44-code/pr-labs.git"
BRANCH = "feature/recipe"
SECOND_BRANCH = "feature/readme-update"
ROOT = Path(__file__).resolve().parent

def locate(name, paths):
    found = shutil.which(name)
    if found:
        return found
    for path in paths:
        if path.exists():
            return str(path)
    return None

GIT = locate("git", [Path("C:/Program Files/Git/cmd/git.exe")])
GH = locate("gh", [
    Path(os.environ.get("LOCALAPPDATA", "")) / "Programs/GitHub CLI/gh.exe",
    Path("C:/Program Files/GitHub CLI/gh.exe")
])

def command(program, *args, cwd=ROOT, optional=False):
    print("\n$", program, *args)
    result = subprocess.run(
        [str(program), *map(str, args)],
        cwd=cwd,
        text=True,
        encoding="utf-8",
        errors="replace"
    )
    if result.returncode and not optional:
        raise RuntimeError(f"Команда завершилась с ошибкой: {args}")
    return result.returncode == 0

def git(*args, optional=False):
    return command(GIT, *args, optional=optional)

def gh(*args, optional=False):
    return command(GH, *args, optional=optional)

def capture(program, *args):
    result = subprocess.run(
        [str(program), *args],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace"
    )
    if result.returncode:
        raise RuntimeError(result.stderr or "Ошибка команды")
    return result.stdout.strip()

def commit(message):
    git("add", "-A")
    git("commit", "-m", message, optional=True)

def create_issue(title, body):
    url = capture(
        GH, "issue", "create",
        "--title", title,
        "--body", body
    )
    print("ISSUE:", url)
    return url.rstrip("/").split("/")[-1]

def create_pr(title, body, draft=False):
    args = ["pr", "create", "--title", title, "--body", body]
    if draft:
        args.append("--draft")
    url = capture(GH, *args)
    print("PR:", url)
    return url.rstrip("/").split("/")[-1]

def make_branch(name, filename, content, messages):
    git("switch", "main")
    git("pull", "origin", "main")
    git("switch", "-c", name)

    file = ROOT / filename
    file.write_text(content, encoding="utf-8")
    commit(messages[0])

    with file.open("a", encoding="utf-8") as f:
        f.write("\nИзменение для второго коммита.\n")
    commit(messages[1])

    git("push", "-u", "origin", name)

def main():
    if not GIT or not GH:
        raise RuntimeError("Не найдены Git или GitHub CLI.")

    if not (ROOT / ".git").exists():
        raise RuntimeError("Положи ss.py внутрь клонированного репозитория.")

    gh("auth", "status")

    print("\n=== ПОДКЛЮЧЕНИЕ ===")
    remotes = capture(GIT, "remote")
    if "origin" not in remotes.split():
        git("remote", "add", "origin", REPO)

    git("fetch", "origin")
    git("switch", "main")
    git("pull", "origin", "main")

    print("\n=== ШАБЛОНЫ ===")
    folder = ROOT / ".github"
    folder.mkdir(exist_ok=True)

    (folder / "pull_request_template.md").write_text(
        """## Что изменено
- Описание изменений

## Зачем
- Цель изменений

## Проверка
- [ ] Проверено
- [ ] Ошибок нет
""",
        encoding="utf-8"
    )

    (folder / "CODEOWNERS").write_text(
        "* @wellnet44-code\n",
        encoding="utf-8"
    )

    commit("Add PR template and CODEOWNERS")
    git("push", "origin", "main")

    print("\n=== ISSUE ===")
    issue = create_issue(
        "Добавить любимый рецепт",
        "Создать рецепт и обновить README."
    )

    print("\n=== ПЕРВАЯ FEATURE-ВЕТКА ===")
    make_branch(
        BRANCH,
        "recipe.md",
        "# Любимый рецепт\n\nОписание рецепта.\n",
        ["Add recipe", "Update recipe"]
    )

    print("\n=== ПЕРВЫЙ DRAFT PR ===")
    pr1 = create_pr(
        "Добавить любимый рецепт",
        f"Closes #{issue}",
        True
    )

    gh("pr", "ready", pr1)

    print("\n=== ВТОРАЯ FEATURE-ВЕТКА ===")
    make_branch(
        SECOND_BRANCH,
        "about.md",
        "# О проекте\n\nУчебный проект PR Lab.\n",
        ["Add about page", "Update about page"]
    )

    print("\n=== ВТОРОЙ PR ===")
    pr2 = create_pr(
        "Добавить описание проекта",
        "Обновление документации."
    )

    print("\n=== ИСТОРИЯ ===")
    git("log", "--oneline", "--graph", "--decorate", "--all")

    print("\n=== СПИСОК PR ===")
    gh("pr", "list", "--state", "all")

    print("\n=== ISSUE ===")
    gh("issue", "list")

    print("\n=== СТАТУС ===")
    git("status")
    git("branch", "-a")

    print("\n=== АВТОМАТИЧЕСКАЯ ЧАСТЬ ЗАВЕРШЕНА ===")
    print("Первый PR:", pr1)
    print("Второй PR:", pr2)
    print("\nДля завершения практики нужны:")
    print("- Реальное ревью напарника.")
    print("- Ответы на комментарии и исправления.")
    print("- Разрешение возможных конфликтов.")
    print("- Одобрение и слияние PR.")
    print("- Удаление веток после слияния.")

if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print("\nОШИБКА:", error)

    input("\nНажми Enter для выхода...")
