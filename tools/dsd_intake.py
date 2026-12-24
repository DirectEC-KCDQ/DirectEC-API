#!/usr/bin/env python3
# SPDX-License-Identifier: LicenseRef-DirectEC-Proprietary
# Copyright (c) 2026 Spetnaz971. All rights reserved.
"""Receives the shaders players attach to an issue.

usage: dsd_intake.py take <event.json> <zip>
       dsd_intake.py verify <dsd> <spirv-val> <zip>
       dsd_intake.py answer <issue> <outcome> [report]

Players write what they want around their file. Each step says how it went in one word, the
output `outcome` of the workflow, and `answer` explains it in French in the issue. Everything in
the event was written by a stranger: only an address of a precise form is taken from it.
"""

import concurrent.futures
import datetime
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

LARGEST = 25 << 20
ATTACHMENT = re.compile(r"https://github\.com/user-attachments/files/[0-9]{1,15}/[A-Za-z0-9._-]{1,200}\.zip(?![\w.-])")
YOUNGEST = datetime.timedelta(days=30)

HOW = "Dans DirectEC : page du jeu, **Gérer les shaders**, puis **Envoyer à la bibliothèque**."
AGAIN = "Joins le fichier en réponse ici : la vérification reprendra toute seule."
ANSWERS = {
    "missing": (f"Il manque le fichier `.zip` de tes shaders.\n\n{HOW} {AGAIN}", True),
    "unavailable": (f"GitHub n'a pas donné ton fichier à la vérification : il n'est pas en cause.\n\n{AGAIN}", True),
    "damaged": (
        "Ce fichier n'est pas un export de DirectEC, ou il est abîmé. Rien n'a été publié.\n\n"
        f"Exporte à nouveau tes shaders, sans ouvrir ni modifier le `.zip`. {HOW} {AGAIN}",
        True,
    ),
    "shader": (f"Un shader de ce fichier n'est pas valide. Rien n'a été publié.\n\nExporte à nouveau tes shaders. {AGAIN}", True),
    "version": (f"Ce fichier vient d'une autre version de DirectEC. Mets l'application à jour, puis exporte à nouveau.\n\n{AGAIN}", True),
    "too-large": (f"Ce fichier dépasse 25 Mo. Exporte à nouveau tes shaders avec la dernière version de DirectEC.\n\n{AGAIN}", True),
    "young": (f"Pour protéger la bibliothèque, le compte GitHub doit avoir au moins {YOUNGEST.days} jours. Reviens à ce moment-là !", False),
    "failed": (f"La vérification s'est arrêtée avant la fin : ton fichier n'est pas en cause, et rien n'a été publié.\n\n{AGAIN}", True),
}


def attachments(text: str) -> list[str]:
    return list(dict.fromkeys(ATTACHMENT.findall(text)))


def is_young(created: str, now: datetime.datetime) -> bool:
    return now - datetime.datetime.fromisoformat(created) < YOUNGEST


def read(url: str, token: str | None = None) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": "DirectEC"})
    if token:
        request.add_unredirected_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(request, timeout=60) as answer:
        return answer.read(LARGEST + 1)


def patiently(action, pause: float = 5):
    for wait in (pause, pause * 3, None):
        try:
            return action()
        except (urllib.error.URLError, TimeoutError, ConnectionError) as error:
            print(error, file=sys.stderr)
            if wait is None:
                return None
            time.sleep(wait)


def take(event: dict, ask, download, now: datetime.datetime) -> tuple[str, bytes]:
    issue = ask(f"repos/{event['repository']['full_name']}/issues/{int(event['issue']['number'])}")
    if issue["state"] != "open":
        return "none", b""
    text = event["comment"]["body"] if "comment" in event else issue["body"]
    found = attachments(text or "")
    if not found:
        return ("missing" if event["action"] in ("opened", "reopened") else "none"), b""
    if is_young(ask(f"user/{int(issue['user']['id'])}")["created_at"], now):
        return "young", b""
    content = download(found[-1])
    if content is None:
        return "unavailable", b""
    return ("too-large", b"") if len(content) > LARGEST else ("ready", content)


def verify(dsd: str, validator: list[str], archive: str) -> str:
    with tempfile.TemporaryDirectory() as folder:
        check = subprocess.run([dsd, "check", archive, folder], stdout=subprocess.PIPE, text=True, check=False)
        if check.returncode != 0:
            word = check.stdout.strip()
            return word if word in ANSWERS else "failed"
        print(check.stdout, end="")

        def is_valid(shader: pathlib.Path) -> bool:
            command = [*validator, "--target-env", "vulkan1.4", "--scalar-block-layout", str(shader)]
            try:
                return subprocess.run(command, timeout=60, check=False).returncode == 0
            except subprocess.TimeoutExpired:
                return False

        with concurrent.futures.ThreadPoolExecutor(os.cpu_count()) as pool:
            return "ready" if all(pool.map(is_valid, pathlib.Path(folder).glob("*.spv"))) else "shader"


def thanks(report: dict) -> str:
    counted, published, known = (int(report[key]) for key in ("counted", "published", "known"))
    lines = [f"Merci, ton fichier est valide : {counted + published + known} shaders reçus.", ""]
    if published:
        lines.append(f"- **{published}** viennent d'être publiés pour tout le monde")
    if counted:
        lines.append(f"- **{counted}** attendent d'autres joueurs")
    if known:
        lines.append(f"- **{known}** étaient déjà dans la bibliothèque")
    lines += ["", "Un shader est publié quand trois joueurs ont envoyé exactement le même : personne ne peut en glisser un faux."]
    return "\n".join(lines)


def answer(outcome: str, report: str) -> tuple[str, str | None]:
    if outcome == "ready":
        return thanks(json.loads(report)), "completed"
    text, stays_open = ANSWERS.get(outcome, ANSWERS["failed"])
    return text, None if stays_open else "not planned"


def conclude(outcome: str) -> None:
    print(outcome)
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as output:
        output.write(f"outcome={outcome}\n")


def main(arguments: list[str]) -> int:
    match arguments:
        case ["take", event, archive]:
            token = os.environ["GH_TOKEN"]
            outcome, content = take(
                json.loads(pathlib.Path(event).read_text(encoding="utf-8")),
                lambda path: json.loads(read(f"https://api.github.com/{path}", token)),
                lambda url: patiently(lambda: read(url)),
                datetime.datetime.now(datetime.timezone.utc),
            )
            if outcome == "ready":
                pathlib.Path(archive).write_bytes(content)
            conclude(outcome)
        case ["verify", dsd, validator, archive]:
            conclude(verify(dsd, [validator], archive))
        case ["answer", issue, outcome, *report]:
            text, reason = answer(outcome, *(report or [""]))
            subprocess.run(["gh", "issue", "comment", issue, "--body-file", "-"], input=text, text=True, encoding="utf-8", check=True)
            if reason:
                subprocess.run(["gh", "issue", "close", issue, "--reason", reason], check=True)
        case _:
            print(__doc__, file=sys.stderr)
            return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
