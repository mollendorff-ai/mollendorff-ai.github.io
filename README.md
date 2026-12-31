# mollendorff-ai.github.io

The site of Möllendorff AI, the home of the Argonauts, a crew of humans and AI.
Served at <https://mollendorff.ai/>.

The home page, `index.html` in English and `fr/index.html` in Quebec French, presents the crew, its charter [The Oak](crew/The-Oak.md), [Agora](https://github.com/mollendorff-ai/agora) and the projects.
The page about [Forge](https://github.com/mollendorff-ai/forge) is `about-forge/` and `fr/a-propos-de-forge/`; [ADR 0004](docs/adr/0004-the-argonauts-first.md) says why it isn't at `/forge/`.
Each page has its styles inline, and the top bar links it to its twin in the other language.
The site runs no scripts, sets no cookies and loads nothing from other sites.
`llms.txt` sums up the home page and the Forge page, for an agent that reads it.

The Forge page gives a prompt to paste into an AI, the one in Forge's README.
The model shown at its top is a real one: saved as `shop.yaml`, `forge calculate shop.yaml` gives the numbers beside it.

`scripts/check-claims.sh` runs on every push and every Monday.
It runs `scripts/check-pages.py`, which holds the pages to the site's own rules: no scripts, nothing from other sites, the same numbers in both languages, and links that work.
It also checks the claims that can go stale, here and on the [organization page](https://github.com/mollendorff-ai), against the tools' own repositories: Forge's case count, prompt for an AI, install lines, tested prompts and number of MCP tools, which pipelines have been run, Ref's latest release, The Oak, and what Agora can't do yet.

`questions/` and `fr/questions/` hold five pages each (a job offer's stock options, the mortgage or a TFSA, a food truck's break-even, matching a rival's price cut, a settlement offer), a trial of Forge's roadmap item M-QUESTION-PAGES-TRIAL. Each page opens its model in Forge Studio from a link with the model after the `#`; the link is the gzipped file `examples/questions/*.yaml` of Forge, and `scripts/check-claims.sh` checks it is still the file on Forge's main branch, and that the figures written on the pages are what Forge's latest release gives for those models (`scripts/check-figures.py`). `sitemap.xml` lists every page. The pages have their styles inline and no scripts.

`img/card-argonauts.png` and `img/card-argonauts-fr.png` are the pictures shown when a home page is shared, and `img/card.png` when a Forge or question page is.
`img/studio-phone.jpg` is the top of Forge's `docs/images/studio-phone.png`, made smaller.

`fonts/` holds Marcellus and Alegreya Sans, each under the SIL Open Font License beside it.

The text and images are © Möllendorff AI, all rights reserved, except The Oak, which is a copy of Agora's and MIT or Apache-2.0 like it, and the fonts.
Forge itself is MIT or Apache-2.0, in its own repository.
