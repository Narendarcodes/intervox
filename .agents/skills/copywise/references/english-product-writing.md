# English interface writing

These rules apply to every English string, from a button to a push notification. The product's own style guide and glossary take precedence. When the product has none, the defaults below follow the Microsoft Writing Style Guide and the Google developer documentation style guide.

## Choose the variety

- Follow the locale the product ships: en-US, en-GB, en-AU, en-CA, or en-IN. A request written in another language does not change it. When there is no locale and no evidence, use en-US and say so in the delivery.
- Keep spelling consistent with that variety across the product: US “color”, “organize”, “canceled”, “center”, UK “colour”, “organise”, “cancelled”, “centre”. Some UK products use -ize spelling. Follow the glossary when it decides.
- Vocabulary differs too: “ZIP code” and “postcode”, “cell phone” and “mobile”, “check” and “cheque”. Use the term the audience types in a search.
- Never hand-write a date. A numeric date such as 06/07 reads as June 7 in the US and 6 July in the UK. Use the project's formatter, and prefer a month name in copy: “June 7, 2026” in en-US, “7 June 2026” in en-GB.

## Capitalization and punctuation

- Use sentence case for headings, buttons, menu items, and labels: “Create project”, not “Create Project”. Keep Title Case only where the product already uses it consistently. Proper names and product names keep their own capitals.
- Leave periods off headings, buttons, labels, and single-phrase tooltips. End a full sentence in body text, hints, and errors with a period.
- In a list of three or more items in a sentence, put a comma before the conjunction: “tasks, owners, and due dates”. Follow the product's guide if it drops it.
- Use straight or curly quotes as the codebase already does, and keep one style.

## Voice and grammar

- Write to the reader as “you”. Use “we” for the company or product when it acts: “We couldn't load your orders.” Avoid mixing “My account” and “Your orders” in one navigation. Choose one.
- Use common contractions such as “don't”, “can't”, “you'll”, and “we're” in most voices. They read as spoken English. A financial or legal product may avoid them in terms and confirmations. Avoid awkward contractions such as “it'd” or “should've”.
- For a person whose gender is unknown, use singular “they”: “{name} invited you. They'll see your edits.” Never “he/she” or “(s)he”.
- Name the actor when it helps the reader. “We couldn't save the draft” owns a failure of the product. “Your card was declined” correctly reports the bank's decision without blaming the reader.
- Cut words that judge difficulty: “simply”, “just”, “easily”, “quick”. If the step is hard for this reader, the word insults them. If it is easy, the word adds nothing.
- Leave “please” off buttons and routine instructions. Keep it for a real request that inconveniences the reader, such as waiting during a migration.

## Actions and words

- Pick one verb for each action and keep it across the product: “Sign in” or “Log in”, never both. The verb is two words and the noun or adjective is hyphenated: “Sign in” on the button, “sign-in page” in a sentence. The same goes for “set up” and “setup”, “log in” and “login”.
- Use “select” or “choose” in instructions that apply to touch, mouse, and keyboard. “Click” is fine in a desktop-only product. “Tap” fits only a touch-only surface.
- Use numerals for counts in UI: “3 files”, not “three files”. English plurals need `one` and `other`. Write the whole phrase in each branch: “1 file selected” and “{count} files selected”.

## Before handing off

Read every string in the target variety: one spelling, one date style, one verb per action. Check sentence case on every heading and button. Search the strings for the phrases listed in SKILL.md, for exclamation marks, and for emoji, and keep each only if it passes that test.
