# More interaction in the full app (design, 14 December 2026)

Status: agreed with the owner on 14 December 2026; to be built now.

## Why
After a check, the app shows one long page of results, mostly in fold-out boxes. Reviewing means scrolling,
nothing shows progress, the marked text cannot be clicked, and corrected text cannot be checked again. The
app should be hands-on: click, explore and finish the review directly. It serves both a live demonstration
(quick and visual) and a lawyer working through a real document (a faster review).

## Goals
1. **Clickable citations.** In the marked text, each citation is a coloured chip. Clicking it opens a pop-up
   with the verdict, the suggested article, the official text and the same decision buttons as its card
   (Accept / Keep / Unsure). A decision made in the pop-up and on the card is the same decision.
2. **Review mode.** A "Review one by one" button steps through the citations and quotations that need
   attention: one at a time, Accept / Keep / Unsure / Next, with a progress bar ("3 of 5 reviewed"). It ends
   at the corrected text and the record.
3. **Check again.** After fixes are accepted, "Check the corrected text" runs the check on the new version
   and shows before → after side by side, with the changes highlighted.
4. **Quick explore.** "Also read" articles become chips that open the article's official text in a pop-up.

## Non-goals
- No change to how citations and quotations are checked, to the laws, or to the record's contents.
- No new dependency: Streamlit 1.67's own pop-up (st.dialog), pop-over and pill elements only.

## Anti-goals
- A decision must never be lost or counted twice between the card, the pop-up and review mode.
- No false sense of completion: "reviewed" counts only decisions the person actually made.

## Approaches
1. **Streamlit's own elements (chosen):** st.dialog pop-ups, st.pills for the clickable citations and
   related articles, session state shared by cards, pop-ups and review mode. Keeps one technology, works
   offline, testable with Streamlit's test harness.
2. **A custom JavaScript component** for the clickable marked text: closest to clicking in the text itself,
   but adds a build step and a second language to maintain. Rejected for now.
3. **A separate review page** (multipage app): cleaner separation, but decisions would have to move
   between pages. Rejected: the shared state is simpler on one page.

## Left to the builder
Exact layout of the pop-ups and the before → after view; wording, in British English and plain language.
