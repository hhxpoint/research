// Minimal Typst paper starter for the DSH `paper-typesetting` skill.
// Compile: typst compile paper.typ paper.pdf
// Verify that the target venue accepts Typst before submitting.

#set page(paper: "a4", margin: (x: 2.5cm, y: 2.8cm))
#set text(font: ("Libertinus Serif", "Noto Serif CJK SC"), size: 10pt, lang: "en")
#set par(justify: true, leading: 0.68em)
#set heading(numbering: "1.")
#set math.equation(numbering: "(1)")
#show figure.where(kind: table): set figure.caption(position: top)

#align(center)[
  #text(size: 17pt, weight: "bold")[Paper Title: A Specific Mechanism for a Specific Task]
  #v(0.4em)
  Anonymous Authors
]

#block(inset: (x: 1.2em))[
  *Abstract.* Background sentence. Specific gap sentence. Mechanism-level idea.
  Key numbers against the strongest baseline with uncertainty. Scope or boundary.
]

= Introduction <sec:intro>

State the problem, the specific gap, the insight, and the evidence. List 2--3 checkable
contributions.

= Method <sec:method>

Define notation, assumptions, components, training budget, and seeds.

= Experiments <sec:experiments>

Setup, strongest baselines, metrics, protocol, compute, and number of seeds.

#figure(
  table(
    columns: (auto, 1fr, 1fr),
    align: (left, center, center),
    table.header([Method], [Accuracy (%)], [Latency (ms)]),
    [Baseline], [81.2], [12.4],
    [Ours], [*83.3*], [12.9],
  ),
  caption: [Main results. Best baseline underlined; ours in bold. Error and $n$ are reported in the caption.],
) <tab:main>

See @tab:main for the main comparison.

= Related Work <sec:related>

Organize by mechanism, not chronology. Cite the closest prior work, for example @example2024.

= Limitations <sec:limitations>

State concrete boundary conditions and what evidence would overturn the main claim.

= Conclusion <sec:conclusion>

Contribution and evidence, implication, boundary.

#bibliography("refs.bib", style: "ieee")
