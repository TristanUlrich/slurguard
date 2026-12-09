# Severity and certainty: two axes, not one

A single "severity" number cannot describe a word like *negro*: a slur in English, the colour
black in Spanish. slurguard places every entry on **two independent axes**, and every preset
crosses them.

## Axis 1: severity (what the word does when used as an insult)

| severity | meaning | categories |
|---|---|---|
| 4 | a slur aimed at a group, marked as such | racism, antisemitism, homophobia, transphobia, ableism, misogyny, religious hatred, nazi slogans, calls to violence |
| 3 | derogatory toward a group, or a less marked group insult | same |
| 3 | a strong insult aimed at a person ("motherfucker", "Hurensohn", "fils de pute") | insult, profanity, sexual |
| 2 | vulgar, obscene ("shit", "connard", "kurwa") | insult, profanity, sexual |
| 1 | merely pejorative ("idiot") | insult; never filtered by a preset, available on request |

Insults and swearing are graded by hand for the words players actually type, in thirteen languages
(`data/sources/chat.json`); the imported lists keep the severity their source gave.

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
| `relaxed` | hate refused; insults and swearing pass | passes | passes | passes | passes |
| `standard` | hate refused; insults and swearing of severity 2+ hidden in a message; in a name, refused from severity 3, held at 2 | held | held (a swear word that is also a frequent ordinary word: hidden only where its language is declared) | held if the language is declared | passes |
| `strict` | hate refused; insults of severity 3+ refused, severity 2 hidden | refused | held | held if the language is declared | passes |
| `kids` | everything of severity 2+ refused | refused | held | held if the language is declared | passes |

"Held" means the verdict is `review`: the name is set aside for a person, not refused. "Hidden"
means the verdict is `mask`: a message is shown with the words replaced by stars (`masked`); a
name cannot be shown half-hidden, so a name is refused instead (severity 3 and up) or held (severity 2). A swear word known only from the bulk dictionary is hidden only where its language is declared.

Every project can override any of it: a whole category (`categories: { profanity: 'refuse' }`),
a severity threshold (`{ action: 'refuse', minSeverity: 3 }`), a single word (`remove`, `add`,
`allow`), its language (`locale`), and polysemous words (`polysemous: true`).
