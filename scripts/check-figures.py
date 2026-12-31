#!/usr/bin/env python3
"""The figures on the question pages are what Forge gives for their models.

Usage: check-figures.py FORGE_BINARY

Each model is fetched from Forge's main branch and run with the Forge binary
given. Every sentence below that holds a figure must be on its page, with the
figure Forge gives; where the page has the sentence more than once (the two
descriptions), every copy must.

Simulated figures need no tolerance: each model fixes its seed (2026) and its
sampling, so a run gives the same draws every time. They are compared at the
precision the page writes them. A Forge release that draws differently fails
this check, as it should: the page no longer says what Forge gives.
"""

import html
import json
import pathlib
import re
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
MODELS = "https://raw.githubusercontent.com/mollendorff-ai/forge/main/examples/questions/"


def forge(*args):
    run = subprocess.run([FORGE, *args], cwd=WORK, capture_output=True, text=True)
    if run.returncode:
        sys.exit(f"forge {' '.join(args)} failed:\n{run.stdout}{run.stderr}")
    return run.stdout


def model(name):
    # curl retries what is passing (a 429 or a 503); a missing file fails at once
    text = subprocess.run(
        ["curl", "-fsSL", "--retry", "3", MODELS + name], check=True, capture_output=True
    ).stdout.decode()
    (WORK / name).write_text(text, encoding="utf-8")
    return text


def simulate(name):
    forge("simulate", name, "-o", "out.json")
    return json.loads((WORK / "out.json").read_text())["monte_carlo_results"]["outputs"]


def scalars(*args):
    return {k: float(v) for k, v in re.findall(r"^\s+([\w.]+) = (-?[\d.]+)\s*$", forge("calculate", *args), re.M)}


def find(pattern, text):
    found = re.search(pattern, text)
    if not found:
        sys.exit(f"cannot read {pattern!r} from Forge's output or model")
    return float(found.group(1))


def figures():
    """Every figure as name: (number, decimals)."""
    f = {}

    def put(name, number, decimals=0):
        f[name] = (number, decimals)

    # The job offer
    job = model("job_offer.yaml")
    plan = scalars("job_offer.yaml", "--plan")
    out = simulate("job_offer.yaml")
    value = out["result.options_value"]
    ahead = out["result.options_ahead"]
    (WORK / "worst.yaml").write_text(
        job + "\nscenarios:\n  most_dilution:\n    scalars:\n"
        "      company.exit_value: 300000000\n      company.dilution: 0.50\n",
        encoding="utf-8",
    )
    put("recruiter", plan["result.options_value"])
    put("given_up", plan["result.salary_given_up"])
    put("job_mean", value["mean"])
    put("mean_over_salary", round(ahead["mean"], -2))
    put("nothing", 100 - 100 * value["thresholds"]["> 0"])
    put("something", 100 * value["thresholds"]["> 0"])
    put("median", value["median"])
    put("least_ahead", scalars("worst.yaml", "--scenario", "most_dilution")["result.options_ahead"])
    put("most_ahead", round(ahead["max"], -5))
    put("luckiest", value["max"])
    # The page asks how rare the good sale must be for the salary to win on
    # average, which makes sense only while the options do
    if ahead["mean"] <= 0:
        sys.exit("job_offer.yaml: the options no longer win on average: correct what the two pages say to try")

    # The mortgage or the TFSA
    # The page names the spread of the fund's return as something to change
    find(r"MC\.Normal\(0\.06, (0\.05)\)", model("mortgage_or_tfsa.yaml"))
    plan = scalars("mortgage_or_tfsa.yaml", "--plan")
    out = simulate("mortgage_or_tfsa.yaml")["after.tfsa_ahead"]
    put("paid_in", plan["after.paid_in"])
    put("yearly_cost", 100 * plan["mortgage.yearly_cost"], 2)
    put("lower_by", plan["after.mortgage_lower_by"])
    put("tfsa_worth", plan["after.tfsa_worth"])
    put("tfsa_ahead", plan["after.tfsa_ahead"])
    put("ahead_mean", out["mean"])
    put("fund_wins", 100 * out["thresholds"]["> 0"])
    put("fund_loses", 100 - round(100 * out["thresholds"]["> 0"]))
    put("far_behind", 100 * out["thresholds"]["< -5000"])
    put("far_ahead", 100 * out["thresholds"]["> 10000"])
    put("bad_tenth", -out["percentiles"]["p10"])
    put("good_tenth", out["percentiles"]["p90"])
    put("bad_tenth_round", round(-out["percentiles"]["p10"], -2))
    put("good_tenth_round", round(out["percentiles"]["p90"], -2))

    # The food truck
    model("food_truck.yaml")
    plan = scalars("food_truck.yaml", "--plan")
    out = simulate("food_truck.yaml")["season.profit"]
    put("per_meal", plan["season.margin_per_meal"], 3)
    put("days_out", plan["season.days_out"])
    put("costs", plan["season.costs"])
    put("at_plan", -plan["season.profit"])
    put("loses_about", round(-out["mean"], -2))
    put("average_loss", -out["mean"])
    put("make_money", 100 * out["thresholds"]["> 0"])
    put("lose_money", 100 - round(100 * out["thresholds"]["> 0"]))
    put("truck_bad", -out["percentiles"]["p10"])
    put("truck_good", out["percentiles"]["p90"])
    even = find(
        r"meals_per_day = ([\d.]+)",
        forge("break-even", "food_truck.yaml", "--plan", "--output", "season.profit",
              "--vary", "meals_per_day", "--min", "20", "--max", "150"),
    )
    put("break_even", even, 2)
    put("break_even_1", even, 1)
    put("nine_in_ten", find(
        r"truck\.meals_per_day = ([\d.]+)",
        forge("simulate", "food_truck.yaml", "--seek", "P(season.profit > 0) = 0.9",
              "--vary", "meals_per_day", "--min", "20", "--max", "150"),
    ), 1)

    # The price cut
    model("price_cut.yaml")
    plan = scalars("price_cut.yaml", "--plan")
    out = simulate("price_cut.yaml")
    put("both_hold", plan["month.both_hold"])
    put("both_cut", plan["month.both_cut"])
    put("cut_alone", plan["month.i_cut_alone"])
    put("hold_alone", plan["month.i_hold_alone"])
    put("leave", 100 * plan["shop.leave_share"])
    put("stay", 100 - 100 * plan["shop.leave_share"])
    put("gain", plan["answer.matching_gains"])
    put("threshold", 100 * plan["answer.match_pays_above"])
    put("war_above", 100 * plan["answer.war_above"], 1)
    put("war_cost", plan["answer.war_costs"])
    put("match_pays", 100 * out["answer.matching_gains"]["thresholds"]["> 0"])
    put("first_pays", 100 * out["answer.cutting_first_gains"]["thresholds"]["> 0"])
    put("two_outcomes", 100 * out["answer.equilibria"]["thresholds"]["> 1"])

    # The settlement
    text = model("settlement.yaml")
    forge("decision-tree", "settlement.yaml", "-o", "tree.json")
    tree = json.loads((WORK / "tree.json").read_text())["node_results"]
    offer = tree["root"]["branch_values"]["accept"]
    win = tree["verdict"]["branch_values"]["win"]
    lose = tree["verdict"]["branch_values"]["lose"]
    better = tree["second_offer"]["branch_values"]["better_offer"]
    first = find(r"refuse:\s*\n\s+cost: (\d+)", text)
    trial = find(r"the_court_door:(?s:.*?)trial:\s*\n\s+cost: (\d+)", text)
    p_better = find(r"better_offer:\s*\n\s+probability: ([\d.]+)", text)
    p_win = find(r"win:\s*\n\s+probability: ([\d.]+)", text)
    turning = find(
        r'At "root": choose "accept" up to ([\d.]+)%',
        forge("decision-tree", "settlement.yaml", "--vary", "verdict.win"),
    )
    put("offer", offer)
    put("refuse", tree["root"]["branch_values"]["refuse"])
    put("trial_alone", tree["the_court_door"]["branch_values"]["trial"])
    put("second_offer", better)
    put("first_cost", first)
    put("trial_cost", trial)
    put("claim", win)
    put("other_side", -lose)
    put("turning", turning, 1)
    put("turning_round", round(turning))
    put("margin_at_60", offer - tree["root"]["branch_values"]["refuse"])
    put("win_ends", win - first - trial)
    put("better_ends", better - first)
    put("lose_ends", -(lose - first - trial))
    put("p_win", 100 * p_win)
    put("p_win_10", 10 * p_win)
    put("p_better_10", 10 * p_better)
    put("p_win_trial", 100 * (1 - p_better) * p_win)
    put("p_better", 100 * p_better)
    put("p_lose_trial", 100 * (1 - p_better) * (1 - p_win))
    put("turning_needs", first + offer)
    return f


def written(number, decimals, french):
    text = f"{number:,.{decimals}f}"
    if french:
        text = text.replace(",", " ").replace(".", ",")
    return text


def page_text(path):
    """What a reader sees, with the descriptions, on one line."""
    source = (ROOT / path).read_text(encoding="utf-8")
    meta = re.findall(r'<meta [^>]*content="([^"]*)"', source)
    body = re.sub(r"<(style|head|script)\b.*?</\1>", " ", source, flags=re.S)
    body = re.sub(r"</t[dh]>", " | ", body)
    body = re.sub(r"</(p|li|h\d|tr|caption|div|pre)>", " ", body)
    body = re.sub(r"<[^>]+>", "", body)
    return " ".join(html.unescape(" ".join(meta + [body])).split())


# Each sentence holds its figures as {name}
PAGES = {
    "questions/index.html": [
        "the options are worth {recruiter}. In {nothing} futures out of 100",
        "ends ahead by {tfsa_ahead}, but it is ahead in only {fund_wins} futures",
        "{break_even_1} meals a day if the season goes to plan, but at that figure the truck makes money in only {make_money} seasons",
        "matching pays in {match_pays} futures out of 100",
        "Take the {offer}: refusing is worth {refuse} on average, and only wins above a {turning}% chance",
    ],
    "fr/questions/index.html": [
        "les options valent {recruiter}. Dans {nothing} futurs sur 100",
        "l’emporte de {tfsa_ahead}, mais il gagne dans seulement {fund_wins} futurs",
        "{break_even_1} repas par jour si la saison se déroule comme prévu, mais à ce rythme, le camion gagne de l’argent dans seulement {make_money} saisons",
        "suivre paie dans {match_pays} futurs sur 100",
        "Acceptez les {offer} : refuser vaut {refuse} en moyenne, et n’est avantageux qu’au-delà de {turning} % de chances",
    ],
    "questions/salary-or-stock-options/index.html": [
        "By the recruiter’s story they are worth {recruiter}. Simulated, they are worth nothing in {nothing} futures",
        "the options are worth {recruiter} against the {given_up} of pay",
        "{nothing} in 100futures in which the options are worth nothing, and the {given_up} of salary",
        "the options are worth {job_mean} on average, only about {mean_over_salary} more",
        "in {nothing} futures out of 100 you are {given_up} behind, and in the other {something} you are ahead by {least_ahead} or more, in the luckiest by about {most_ahead}.",
        "Options, by the recruiter’s story (a sale at 300 million) | {recruiter} |",
        "Salary given up, four years | {given_up} |",
        "Options, average of 10,000 simulated futures | {job_mean} |",
        "Options, the usual future (the median) | {median} |",
        "Futures in which the options are worth anything | {something}% |",
        "Luckiest of 10,000 futures | {luckiest} |",
    ],
    "fr/questions/salaire-ou-options/index.html": [
        "Selon le recruteur, elles valent {recruiter}. Simulées, elles ne valent rien dans {nothing} futurs",
        "les options valent {recruiter} contre les {given_up} de salaire",
        "{nothing} sur 100futurs où les options ne valent rien et où les {given_up} de salaire",
        "les options valent {job_mean} en moyenne, soit seulement environ {mean_over_salary} de plus",
        "dans {nothing} futurs sur 100, vous perdez {given_up}, et dans les {something} autres, vous gagnez au moins {least_ahead}, et environ {most_ahead} dans le plus chanceux",
        "Options, selon le recruteur (une vente à 300 millions) | {recruiter} |",
        "Salaire abandonné, quatre ans | {given_up} |",
        "Options, moyenne de 10 000 futurs simulés | {job_mean} |",
        "Options, le futur habituel (la médiane) | {median} |",
        "Futurs où les options valent quelque chose | {something} % |",
        "Le plus chanceux de 10 000 futurs | {luckiest} |",
    ],
    "questions/mortgage-or-tfsa/index.html": [
        "the fund is ahead in {fund_wins} futures out of 100",
        "the TFSA ends {tfsa_ahead} ahead of paying down",
        "The fund wins in {fund_wins} futures out of 100 and loses in {fund_loses},",
        "{fund_wins} in 100futures in which the TFSA ends ahead of the mortgage. In the other {fund_loses},",
        "for ten years, {paid_in} in all",
        "the true yearly cost is {yearly_cost}%",
        "the TFSA ends with {tfsa_worth} and the mortgage is {lower_by} lower, so the TFSA is ahead by {tfsa_ahead}.",
        "from about {bad_tenth_round} behind in a bad tenth of them (−{bad_tenth}) to {good_tenth_round} ahead",
        "a risk-free investment at {yearly_cost}%",
        "Paid in | {paid_in} |",
        "Mortgage lower by, certain | {lower_by} |",
        "TFSA at a 6% return | {tfsa_worth} |",
        "TFSA ahead, at a 6% return | {tfsa_ahead} |",
        "TFSA ahead, average of 10,000 futures | {ahead_mean} |",
        "Futures in which the TFSA is ahead | {fund_wins}% |",
        "TFSA more than 5,000 behind | {far_behind}% |",
        "TFSA ahead by more than 10,000 | {far_ahead}% |",
        "A bad tenth of futures: behind by | {bad_tenth} |",
        "A good tenth of futures: ahead by | {good_tenth} |",
    ],
    "fr/questions/hypotheque-ou-celi/index.html": [
        "le fonds gagne dans {fund_wins} futurs sur 100. Ouvrez",
        "le CELI rapporte {tfsa_ahead} de plus que le remboursement",
        "Le fonds gagne dans {fund_wins} futurs sur 100 et perd dans {fund_loses},",
        "{fund_wins} sur 100futurs où le CELI l’emporte sur l’hypothèque. Dans les {fund_loses} autres",
        "pendant dix ans, {paid_in} en tout",
        "le vrai coût annuel est de {yearly_cost} %",
        "le CELI vaut {tfsa_worth} et l’hypothèque est plus basse de {lower_by} : le CELI l’emporte de {tfsa_ahead}.",
        "d’un manque à gagner d’environ {bad_tenth_round} dans un mauvais dixième (−{bad_tenth}) à un avantage de {good_tenth_round}",
        "un placement sans risque à {yearly_cost} %",
        "Versé | {paid_in} |",
        "Réduction certaine de l’hypothèque | {lower_by} |",
        "CELI à un rendement de 6 % | {tfsa_worth} |",
        "Avantage du CELI, à un rendement de 6 % | {tfsa_ahead} |",
        "Avantage du CELI, moyenne de 10 000 futurs | {ahead_mean} |",
        "Futurs où le CELI l’emporte | {fund_wins} % |",
        "CELI perdant par plus de 5 000 | {far_behind} % |",
        "CELI gagnant par plus de 10 000 | {far_ahead} % |",
        "Un mauvais dixième des futurs : manque à gagner de | {bad_tenth} |",
        "Un bon dixième des futurs : avantage de | {good_tenth} |",
    ],
    "questions/food-truck-break-even/index.html": [
        "but loses money in {lose_money} seasons out of 100 at that figure. Nine seasons in ten need {nine_in_ten}.",
        "makes money in only {make_money} seasons out of 100. To make nine seasons in ten profitable it needs about {nine_in_ten} a day",
        "{make_money} in 100seasons that make money",
        "each meal leaves {per_meal}.",
        "the truck is out {days_out} days and the costs are {costs}, so the break-even is {break_even} meals",
        "loses about {loses_about}, and only {make_money} seasons in 100",
        "the truck must plan for {nine_in_ten} meals a day",
        "Break-even, if the season goes to plan | {break_even} meals a day |",
        "Season’s result at 55 meals a day, at plan | −{at_plan} |",
        "Season’s result at 55 meals a day, average | −{average_loss} |",
        "Seasons that make money at 55 meals a day | {make_money}% |",
        "A bad tenth of seasons: result | −{truck_bad} |",
        "A good tenth of seasons: result | {truck_good} |",
        "Meals a day for 9 profitable seasons in 10 | {nine_in_ten} |",
        "command finds the {nine_in_ten}.",
    ],
    "fr/questions/camion-de-rue-seuil-de-rentabilite/index.html": [
        "mais perd de l’argent dans {lose_money} saisons sur 100 à ce rythme. Neuf saisons sur dix demandent {nine_in_ten}.",
        "gagne de l’argent dans seulement {make_money} saisons sur 100. Pour que neuf saisons sur dix soient rentables, il en faut environ {nine_in_ten} par jour",
        "{make_money} sur 100saisons rentables",
        "chaque repas laisse {per_meal}.",
        "le camion sort {days_out} jours et les coûts sont de {costs}, donc le seuil est de {break_even} repas",
        "perd environ {loses_about}, et seulement {make_money} saisons sur 100",
        "le camion doit viser {nine_in_ten} repas par jour",
        "Seuil de rentabilité, si la saison se déroule comme prévu | {break_even} repas par jour |",
        "Résultat de la saison à 55 repas par jour, selon le plan | −{at_plan} |",
        "Résultat de la saison à 55 repas par jour, en moyenne | −{average_loss} |",
        "Saisons rentables à 55 repas par jour | {make_money} % |",
        "Un mauvais dixième des saisons : résultat | −{truck_bad} |",
        "Un bon dixième des saisons : résultat | {truck_good} |",
        "Repas par jour pour 9 saisons rentables sur 10 | {nine_in_ten} |",
        "trouve les {nine_in_ten}.",
    ],
    "questions/match-a-price-cut/index.html": [
        "matching pays in {match_pays} futures out of 100. Open",
        "both shops end up {war_cost} a month poorer",
        "{match_pays} in 100futures in which matching pays",
        "By this plan, {leave}% of them.",
        "Matching earns {both_cut} a month. Holding earns {hold_alone} (you keep {stay}% of the customers",
        "So at {leave}%, matching earns {gain} a month more",
        "both hold at {both_hold} each, or both cut at {both_cut} each",
        "each earns {war_cost} a month less",
        "matching pays in {match_pays} of 100, being the first to cut would pay in {first_pays}, and the street has two stable outcomes in {two_outcomes}.",
        "Both hold the price | {both_hold} |",
        "Both cut | {both_cut} |",
        "I cut, the rival holds ({leave}% of its customers come) | {cut_alone} |",
        "I hold, the rival cuts ({leave}% of mine leave) | {hold_alone} |",
        "Matching earns over holding, at {leave}% | {gain} |",
        "Matching pays above this share of customers leaving | {threshold}% |",
        "A price war is certain above this share | {war_above}% |",
        "Cost of a price war, each shop, a month | {war_cost} |",
        "Futures in which matching pays (share unknown) | {match_pays}% |",
    ],
    "fr/questions/suivre-une-baisse-de-prix/index.html": [
        "suivre paie dans {match_pays} futurs sur 100. Ouvrez",
        "les deux commerces gagnent chacun {war_cost} de moins par mois",
        "{match_pays} sur 100futurs où suivre paie",
        "Selon ce plan, {leave} % d’entre eux.",
        "Suivre rapporte {both_cut} par mois. Garder son prix rapporte {hold_alone} (vous gardez {stay} % des clients",
        "À {leave} %, suivre rapporte donc {gain} de plus par mois",
        "les deux gardent leur prix à {both_hold} chacun, ou les deux baissent à {both_cut} chacun",
        "chacun gagne {war_cost} de moins par mois",
        "suivre paie dans {match_pays} sur 100, être le premier à baisser paierait dans {first_pays}, et la rue a deux issues stables dans {two_outcomes}.",
        "Les deux gardent leur prix | {both_hold} |",
        "Les deux baissent | {both_cut} |",
        "Je baisse, le concurrent garde ({leave} % de ses clients viennent) | {cut_alone} |",
        "Je garde, le concurrent baisse ({leave} % des miens partent) | {hold_alone} |",
        "Suivre rapporte de plus que garder, à {leave} % | {gain} |",
        "Suivre paie au-delà de cette part de départs | {threshold} % |",
        "Une guerre de prix est certaine au-delà de cette part | {war_above} % |",
        "Coût d’une guerre de prix, chaque commerce, par mois | {war_cost} |",
        "Futurs où suivre paie (part inconnue) | {match_pays} % |",
    ],
    "questions/settle-or-go-to-court/index.html": [
        "A {offer} offer against a {claim} claim you win {p_win_10} times in 10: take the offer. Refusing is worth {refuse}, and only wins above a {turning}% chance",
        "Take the {offer}. A trial alone would be worth {trial_alone} on average, which is more than the offer, but you spend {first_cost} before you get there, and refusing is worth only {refuse}. You should refuse only if you are more than {turning} in 100 sure to win, and this claim is {p_win}.",
        "{turning} in 100the chance of winning",
        "The other side offers {offer} today. Your claim is for {claim}, and your lawyer thinks you win {p_win_10} times in 10. Refusing costs {first_cost} of the lawyer’s work before the trial. In {p_better_10} cases in 10 the other side then offers {second_offer},",
        "which costs {trial_cost} more, and if you lose you pay {other_side} of",
        "In {p_win_trial} cases in 100 you win the trial and end {win_ends} ahead. In {p_better} you get the better offer and end {better_ends} ahead (the {second_offer}, less the {first_cost} already spent). In {p_lose_trial} you lose the trial and end {lose_ends} behind. The average is {refuse}: less than the {offer} you",
        "a chance of winning of {turning} in 100",
        "going to trial is worth {turning_needs} or more",
        "At {p_win} the offer wins by {margin_at_60};",
        "above or below {turning_round} in 100",
        "Take the offer | {offer} |",
        "Refuse: on average | {refuse} |",
        "Refuse: win the trial ({p_win_trial} in 100) | {win_ends} |",
        "Refuse: the better offer ({p_better} in 100) | {better_ends} |",
        "Refuse: lose the trial ({p_lose_trial} in 100) | −{lose_ends} |",
        "Go to trial alone, from the court door | {trial_alone} |",
        "Chance of winning above which refusing wins | {turning}% |",
        "after you have spent the {first_cost} and is final",
    ],
    "fr/questions/regler-ou-aller-en-proces/index.html": [
        "Une offre de {offer} contre une réclamation de {claim} que vous gagnez {p_win_10} fois sur 10 : acceptez l’offre. Refuser vaut {refuse}, et n’est avantageux qu’au-delà de {turning} % de chances",
        "Acceptez les {offer}. Un procès à lui seul vaudrait {trial_alone} en moyenne, ce qui est plus que l’offre, mais vous dépensez {first_cost} avant d’y arriver, et refuser ne vaut que {refuse}. Ne refusez que si vos chances de gagner dépassent {turning} sur 100; ici, elles sont de {p_win}.",
        "{turning} sur 100la probabilité de gagner",
        "L’autre partie offre {offer} aujourd’hui. Votre réclamation est de {claim}, et votre avocat pense que vous gagnez {p_win_10} fois sur 10. Refuser coûte {first_cost} de travail d’avocat avant le procès. Dans {p_better_10} cas sur 10, l’autre partie offre alors {second_offer},",
        "ce qui coûte {trial_cost} de plus, et si vous perdez, vous payez {other_side} de frais",
        "Dans {p_win_trial} cas sur 100, vous gagnez le procès et finissez avec {win_ends} de plus. Dans {p_better}, vous obtenez la meilleure offre et finissez avec {better_ends} de plus (les {second_offer}, moins les {first_cost} déjà dépensés). Dans {p_lose_trial}, vous perdez le procès et finissez avec {lose_ends} de moins. La moyenne est de {refuse} : moins que les {offer} que",
        "une probabilité de gagner de {turning} sur 100",
        "aller en procès vaut {turning_needs} ou plus",
        "À {p_win}, l’offre l’emporte de {margin_at_60};",
        "à quelle distance de {turning_round} sur 100",
        "Accepter l’offre | {offer} |",
        "Refuser : en moyenne | {refuse} |",
        "Refuser : gagner le procès ({p_win_trial} sur 100) | {win_ends} |",
        "Refuser : la meilleure offre ({p_better} sur 100) | {better_ends} |",
        "Refuser : perdre le procès ({p_lose_trial} sur 100) | −{lose_ends} |",
        "Le procès seul, une fois à la porte du tribunal | {trial_alone} |",
        "Probabilité de gagner au-delà de laquelle refuser l’emporte | {turning} % |",
        "vient après les {first_cost} dépensés",
    ],
}


def check(f, path, sentences):
    french = path.startswith("fr/")
    number = r"\d+(?: \d{3})*(?:,\d+)?" if french else r"\d+(?:,\d{3})*(?:\.\d+)?"
    text = page_text(path)
    bad = 0
    for sentence in sentences:
        parts = re.split(r"\{(\w+)\}", sentence)
        names = parts[1::2]
        pattern = re.escape(parts[0]) + "".join(
            f"({number})" + re.escape(after) for after in parts[2::2]
        )
        found = list(re.finditer(pattern, text))
        if not found:
            print(f"{path}: not found, so its figures are unchecked: {sentence!r}")
            bad += 1
        for match in found:
            for name, got in zip(names, match.groups()):
                want = written(*f[name], french)
                if got != want:
                    print(f"{path}: {name} is written {got}, Forge gives {want}, in {sentence!r}")
                    bad += 1
    if not bad:
        print(f"{path}: {len(sentences)} sentences with Forge's figures: ok")
    return bad


FORGE = str(pathlib.Path(sys.argv[1]).resolve())
with tempfile.TemporaryDirectory() as tmp:
    WORK = pathlib.Path(tmp)
    values = figures()
    wrong = sum(check(values, path, sentences) for path, sentences in PAGES.items())
    listed = {p.relative_to(ROOT).as_posix() for d in ("questions", "fr/questions") for p in (ROOT / d).rglob("index.html")}
    for path in sorted(listed - PAGES.keys()):
        print(f"{path}: a question page with no figures listed in {__file__}")
        wrong += 1
sys.exit(1 if wrong else 0)
