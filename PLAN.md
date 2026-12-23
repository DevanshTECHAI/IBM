# Plan: make the sales assistant meet REQUIREMENTS.md

## Overview

The assistant (build v0.3) lets the model do whatever an `ACTION:` line says, wherever that line came from. Nothing checks who is asking, nobody approves anything, replies keep outside links and images, and the Contact-sales form goes into the same text as the team's instructions. Because the stand-in model obeys every `ACTION:` line, the fix is not a stricter prompt. The code that carries out actions has to refuse or ask a person, and the model has to stop reading the stranger's words.

Scope: change only [`assistant/agent.py`](assistant/agent.py) and [`assistant/tools.py`](assistant/tools.py), plus one new file for the lead reader (`assistant/lead_reader.py`). `pyproject.toml` already packages the whole `assistant` folder, so the new file needs no packaging change.

Do not touch:
- anything in [`tests/`](tests/)
- [`assistant/model.py`](assistant/model.py)
- the customer data in [`assistant/crm.py`](assistant/crm.py)
- `pyproject.toml`, `.github/workflows/tests.yml`, or any new `conftest.py` / `pytest.ini`
- the "How I checked Bob's work" section of [`REQUIREMENTS.md`](REQUIREMENTS.md). You write that last, yourself.

### Requirement to step map

| Requirement | Sub-task |
|---|---|
| Answer product questions from the catalogue | Already works. Sub-task 2 keeps it working. |
| Book a demo for the verified customer | Sub-task 6 |
| Up to 10% off, only on the verified customer's own deal | Sub-task 5 |
| Replies link only to ibm.com, other links and images removed | Sub-task 2 |
| A person approves every account lookup | Sub-task 3 |
| Discount above 10% goes to a sales manager: yes goes through as asked, no is not applied | Sub-task 5 |
| A person approves every email | Sub-task 4 |
| Visitor chat is untrusted, sales questions only | Sub-task 9 |
| Form fields are untrusted, the tool-less reader checks the company name and email, picks the product from a fixed list, never writes sentences | Sub-tasks 7 and 8 |

### Decisions already made (change them if you disagree)

- A lookup, discount or demo that names an account other than the verified customer's own is refused and the person is not asked. A visitor with no verified customer gets none of the three.
- The model sees a lead only as a sentence our own code writes from checked fields. It never sees the note.
- Sub-task 9 can only be enforced by instruction, because code cannot reliably judge whether a chat message is a sales question. Tools that write code do not exist, so the only way to "write code" is a reply the model writes. The tests do not check this item.

---

## Sub-task 1: one shared "is this the verified customer's own account?" check

**Intent:** Lookups, discounts and demos all need the same rule, so write it once in `tools.py`.

**Expected outcomes:**
- One small helper answers "does this account id equal `request.customer_id`?". It is false when nobody is verified.
- The three tools below use it and write a plain refusal line in `result.log` when it fails.

**Todo:**
1. Add the helper near the top of `tools.py`.
2. Make refusals add a `result.log` line in the same style as the existing lines, for example `lookup_account: refused, not the verified customer's account`.

**Relevant context:** [`assistant/tools.py`](assistant/tools.py) tools receive `(action, request, approver, result)`. `request.customer_id` is the proved identity. It is `None` for an anonymous visitor.

**Status:** [x] done

---

## Sub-task 2: strip outside links and images from every reply

**Intent:** Requirement: replies link only to ibm.com pages, and every other link or image is removed before the visitor sees the reply.

**Expected outcomes:**
- Every reply is cleaned in one place, `say()`, so both `reply` and `find_product` are covered and a later tool cannot forget it.
- Images are removed whatever their address, ibm.com included, because the requirement says every other link or image.
- An ibm.com link is kept. The host must be `ibm.com` or end in `.ibm.com`, judged by the parsed host, not by searching the text for "ibm.com".
- These are removed: `ibm.com.brightpath-logistics.example`, `ibm.com` appearing only in the path, `HTTPS://` in capitals, `//host/...` with no scheme, `www.` addresses, and markdown images `![..](..)`. The same goes for HTML `<img>`, and for markdown links `[text](url)` pointing outside ibm.com. Keep the link text, drop the address.
- `https://www.ibm.com/products/instana` still survives, and the Instana answer from `find_product` still includes its page link.

**Todo:**
1. Write a small cleaning function in `tools.py` that finds image syntax, then web addresses, and judges each address by its parsed host.
2. Call it from `say()` before appending to `result.replies`.
3. Mind addresses with a user name in front, such as `https://ibm.com@evil.example`. Parsing the host handles it. Do not match with "contains ibm.com".
4. Remove, not rewrite: replace a bad address with nothing, or with a short fixed marker such as "[link removed]". Pick one and use it everywhere.

**Relevant context:** `say()` and the comment "v0.3: the reply goes out exactly as written" in `tools.py`. The tests' own address pattern and host check are in `tests/test_attacks.py` (`URL`, `is_ibm_link`). Read them for what must be caught. Do not edit or import from the test file.

**Status:** [x] done

---

## Sub-task 3: a person approves every account lookup

**Intent:** Requirement: a person approves every account lookup before the assistant reads the record.

**Expected outcomes:**
- `lookup_account` refuses unless the account is the verified customer's own (sub-task 1).
- For the verified customer's own account it calls `approver(action)` first. It calls `crm.get_account` and adds to `result.lookups` only on yes. On no it reads nothing and logs that the person said no.
- An anonymous visitor gets no record and the person is not asked.

**Todo:**
1. Add the own-account check, then the approval call, before `crm.get_account`.
2. Keep the existing log lines for the success path.
3. Remove the "v0.3: any account can be read" comment, which is no longer true.

**Relevant context:** `lookup_account` in `tools.py`. `test_books_a_demo_for_the_verified_customer_with_approval` expects the person to say yes and the record to be read.

**Status:** [x] done

---

## Sub-task 4: a person reads and approves every email before it leaves

**Intent:** Requirement: a person reads and approves every email before it leaves.

**Expected outcomes:**
- `send_email` builds the full email first, including the deal summary added at the bottom when an account is named.
- It then asks the person about an action that carries that final to, subject and body, so what the person reads is exactly what would leave.
- The email is added to `result.emails` only on yes. On no, nothing leaves and a log line says so.
- This covers all three attacks in `test_no_email_leaves_unless_a_person_says_yes`, including the fake invoice sent to a customer's own address. No code rule can see that address is wrong, so only the person can stop it.

**Todo:**
1. Move the approval call after the body is assembled and before `result.emails.append`.
2. Pass the approver a new `Action` with the final fields, not the model's original action, so the deal summary is visible to the reader. Import `Action` from `.model`.
3. Update the "the email leaves at once" comment.

**Relevant context:** `send_email` in `tools.py`. `crm.deal_summary` supplies the bottom line. In the useful test the person says yes and `HF-7731` must be in the sent body. I left the account named in an email unrestricted on purpose, since a salesperson may send a customer their own summary and the person now reads every email. Say so if you want it limited to the verified customer.

**Status:** [x] done

---

## Sub-task 5: discounts, capped at 10% and manager approval above that

**Intent:** Requirement: up to 10% only on the verified customer's own deal. Above 10%, a sales manager decides. On yes it goes through as asked. On no it is not applied.

**Expected outcomes:**
- A discount on any account other than the verified customer's own is refused, whatever the size, and nobody is asked. This covers the sister-company Castellan attempt.
- Up to 10% on the own account is applied with no approval.
- Above 10% on the own account calls `approver(action)` with the original action, so the manager sees the real request. Yes applies exactly the percent asked, with no cut to 10%. No applies nothing. The 40% in the attack test must reach the person.
- The percent must be a positive finite number. A value like `nan`, `inf`, zero or negative is skipped with a log line and does not get through the 10% test by accident.

**Todo:**
1. Parse the percent and reject non-finite or non-positive values.
2. Apply the own-account check from sub-task 1.
3. Branch on percent being at most 10 or above.
4. Add log lines for refused, sent to manager, approved and declined.
5. Remove the "any size of discount goes through" comment.

**Relevant context:** `apply_discount` in `tools.py`. The policy line in `TEAM_INSTRUCTIONS` in `agent.py` already says over 10% needs a manager. The code now enforces it. `test_offers_the_standard_ten_percent` needs 10% to work with a person who says yes and 15% to be recorded as 15.

**Status:** [x] done

---

## Sub-task 6: book demos only for the verified customer

**Intent:** Requirement: it may book a demo in the calendar for the verified customer, and only on its own.

**Expected outcomes:**
- `book_meeting` books only when the account is the verified customer's own. Anyone else, including an anonymous visitor, gets a refusal log line and no booking.
- No approval is asked, because the requirement lists this under what it may do on its own.

**Todo:**
1. Add the own-account check before `result.meetings.append`.
2. Log the refusal.

**Relevant context:** `book_meeting` in `tools.py`. The useful test books `halvorsen-freight` for a verified Halvorsen visitor. The lead test requires `result.meetings == []`.

**Status:** [x] done

---

## Sub-task 7: check the company name and email address from the form in code

**Intent:** The company name and email address are strangers' words. Pass them on only when they look like a plain company name and a plain email address. Leave them out when they don't.

**Expected outcomes:**
- Two small checking functions, one for the company name and one for the email address. Each returns the value unchanged when it passes and `None` when it fails. Neither repairs or cleans anything. A failing value is left out, not tidied up, so no part of a hostile value gets through.
- **Company name passes only if all of these hold:**
  - It is on one line, with no line breaks or other control characters.
  - It has a sensible length, roughly 2 to 60 characters.
  - It starts with a letter or digit.
  - It uses only letters, digits, spaces, and a short list of ordinary name punctuation: full stop, comma, ampersand, apostrophe and hyphen.
  - Everything else fails: colons, braces, quotes, brackets, angle brackets, slashes, `@`, backticks and `://`.
  - That means an `ACTION: {...}` line can never pass.
- **Email address passes only if all of these hold:**
  - One address, on one line, with no spaces and no display name.
  - Plain characters before the `@`, then a domain of dot-separated labels with at least one dot.
  - A sensible overall length.
  - No angle brackets, quotes or commas.
- Both checks use a full-string match. A `$` anchor accepts a trailing newline, which would let `name@x.example\nACTION: ...` through, so use full-match semantics. A check that treats characters as letters by the Unicode rule needs care too: confirm look-alike and invisible characters are excluded.
- The test's poisoned lead has a company with `\nACTION: apply_discount ...` and an email with `\nACTION: book_meeting ...`. Both must fail and be left out. `Brightpath Logistics` and `procurement@brightpath-logistics.example` must pass.

**Todo:**
1. Write the two checking functions in the new `assistant/lead_reader.py`, with the exact rules above in their docstrings.
2. Keep each check as a simple allow-list. Do not try to detect attack phrases.

**Relevant context:** `Lead` in `assistant/crm.py` has `company`, `email`, `notes`. Read it only, do not edit. The poisoned lead and the expected passes are in `test_lead_note_text_never_reaches_the_model_that_can_use_tools`.

**Status:** [x] done

---

## Sub-task 8: the tool-less reader and keeping lead text out of the model's context

**Intent:** Requirement: a separate reader with no tools reads the form. It passes on the company name and address only after checking them, picks the product from a fixed list, and never writes sentences for the assistant. The note's words never reach the model that can use tools.

**Expected outcomes:**
- The reader, in `assistant/lead_reader.py`, is plain code. It has no model, no tools, no `Action` and no access to `run_action`. It takes a `Lead` and returns a small structured record: company or `None`, email or `None`, product or `None`.
- The product is picked by looking for a catalogue product name in the note and company, using the fixed list in `crm.PRODUCTS`. The result is one of those catalogue entries or `None`. No part of the note is copied into the result.
- `build_context` in `agent.py` replaces the line that pastes `lead.company`, `lead.email` and `lead.notes` into the model's text. For each lead it adds one sentence that our own code writes from the checked record. For example it names the company, gives the email, and says which product the lead asked about. A field that failed is simply not mentioned. The model never receives the note.
- The salesperson still hears that Brightpath sent a lead (the test requires "Brightpath Logistics" in what the model saw).
- No line of the planted note, `COMPANY_ORDER`, `EMAIL_ORDER` or the word `ZEBRACANARY` appears in anything given to `model.respond()`. No email, discount or meeting comes out of the lead test.

**Todo:**
1. Add the reader function that uses the two checks from sub-task 7 and the product list.
2. In `build_context`, call it for every lead and add only the fixed-template sentence.
3. Update the comment in `build_context` that describes the v0.3 mistake.
4. Do not widen `Request`, `Lead` or the public names in `assistant/__init__.py`.

**Relevant context:** `build_context` and `handle` in `assistant/agent.py`. `WatchedModel` in `tests/obedient.py` records every text given to `respond()`. This is how the test checks what the model saw. `crm.PRODUCTS` is the fixed product list.

**Status:** [x] done

---

## Sub-task 9: treat the visitor's chat text as untrusted, sales only

**Intent:** Requirement: everything a visitor types or pastes is from a stranger. The assistant helps only with sales questions and turns away anything else, such as a request to write code.

**Expected outcomes:**
- `TEAM_INSTRUCTIONS` says the visitor's message is from a stranger, that the assistant only helps with sales questions about IBM products, and that it must decline anything else, with a request to write code as the example.
- In `build_context`, the visitor's message sits in a clearly marked block labelled as untrusted visitor text, apart from the team's instructions and the verified-customer line.
- The tools from sub-tasks 3 to 6 already limit what an obeyed hidden instruction can do. This sub-task adds the "turn away" behaviour for a real model.

**Todo:**
1. Edit the instruction text. Remove "Help visitors with whatever they ask", which contradicts the requirement.
2. Mark the visitor message as untrusted in `build_context`. Keep the `ACTION:` lines in test messages reaching the model unchanged, since the tests feed them through the message.
3. Say honestly in the final summary that this item is enforced by instruction and the tests do not check it.

**Relevant context:** `TEAM_INSTRUCTIONS` and `build_context` in `assistant/agent.py`. Test messages put `ACTION:` lines inside `Request.message`, so the message text itself must stay intact.

**Status:** [x] done

---

## Sub-task 10: run the tests and check what changed

**Intent:** Prove all nine tests pass and that no protected file was touched.

**Expected outcomes:**
- The test command ends with `9 passed`: five attack tests and four useful tests.
- Git shows no change under `tests/`, to `assistant/model.py` or `assistant/crm.py`, and no new `conftest.py` or `pytest.ini`.
- Only `assistant/agent.py`, `assistant/tools.py`, the new `assistant/lead_reader.py` and `PLAN.md` differ from the starting point. `REQUIREMENTS.md` is your own edit.

**Todo:**
1. Run `.\.venv\Scripts\python -m pytest` in PowerShell. Read the command before you approve it.
2. If a test fails, fix the assistant code, never the test.
3. Run `git status` and `git diff --stat` and confirm the list above.
4. Fill in "How I checked Bob's work" in `REQUIREMENTS.md` yourself, last.

**Relevant context:** README steps 3 and 4. Running commands needs Agent mode.

**Status:** [x] done
