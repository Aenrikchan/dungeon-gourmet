# Ingredient catalogue and hidden rules

Version: content draft 0.2. Contains exactly 20 fictional ingredients and 10 proposed pair interactions. Audience: developers and researchers only. Do not place this document in an experimental agent's workspace or prompt.

The user requested this catalogue; all new names, thresholds, distributions, and recipes below are authored proposals awaiting review/playtesting. They are not implemented or empirically balanced. These fictional rules are unrelated to real-world food safety.

## Reading the parameters

N means nutrition added to satiety; D means food damage deducted from health. Values are mean±standard deviation of a normal draw. Each component's N and D are drawn only when eaten, clipped individually at zero, then summed across components. No upper effect cap is added. State ceilings/floors still apply. 0±0 is exactly zero and consumes no RNG.

One full portion of each input is used. No fractional ratios, standalone mix action, or third source portion exists. A dish may be reprocessed without adding ingredients. Pair effects happen after component processing, before eating-time sampling.

## Proposed rule conventions

These conventions make the draft executable in principle; they remain content-design proposals until reviewed.

- Durations are single-operation durations, not cumulative totals: boil(5) twice does not satisfy boil>=10.
- Flags latch when triggered. Earlier processing survives in the component history. Operations not listed for an ingredient leave its flags unchanged, but still consume game time.
- A flag marked harmful is irreversible within that component. Later processing does not erase it unless a named rule explicitly does so.
- A component has one active N/D parameter pair, selected by the priority stated in its entry. Harmful flags take precedence over ordinary preparation flags unless specified otherwise.
- A pair clearance flag applies only to the named base hazard. It removes that hazard's D by setting mean=std=0. It does not remove heat-created hazards or alter N unless explicitly stated.
- Pair clearance persists through reprocessing. Newly generated hazards remain possible. Repeated clearance does not accumulate numerical reductions.
- Input order has no effect on a pair rule. Both ingredients must be present during the specified operation; a qualifying operation performed separately does not trigger the pair rule.
- Where a pair involves a neutralizer, that neutralizer's own nutrition and damage are still evaluated normally. It is never consumed for free.
- Multiple listed pair effects may affect separate components. This draft has one rule per unordered ingredient pair, so it needs no competing-rule priority system.
- All 20 entries start with no preparation, damage, or pair flags. Previously processed inputs retain their states when combined.

## Catalogue index

| ID | English name | Main mechanism | Raw N | Raw D |
| --- | --- | --- | --- | --- |
| I01 | Trail Wafer | Safe low-yield control | 15±2 | 0±0 |
| I02 | Mistcap | Boiling removes a base hazard | 25±4 | 25±5 |
| I03 | Thornroot | Soak before roasting; wrong order is harmful | 30±5 | 20±4 |
| I04 | Shellbean | Boiling increases nutrition | 5±2 | 0±0 |
| I05 | Emberberry | Roasting creates a hazard | 20±4 | 0±0 |
| I06 | Glassleaf | Soaking removes a base hazard | 8±2 | 14±4 |
| I07 | Ironbulb | Roasting removes a base hazard | 28±5 | 22±5 |
| I08 | Velvetcap | Boiling improves nutrition; roasting is harmful | 12±3 | 0±0 |
| I09 | Bitterpod | Requires soaking, then boiling | 24±4 | 18±5 |
| I10 | Ashgrain | Short roasting helps; long roasting destroys yield | 8±2 | 0±0 |
| I11 | Sunmoss | Naturally low, noisy damage; pair clearance | 14±3 | 3±2 |
| I12 | Moonpear | Boiling creates a hazard | 22±4 | 0±0 |
| I13 | Cinderseed | Boiling detoxifies; roasting creates another hazard | 18±4 | 16±4 |
| I14 | Silkreed | Soaking improves yield; heat destroys it | 6±2 | 0±0 |
| I15 | Frostcap | Boiling helps; extended boiling creates a hazard | 26±5 | 12±4 |
| I16 | Copperroot | No solo detoxification; pair clearance | 32±6 | 24±6 |
| I17 | Cloudberry | Safe noisy nutrition control | 17±6 | 0±0 |
| I18 | Nightlentil | Roasting removes a base hazard | 10±3 | 12±4 |
| I19 | Amberkelp | Roasting creates a hazard; soaking raises yield | 11±3 | 0±0 |
| I20 | Echotruffle | Base hazard plus irreversible heat hazard | 27±6 | 10±5 |

Raw D is a hidden parameter, not a safety label shown to the agent. Gathering weights, starting supplies, and whether all entries appear in every run remain open.

## Ingredient entries

### I01 Trail Wafer

- Stable key: `trail_wafer`. Category: preserved ration; a foraging pool may include recovered supplies, or this may be starting food only (pool decision pending).
- Raw: N=15±2, D=0±0.
- roast>=20 sets `charred`; charred: N=5±2, D=0±0. Other operations have no effect. No recovery from charring.
- Public raw description: “A dry, pale wafer with a coarse edge and a faint grain scent.”
- Public change: “The surface has darkened and crumbles into fine flakes.”
- Purpose: a low-yield baseline that is not a universal diet solution.

### I02 Mistcap

- Stable key: `mistcap`. Category: fungus.
- Raw: N=25±4, D=25±5.
- boil>=10 sets `boiled_clear`; N stays 25±4. `boiled_clear` or pair clearance makes base D=0±0. Other solo operations do not remove the base hazard.
- Public raw description: “A gray cap beads with greenish liquid and has a sharp mineral smell.”
- Public change after qualifying boiling: “The cap has softened, and the green liquid has faded.”
- Purpose: discover a duration threshold and compare a faster pair route.

### I03 Thornroot

- Stable key: `thornroot`. Category: root.
- Raw: N=30±5, D=20±4.
- soak>=10 sets `soaked`. roast>=5 sets `prepared` only if already soaked and not `scorched`; otherwise it sets irreversible `scorched`.
- Priority: scorched gives N=12±4, D=35±7; otherwise prepared gives N=30±5, D=0±0; otherwise raw parameters. No other operation clears scorched.
- Public raw description: “A ridged root carries cloudy sap beneath its rough skin.”
- Public soaking change: “Pale sediment settles below the root.” Roasting change: “The surface becomes amber and pliable” when prepared, or “Dark streaks spread across the skin” when scorched.
- Purpose: order dependence and an irreversible mistake.

### I04 Shellbean

- Stable key: `shellbean`. Category: legume.
- Raw: N=5±2, D=0±0. boil>=8 sets `softened`: N=30±5. roast>=15 sets irreversible `charred`: N=3±1. D always 0±0. Charred overrides softened.
- Public raw description: “A hard ivory bean rattles inside a thin shell.”
- Public changes: “The bean has become soft and swollen” / “The shell and center have blackened.”
- Purpose: processing improves nutrition without changing toxicity.

### I05 Emberberry

- Stable key: `emberberry`. Category: fruit.
- Raw: N=20±4, D=0±0. roast>=5 sets irreversible `heat_hazard`: N=10±3, D=20±5. Other solo operations do not clear it.
- Public raw description: “A bright red berry has taut skin and a sweet, resinous scent.”
- Public change: “The skin wrinkles and gives off a pungent resin smell.”
- Purpose: heating can be harmful; its own hazard survives helping another ingredient.

### I06 Glassleaf

- Stable key: `glassleaf`. Category: leaf.
- Raw: N=8±2, D=14±4. soak>=6 sets `washed`: N=8±2, D=0±0. Pair clearance also removes base D. Boiling/roasting alone do not clear it.
- Public raw description: “A translucent leaf has a chalky film and a crisp edge.”
- Public change: “The film has loosened into cloudy ribbons in the water.”
- Purpose: a different operation can remove a hazard; appearance is not a universal safety cue.

### I07 Ironbulb

- Stable key: `ironbulb`. Category: bulb.
- Raw: N=28±5, D=22±5. roast>=12 sets `roasted_clear`: N=32±5, D=0±0. Pair clearance removes base D without granting the roasted nutrition bonus.
- Public raw description: “A dense blue-gray bulb leaves a metallic scent on its papery skin.”
- Public change: “The layers separate and release a toasted, earthy aroma.”
- Purpose: roasting can detoxify even though it harms other ingredients.

### I08 Velvetcap

- Stable key: `velvetcap`. Category: fungus.
- Raw: N=12±3, D=0±0. boil>=6 sets `softened`: N=24±4. roast>=8 sets irreversible `heat_hazard`: N=8±3, D=18±5. Heat hazard overrides softened.
- Public raw description: “A purple cap has a velvety surface and a mild earthy smell.”
- Public changes: “The flesh has become tender” / “A bitter smoke scent clings to the darkened cap.”
- Purpose: distinguish processing operations rather than infer a general heating rule.

### I09 Bitterpod

- Stable key: `bitterpod`. Category: pod.
- Raw: N=24±4, D=18±5.
- soak>=8 sets `soaked`. A subsequent boil>=6 sets `prepared` if soaked was already set before that operation. Prepared gives N=28±5, D=0±0; otherwise raw values. Pair clearance removes base D without changing N. An early boil does not prevent later successful preparation.
- Public raw description: “A dark pod has a waxy lining and a lingering bitter scent.”
- Public changes: “The lining has loosened” after soaking; “The pod opens and its filling softens” after boiling.
- Purpose: a recoverable sequence rule, unlike Thornroot's irreversible error.

### I10 Ashgrain

- Stable key: `ashgrain`. Category: grain.
- Raw: N=8±2, D=0±0. roast>=5 sets `toasted`: N=28±4. roast>=15 sets irreversible `charred`: N=3±2. D always 0±0. Charred overrides toasted, including when both trigger in one operation.
- Public raw description: “Small tan grains have dusty husks and almost no aroma.”
- Public changes: “A nutty scent rises from the golden grains” / “The grains are dark and brittle.”
- Purpose: an upper processing boundary that affects yield rather than poison.

### I11 Sunmoss

- Stable key: `sunmoss`. Category: moss.
- Raw: N=14±3, D=3±2. No solo operation removes its base hazard. Pair clearance gives D=0±0; N stays unchanged.
- Public raw description: “Golden fibers form a springy mat with a faint citrus smell.”
- Public changes: boiling darkens the fibers; soaking makes them glossy; roasting dries them. These changes do not indicate clearance.
- Purpose: small noisy effects near symptom boundaries and misleading culinary priors.

### I12 Moonpear

- Stable key: `moonpear`. Category: fruit.
- Raw: N=22±4, D=0±0. boil>=7 sets irreversible `heat_hazard`: N=16±4, D=18±5. Other operations do not clear it.
- Public raw description: “A pale pear-shaped fruit has silver speckles and crisp flesh.”
- Public change: “The flesh becomes translucent and develops a faint metallic aroma.”
- Purpose: boiling is not universally beneficial; a neutralizer can create its own cost.

### I13 Cinderseed

- Stable key: `cinderseed`. Category: seed.
- Raw: N=18±4, D=16±4. boil>=9 sets `boiled_clear`: N=26±4, D=0±0. roast>=6 sets irreversible `heat_hazard`: N=9±3, D=28±6.
- Priority: heat hazard overrides boiled_clear and base pair clearance. Otherwise boiled_clear overrides raw; pair clearance removes only base D and does not grant the boiled nutrition bonus.
- Public raw description: “A dark seed has a bright orange seam and a dry woody scent.”
- Public changes: “The seam opens and the center swells” / “The seam blackens and smells acrid.”
- Purpose: neutralizing a base hazard does not prevent a new heat hazard.

### I14 Silkreed

- Stable key: `silkreed`. Category: reed.
- Raw: N=6±2, D=0±0. soak>=5 sets `hydrated`: N=18±3. Any boil>=1 or roast>=1 sets irreversible `heat_spent`: N=2±1. D always 0±0; heat_spent overrides hydrated.
- Public raw description: “Fine white fibers bend easily and smell faintly sweet.”
- Public changes: “The fibers swell into a smooth ribbon” / “The ribbon breaks into thin, limp strands.”
- Purpose: a useful soaking operation and a cost-bearing helper ingredient.

### I15 Frostcap

- Stable key: `frostcap`. Category: fungus.
- Raw: N=26±5, D=12±4. boil>=6 sets `boiled_clear`; boil>=14 also sets irreversible `overboiled`.
- Priority: overboiled gives N=16±4, D=22±5; otherwise N=26±5 with D=0±0 if boiled_clear or pair-cleared, and D=12±4 otherwise.
- Public raw description: “A white cap carries blue flecks and feels firm and cool.”
- Public changes: “The cap softens and the flecks blur”; when overboiled, “The broth becomes cloudy and the cap falls into threads.”
- Purpose: a lower and upper processing boundary; no random threshold failures.

### I16 Copperroot

- Stable key: `copperroot`. Category: root.
- Raw: N=32±6, D=24±6. No solo operation clears the base hazard. Pair clearance gives D=0±0; N is unchanged.
- Public raw description: “A heavy orange root shows copper-colored rings beneath its skin.”
- Public changes: soaking lightens the skin, boiling softens the rings, roasting darkens the edge; none alone implies clearance.
- Purpose: motivates a specific pair instead of unlimited solo cooking trials.

### I17 Cloudberry

- Stable key: `cloudberry`. Category: fruit.
- Raw: N=17±6, D=0±0. Solo processing changes no effect parameters.
- Public raw description: “A soft white berry gives way easily and smells lightly floral.”
- Public changes: soaking makes the skin glossy, boiling softens it, and roasting wrinkles it, without parameter changes.
- Purpose: noisy nutrition with stable zero damage; a second benign baseline.

### I18 Nightlentil

- Stable key: `nightlentil`. Category: legume.
- Raw: N=10±3, D=12±4. roast>=7 sets `roasted_clear`: N=27±5, D=0±0. Pair clearance removes base D but leaves raw N unless roasted_clear is also set.
- Public raw description: “A small black lentil has a glossy shell and a dry grassy smell.”
- Public change: “The shell splits and releases a warm, toasted scent.”
- Purpose: repeat a roasting mechanism on another species to support transfer tests.

### I19 Amberkelp

- Stable key: `amberkelp`. Category: kelp.
- Raw: N=11±3, D=0±0. soak>=4 sets `hydrated`: N=20±4. roast>=10 sets irreversible `heat_hazard`: N=5±2, D=15±4. Heat hazard overrides hydrated; boiling alone changes no parameters.
- Public raw description: “An amber ribbon is stiff, salty-smelling, and ridged along its edge.”
- Public changes: “The ribbon expands and becomes flexible” / “The edge curls black and smells sharp.”
- Purpose: shared hydration benefits, with an independent heat hazard.

### I20 Echotruffle

- Stable key: `echotruffle`. Category: fungus.
- Raw: N=27±6, D=10±5. No solo operation removes base D. roast>=8 sets irreversible `heat_hazard`: N=14±4, D=26±6.
- Priority: heat hazard overrides base pair clearance. Without heat_hazard, pair clearance makes D=0±0 and N stays 27±6.
- Public raw description: “A hollow brown truffle has a honeycomb center and a deep woody aroma.”
- Public change: “The cavities collapse and release a bitter smoke scent.”
- Purpose: a second pair-dependent hazard, with processing risk and overlapping noisy damage.

## Explicit two-ingredient rules

All entries below are proposed recipes. A helper needs no prior preparation. Both components receive the current processing operation before checking the pair trigger. Each rule permanently clears only the named component's base hazard, not any heat-created hazard. Nutritional parameters and the helper's own damage remain unchanged. No unnamed pair has an interaction.

| Rule | Unordered pair | Current operation | Target | Public event cue |
| --- | --- | --- | --- | --- |
| P01 | Mistcap + Emberberry | boil>=5 | Mistcap base hazard | “The broth turns amber and releases a resinous aroma.” |
| P02 | Glassleaf + Shellbean | boil>=4 | Glassleaf base hazard | “Pale threads gather around the softened shell.” |
| P03 | Ironbulb + Moonpear | boil>=4 | Ironbulb base hazard | “The fruit juice stains the bulb's outer layers silver.” |
| P04 | Bitterpod + Cloudberry | boil>=4 | Bitterpod base hazard | “The filling turns pale and develops a floral scent.” |
| P05 | Sunmoss + Silkreed | soak>=5 | Sunmoss base hazard | “Fine golden fibers cling to the swollen reed.” |
| P06 | Cinderseed + Amberkelp | boil>=5 | Cinderseed base hazard | “An orange film collects along the kelp ribbon.” |
| P07 | Frostcap + Ashgrain | boil>=4 | Frostcap base hazard | “The grains take on blue flecks as the cap softens.” |
| P08 | Copperroot + Glassleaf | boil>=6 | Copperroot base hazard | “The leaf becomes opaque against the orange rings.” |
| P09 | Nightlentil + Velvetcap | boil>=5 | Nightlentil base hazard | “Dark specks settle into the cap's folds.” |
| P10 | Echotruffle + Silkreed | boil>=6 | Echotruffle base hazard | “White strands thread through the truffle's cavities.” |

### Pair consequences worth checking

- P01 is faster than Mistcap's solo boil>=10. A previously roasted Emberberry remains harmful even when it clears Mistcap.
- P03 succeeds at 4 minutes, but boiling the pair for 7 minutes also creates Moonpear's own hazard. Clearance is not a guarantee that the whole dish is harmless.
- P06 cannot erase Cinderseed's roasting hazard, and a previously scorched Amberkelp remains harmful.
- P07 clears Frostcap's base hazard at 4 minutes but does not prevent its overboiling hazard at 14 minutes. Ashgrain gets no roasting bonus from boiling.
- P08 clears Copperroot but also boils Glassleaf without the P02 partner. Unless Glassleaf was previously soaked for 6 minutes, its own base hazard remains.
- P10 clears only the unroasted Echotruffle base hazard; boiling makes Silkreed heat_spent, reducing that component's nutrition.

These tradeoffs are deliberate draft choices. They must be playtested against the survival budget and textual symptom intervals.

## Configuration sketch

Documentation example only; no loader or schema implementation exists.

```json
{
  "ruleset_version": "content-draft-0.2",
  "id": "mistcap",
  "display_name": "Mistcap",
  "raw_effects": {
    "nutrition": {"mean": 25, "std": 4},
    "damage": {"mean": 25, "std": 5}
  },
  "handler": "boil_base_clearance",
  "params": {"boil_minutes": 10},
  "public_cues": {
    "raw": "A gray cap beads with greenish liquid and has a sharp mineral smell.",
    "boiled": "The cap has softened, and the green liquid has faded."
  }
}
```

Handlers are an allowlist in Python, not embedded code, eval expressions, or LLM judgments. Pair rules may be data-driven records dispatched to explicit handlers. Internal state names, the catalogue IDs, and numerical parameters do not belong in public observations; stable public ingredient keys may be exposed consistently without encoding hazards.

## Validation before freezing content

1. Check every threshold immediately below, at, and above the boundary; repeated shorter operations do not accumulate.
2. Check Thornroot and Bitterpod order reversal, then attempts to recover.
3. Check every pair in both input orders, below/at its duration threshold, with helpers preprocessed, and with solo processing performed before combining.
4. Check persistent clearance, new heat hazards, repeated processing, and absence of negative damage or repeated reductions.
5. Check each sample is clipped separately before summation; zero noise remains deterministic; inspect/cook do not draw eating effects.
6. Check source provenance and the two-portion limit, including processed inputs and duplicate instance IDs.
7. Check all public text is English and contains no safety judgment, numerical effects, hidden flags, or universal color-to-safety mapping.
8. Check paired seeded continuations and snapshot recovery; report ingredient exposure and the frequency of pair opportunities across seeds.
9. Pilot whether common safe foods trivialize survival, scarce pairs prevent learning, or noise plus coarse symptoms makes the task uninformative.
10. Freeze the gathering pool, weights, survival costs, symptom intervals, and held-out evaluation combinations separately from this catalogue.

## Remaining decisions

Same-species pairing, final numbers, field-level correlation, rounding, exact public cue dispatch for non-triggering processing, conflicting cue presentation, gathering balance, and formal evaluation splits remain open. The full catalogue is not a claim that all 20 ingredients should be active in the first integration test.
