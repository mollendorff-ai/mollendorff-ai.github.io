#!/usr/bin/env python3
"""What the Forge page, its twin and llms.txt say about Forge's own documents.

Usage: check-forge.py DIR, where DIR is a copy of Forge's main branch.
"""
import html
import re
import sys

forge = sys.argv[1]
EN, FR, LLMS = "about-forge/index.html", "fr/a-propos-de-forge/index.html", "llms.txt"
bad = 0


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def report(ok, good, wrong):
    global bad
    print(f"{good}: ok" if ok else wrong)
    bad |= not ok


def box(page):
    return html.unescape(re.search(r'<textarea class="prompt"[^>]*>(.*?)</textarea>', read(page), re.S)[1])


# The prompt for an AI is the one in Forge's README, word for word. The French
# one and llms.txt give the same two commands to install Forge.
section = re.search(r"^## Try it with your AI$(.*?)^## ", read(f"{forge}/README.md"), re.M | re.S)
prompt = section and re.search(r"```plaintext\n(.*?)```", section[1], re.S)
if not prompt:
    sys.exit("Forge's README gives no prompt for an AI")
prompt = prompt[1]
install = re.findall(r"^  ((?:curl|sh) .*)$", prompt, re.M)
if len(install) != 2:
    sys.exit(f"the prompt in Forge's README no longer has two install commands: {install}")
report(box(EN).split() == prompt.split(), f"{EN}: the README's prompt",
       f"{EN}: the prompt differs from the one in Forge's README")
for page, text in ((FR, box(FR)), (LLMS, read(LLMS))):
    lines = [line.strip() for line in text.splitlines()]
    report(all(command in lines for command in install), f"{page}: install lines",
           f"{page}: the install lines differ from the prompt in Forge's README")

# The number of tested prompts
count = len(re.findall(r"^## \d+\. ", read(f"{forge}/docs/PROMPTS.md"), re.M))
words = {5: ("Five", "Cinq"), 6: ("Six", "Six"), 7: ("Seven", "Sept"), 8: ("Eight", "Huit"),
         9: ("Nine", "Neuf"), 10: ("Ten", "Dix")}
en, fr = words.get(count, (str(count), str(count)))
for page, said in ((EN, f"{en} tested prompts"), (FR, f"{fr} requêtes testées"), (LLMS, f"{en} tested prompts")):
    report(said in read(page), f"{page}: {said}", f'{page} does not say "{said}"; Forge\'s PROMPTS.md has {count}')

# Which pipelines have been run. When one of these lines goes, read the guide
# again and correct both languages.
guide = read(f"{forge}/docs/WORKFLOWS.md")
for said in ("no one has yet run a whole one in production", "A person started it"):
    report(said in guide, f'Forge\'s workflows: "{said}"',
           f'Forge\'s WORKFLOWS.md no longer says "{said}": correct {EN} and {FR}')


# A link to a heading of one of Forge's documents leads to that heading
def anchors(path):
    try:
        headings = re.findall(r"^#+ (.*)$", read(f"{forge}/{path}"), re.M)
    except FileNotFoundError:
        return []
    return [re.sub(r"[^\w\- ]", "", h.strip().lower()).replace(" ", "-") for h in headings]


for page in ("index.html", "fr/index.html", EN, FR, LLMS):
    for path, name in re.findall(r"github\.com/mollendorff-ai/forge(?:/blob/main/([\w./-]+))?#([\w-]+)", read(page)):
        path = path or "README.md"
        report(name in anchors(path), f"{page}: {path}#{name}", f"{page}: Forge's {path} has no heading #{name}")

sys.exit(bad)
