# Brand content

**The problem.** AI writes confident copy, but it does not know your brand. Without a reference it
invents facts, drifts in tone, uses the wrong colours and can make claims you are not allowed to make.

**What it does.** Before Claude writes a caption, script, post, email or on-screen line for a brand, this
skill makes it load that brand's template first: the facts that must never be wrong, the words never to
use, the voice, fonts, colours and who approves. If no template exists yet, Claude interviews you in a few
short rounds of questions and saves one. It handles several brands and asks which one when a task is unclear.
For brands in regulated areas (health, money, results) it adds a fill-in safety rules file and follows it.

**Claude features it uses.** A Claude Code skill, local markdown templates that Claude reads and updates,
and it hands off to the `brand-template` skill in this repository for the interview.
