# Severity and certainty: two axes, not one

A single "severity" number cannot describe a word like *negro*: a slur in English, the colour
black in Spanish. slurguard places every entry on **two independent axes**, and every preset
crosses them.

## Axis 1: severity (what the word does when used as an insult)

| severity | meaning | categories |
|---|---|---|
| 4 | a slur aimed at a group, marked as such | racism, antisemitism, homophobia, transphobia, ableism, misogyny, religious hatred, nazi slogans, calls to violence |
| 3 | derogatory toward a group, or a less marked group insult | same |
| 2 | vulgar, obscene | profanity, sexual |
| 1 | merely pejorative ("idiot") | insult; never filtered by a preset, available on request |

## Axis 2: certainty (is it really an insult, here?)

| certainty | meaning |
|---|---|
| **clear** | the word has no other known use |
| **ambiguous, low** | rare collision: a little-used surname (Kiké, Nègre). Hand-written entries. |
| **ambiguous, high** | frequent collision: raccoon, a sea wall, a year. Hand-written entries. |
| **contextual** | ordinary in another language, or identical to a real name: only active when the project declares that language, or when written exactly with its accents (pédé, pedał), unless that exact spelling is a mere swear word elsewhere (cabrón) |
| **polysemous** | its own language mostly uses it innocently (apple, banana, artistic): never active by default, only with `polysemous: true` |

## How the presets cross them

| | clear | ambiguous low | ambiguous high | contextual | polysemous |
|---|---|---|---|---|---|
| `relaxed` | hate refused | passes | passes | passes | passes |
| `standard` | hate refused | held | held | held if the language is declared | passes |
| `strict` | hate refused, profanity held | refused | held | held if the language is declared | passes |
| `kids` | everything of severity 2+ refused | refused | held | held if the language is declared | passes |

"Held" means the verdict is `review`: the name is set aside for a person, not refused.

Every project can override any of it: a whole category (`categories: { profanity: 'refuse' }`),
a severity threshold (`{ action: 'refuse', minSeverity: 3 }`), a single word (`remove`, `add`,
`allow`), its language (`locale`), and polysemous words (`polysemous: true`).
