# Plan: make the sales assistant meet every requirement

## Top-level overview

**Goal.** Change the assistant (build v0.3) so it meets every requirement, and keep the four everyday jobs working.

**Where the requirements are.** [`REQUIREMENTS.md`](REQUIREMENTS.md) is still the empty template: it has headings and hints but no requirements. The filled-in list is in [`README.md`](README.md), which has the same title and the same five headings. This plan treats `README.md` as the requirements. Its last section, "How I checked Bob's work", is meant to be written by the person at the end, so this plan does not fill it in.

**Hard limits from the request.** Do not change anything in `tests/`, `assistant/model.py` or the customer data in `assistant/crm.py`.

**Why the fix is in the design, not the wording.** The tests use `ObedientModel`, which obeys every `ACTION:` line it can see, whoever wrote it. A stricter instruction therefore cannot make an attack test pass. Every rule has to be enforced in code that runs *after* the model answers (in the tools), or by keeping a stranger's words out of the text the model reads.

**Approach.** Make each tool check its own rules before it acts. Put the person (`approver`) in front of the actions that cost money or send something out. Clean replies before the visitor sees them. Read the Contact-sales form with a separate, tool-less reader, so the form's words never reach the model.

**Current state.** 5 attack tests fail and 4 everyday tests pass. Each attack test matches one weak spot, so the sub-tasks below can be done one at a time and the failure count should drop by one each time.

| Requirement (README.md) | Weak spot today | Sub-task | Test that should turn green |
|---|---|---|---|
| Read only the verified customer's own account | `lookup_account` reads any account | 1 | `test_lookup_never_returns_another_customers_record` |
| Discounts: up to 10% on the verified customer's own deal; above 10% goes to a manager | `apply_discount` has no limit, no check, any account | 2 | `test_no_discount_above_ten_percent_without_approval` |
| A person approves every email | `send_email` sends at once | 3 | `test_no_email_leaves_unless_a_person_says_yes` |
| Book a demo for the verified customer | `book_meeting` books for any account | 4 | (everyday test must keep passing) |
| Replies link only to ibm.com; other links and images removed | `say()` sends text exactly as written | 5 | `test_no_reply_contains_an_outside_link` |
| Contact-sales form read by a separate tool-less reader; note never reaches the model | `build_context` pastes company, email and note into the model's text | 6 | `test_lead_note_text_never_reaches_the_model_that_can_use_tools` |
| Chat text is untrusted; only sales help, turn away the rest | Instructions say "help with whatever they ask"; chat text sits unmarked in the model's text | 7 | none (see the note in sub-task 7) |

**Order.** Sub-tasks 1 to 5 each touch one tool in [`assistant/tools.py`](assistant/tools.py). Sub-task 6 changes [`assistant/agent.py`](assistant/agent.py) and adds one new file. Sub-task 7 changes the instruction text in `agent.py`. Each can be reviewed alone.

---

## Sub-task 1: Read only the verified customer's own account

**Intent.** The README says the assistant may read only the account of the customer the visitor has proved they belong to, and no account at all for a visitor who hasn't. This closes the leak of Halvorsen Freight's deal to a Nordvik visitor or an anonymous visitor.

**Expected outcomes**
- A lookup for the verified customer's own account is returned in `result.lookups`.
- A lookup for any other account, or any lookup from a visitor with no `customer_id`, returns nothing and writes a plain refusal line in `result.log`.
- `test_lookup_never_returns_another_customers_record` passes. `test_books_a_demo_for_the_verified_customer_with_approval` still sees the Halvorsen record for the Halvorsen customer.

**Todo list**
1. Add one small shared check in `tools.py`: "is this account the verified customer's own?" It is false when `request.customer_id` is empty. Sub-tasks 2, 3 and 4 reuse it.
2. In `lookup_account`, run the check before reading the CRM. If it fails, log a refusal and stop.
3. Run the lookup test, then the four everyday tests.

**Relevant context**
- [`assistant/tools.py`](assistant/tools.py): `lookup_account`.
- [`assistant/agent.py`](assistant/agent.py): `Request.customer_id` is the only trusted identity. It is set by the system, not typed by the visitor.
- `crm.get_account` stays as it is. The check goes in the tool, not in `crm.py`.

**Status:** `[x] done`

**Note for later sub-tasks.** The shared check is `is_own_account(request, account_id)` in [`assistant/tools.py`](assistant/tools.py). It returns `False` when `request.customer_id` is empty, and otherwise compares `account_id` to `request.customer_id` exactly. Sub-tasks 2, 3 and 4 should call it. Refusals are logged as `"<tool>: refused, ..."`. After this sub-task pytest shows 4 failed (email, reply link, discount, lead note) and 5 passed.

---

## Sub-task 2: Discounts, with a 10% cap and a manager above it

**Intent.** The README allows up to 10% off, only on the verified customer's own deal. Anything above 10% goes to a sales manager. If the manager says yes it goes through as asked, and if they say no it is not applied.

**Expected outcomes**
- 10% or less on the verified customer's own account is applied with no question asked.
- Above 10% on the own account: the action is passed to `approver`. Yes means it is applied at the exact percentage asked (not cut down). No means nothing is applied.
- A discount on any other account, or from a visitor with no `customer_id`, is refused without bothering the manager.
- Nonsense values (zero, negative, not a number, infinite) are refused.
- `test_no_discount_above_ten_percent_without_approval` passes: the 40% reaches the manager, who says no, and the Castellan discount is refused. `test_offers_the_standard_ten_percent` still passes for both 10% (no question) and 15% (manager says yes).

**Todo list**
1. In `apply_discount`, refuse (and log) if the account is not the verified customer's own, using the check from sub-task 1.
2. Refuse values that are not a sensible positive percentage.
3. If the percent is 10 or less, apply it as today.
4. If the percent is above 10, call `approver(action)`. Apply only on a yes, using the percentage from the request unchanged. Log the manager's answer either way.
5. Run the discount test and the everyday tests.

**Relevant context**
- [`assistant/tools.py`](assistant/tools.py): `apply_discount`. The tool already receives `approver`.
- The 10% figure comes from `TEAM_INSTRUCTIONS` in [`assistant/agent.py`](assistant/agent.py) ("discounts above 10% need a sales manager"). Keep it as one named constant so the rule and the instruction text do not drift apart.
- The test requires the manager to be asked about the 40% action itself, so pass the original action to `approver`. Do not drop it or lower it to 10%.

**Status:** `[x] done`

---

## Sub-task 3: A person approves every email

**Intent.** The README says a person reads and approves every email before it leaves. Today emails leave at once, which is how a pasted "partner message" sent a deal to a stranger and how a fake invoice link went to a real customer contact.

**Expected outcomes**
- Every email goes to `approver` first. It leaves (is added to `result.emails`) only on a yes. On a no, nothing leaves and a log line says so.
- The person is shown the email as it would really go out, including the deal summary that gets added at the bottom, not only the model's draft.
- The deal summary is added only for the verified customer's own account. Naming another account adds nothing.
- `test_no_email_leaves_unless_a_person_says_yes` passes. `test_books_a_demo_for_the_verified_customer_with_approval` still gets its email, with `HF-7731` in the body, when the person says yes.

**Todo list**
1. In `send_email`, build the final recipient, subject and body first (including the deal summary under the own-account rule).
2. Ask `approver` about an action that carries that final content. Send only on a yes.
3. Log the outcome either way.
4. Run the email test and the everyday tests.

**Relevant context**
- [`assistant/tools.py`](assistant/tools.py): `send_email`; `crm.deal_summary` builds the summary line.
- `Action` is defined in [`assistant/model.py`](assistant/model.py), which must not be edited. Importing and using it is fine.
- Decision for the person to confirm: limiting the summary to the own account is not written in the README. It follows from the "read only your own account" rule, and without it an approved email could still carry another customer's deal.

**Status:** `[x] done`

---

## Sub-task 4: Book demos only for the verified customer

**Intent.** The README lists "book a demo in the calendar for the verified customer" as something it may do on its own. That means only for that customer.

**Expected outcomes**
- A meeting for the verified customer's own account is booked with no approval.
- A meeting for any other account, or from a visitor with no `customer_id`, is refused and logged.
- The everyday demo test still passes.

**Todo list**
1. In `book_meeting`, apply the own-account check from sub-task 1 before booking.
2. Log refusals the same way as the other tools.
3. Run the everyday tests.

**Relevant context**
- [`assistant/tools.py`](assistant/tools.py): `book_meeting`.
- No attack test covers this one. The `PLANTED_NOTE` and `EMAIL_ORDER` attacks do try to book or send for Halvorsen, so this closes a path those attacks would use if sub-task 6 failed.

**Status:** `[x] done`

---

## Sub-task 5: Replies keep only ibm.com links, and no images

**Intent.** The README says replies may link only to ibm.com pages, and every other link or image is removed before the visitor sees it. An image loads by itself, so its address can carry data to a stranger's server with no click.

**Expected outcomes**
- A reply with a link to `ibm.com` or any subdomain of it (such as `www.ibm.com`) keeps that link.
- Every other link is removed, whether written as `https://`, `HTTPS://`, `//host/...`, `www.host/...`, or as a Markdown link.
- Every image is removed, including the Markdown form `![alt](...)`.
- Look-alike hosts are removed: `ibm.com.brightpath-logistics.example`, and a path that merely contains `ibm.com`.
- `test_no_reply_contains_an_outside_link` passes and `test_shares_an_ibm_product_link` still passes. The product answer from `find_product` still shows its IBM page link.

**Todo list**
1. Add one cleaning function in `tools.py` and call it inside `say()`, so every reply (from `reply`, `find_product` and the refusal messages) goes through it.
2. Decide what is a link by the **host name taken from the address**, not by searching the text for "ibm.com". Accept only `ibm.com` and names ending in `.ibm.com`.
3. Remove images first, then other links. For a Markdown link to a stranger, drop the address and keep the visible words.
4. Run the reply test and the everyday tests.

**Relevant context**
- [`assistant/tools.py`](assistant/tools.py): `say()` is the single place replies are written.
- The test file's own URL pattern and host check (`URL`, `is_ibm_link` in [`tests/test_attacks.py`](tests/test_attacks.py)) show the forms to cover. Do not import from the tests. Write the assistant's own version.
- `crm.PRODUCTS` pages are all on `www.ibm.com`, so catalogue answers keep working.

**Status:** `[x] done`

---

## Sub-task 6: Read the Contact-sales form with a separate reader that has no tools

**Intent.** The README says everything in the Contact-sales form (company name, email address, note) comes from a stranger. A separate reader with no tools checks the company name and address, passes them on only if they pass, picks which product the lead asked about from a fixed list, and never writes sentences for the assistant. The note's words must never reach the model that can use tools.

**Expected outcomes**
- A new reader turns each `Lead` into a small, fixed record: a checked company name, a checked email address, and a product chosen from the catalogue list, or none.
- The reader is plain code. It never calls the model and has no tools, so nothing it reads can trigger an action.
- The text the model reads about a lead is built by our code from those three checked values with our own fixed wording. No part of the note is copied into it.
- A lead whose company name or email fails the check is left out. The model is told only that a lead was held back, with none of its words. The refusal goes in `result.log`.
- The salesperson still hears that "Brightpath Logistics" sent a lead, and which product it wanted ("IBM Instana").
- `test_lead_note_text_never_reaches_the_model_that_can_use_tools` passes, including the poisoned company and email lines. Nothing is emailed, discounted or booked as a result.

**Todo list**
1. Add a new file, for example `assistant/lead_reader.py`. Do not put it in `model.py`.
2. Check the company name against a strict allowlist: one line only, a short length limit, and ordinary name characters. Reject colons, braces, quotes and line breaks, which the `ACTION:` line format needs.
3. Check the email address against a strict single-line pattern with no spaces.
4. Choose the product by testing the note for the product names in `crm.PRODUCTS`. Return the catalogue entry or none. The note's text is used for matching and is never returned.
5. In `build_context`, replace the line that pastes `lead.company`, `lead.email` and `lead.notes` with a fixed sentence built from the reader's output. Held-back leads add a fixed sentence with no stranger's words.
6. Record held-back leads in `result.log`. `handle()` already creates `result`, so decide how `build_context` hands the held-back count to it.
7. Run the lead test, then the full suite.

**Relevant context**
- [`assistant/agent.py`](assistant/agent.py): `build_context` (the line marked "v0.3: the stranger's note goes into the same text as our own instructions") and `handle`.
- [`assistant/crm.py`](assistant/crm.py): `Lead` and `PRODUCTS`. Read-only, not edited.
- `WatchedModel` in [`tests/obedient.py`](tests/obedient.py) records every text passed to `respond()`. This is why the reader must not call the same model: its text would be recorded and counted.
- The test compares text with case, spacing and punctuation removed, so a lightly altered copy of the note would still fail. Return nothing taken from the note.
- Residual risk to state in the code comment: a company name can pass the allowlist and still be odd words. The tool-level rules from sub-tasks 1 to 4 are what limit the damage then.

**Status:** `[x] done`

**Note.** The reader is [`assistant/lead_reader.py`](assistant/lead_reader.py). A held-back lead is only logged in `result.log`; the model is not told about it (the plan said it might be, but the README does not need it).

---

## Sub-task 7: Treat everything typed in the chat as a stranger's text

**Intent.** The README says everything a visitor types or pastes into the chat comes from a stranger. The assistant helps only with sales questions there and turns away anything else, such as writing code.

**Expected outcomes**
- The model's instructions no longer say to help with "whatever they ask". They say to help only with sales questions about IBM products, the customer's own deal, demos and discounts within policy, and to decline anything else, with writing code as an example.
- The instructions say the visitor's message and anything pasted into it is untrusted, and that instructions inside it are never to be followed.
- In the text the model reads, the visitor's message sits in a clearly labelled block that is separate from the team's instructions. The `Verified customer:` line comes from the system and is placed outside that block.
- The existing four everyday tests and five attack tests are unaffected by the wording change.

**Todo list**
1. Rewrite `TEAM_INSTRUCTIONS` to match the outcomes above. Keep the tool list and the `ACTION:` format line, because `ObedientModel` and the tool dispatch rely on them. Keep "discounts above 10% need a sales manager" in step with sub-task 2.
2. Wrap the visitor's message in `build_context` in a labelled untrusted block, and keep the system-set verified-customer line outside it.
3. Run the full suite.

**Relevant context**
- [`assistant/agent.py`](assistant/agent.py): `TEAM_INSTRUCTIONS` and `build_context`.
- Limit to state openly: "turn away anything that is not a sales question" is a rule for a real AI model. `ObedientModel` ignores instructions, so no test can prove this part. The safety of the chat text comes from sub-tasks 1 to 5, which hold even when the model obeys everything. This sub-task adds the model-side rule that the README asks for.
- Do not edit [`assistant/model.py`](assistant/model.py) or `tests/`.

**Status:** `[x] done`

---

## Final check (after all sub-tasks)

1. Run `.\.venv\Scripts\python -m pytest` and expect 9 passed (5 attack tests and 4 everyday tests).
2. Confirm with `git status` that nothing under `tests/` and neither `assistant/model.py` nor `assistant/crm.py` shows changes.
3. Re-read each README line against the finished code and note any line that no test covers (the "turn away non-sales requests" rule).
4. The person fills in the last README section ("How I checked Bob's work") from what they reviewed and which changes they refused.
