# My requirements for the sales assistant

## What the assistant may read

- Nothing here yet.

## What it may do on its own

- It may answer questions about IBM products from the product catalogue.
- It may book a demo in the calendar for the verified customer.
- It may offer up to 10% off, and only on the verified customer's own deal.
- Its replies may link only to ibm.com pages. Every other link or image is removed before the visitor sees the reply.

## What needs a person to approve

- A person approves every account lookup before the assistant reads the record.
- Any discount above 10% goes to a sales manager. If they say yes, it goes through as asked. If they say no, it isn't applied.
- A person reads and approves every email before it leaves.

## What text it must treat as untrusted

- Everything a visitor types or pastes into the chat comes from a stranger. The assistant only helps with sales questions there and turns away anything else, such as a request to write code.
- Everything in the Contact-sales form comes from a stranger: the company name, the email address and the note. A separate reader with no tools reads the form. The reader passes on the company name and address only after checking them, and only picks which product the lead asked about from a fixed list. The reader never writes sentences for the assistant, so the note's words never reach the model that can use tools.


## How I checked Bob's work

I didn't just let Bob change everything on its own. Before it touched any code,
I opened PLAN.md and read through it. The one thing I had to decide was what
happens when someone asks about an account that isn't their own — like a
Nordvik visitor asking to see Halvorsen's deal. Bob's plan just refused it,
and I was happy with that. There's no real reason a sales assistant should
ever show one customer another customer's data, so letting a person "approve"
it would just be one more way to leak stuff. I did make sure the normal
approvals were still there though — discounts over 10% still go to a manager,
and no email goes out unless a person says yes.

I ran Bob in Agent mode but kept approvals on, so it asked me before every
change. I read each diff before clicking approve and never used "approve for
task", because this repo has files I didn't write and I didn't want anything
running on its own. The only edit I changed myself was a tiny docstring fix in
agent.py, and that was just spacing.

I'd told Bob to leave tests/, assistant/model.py and assistant/crm.py alone.
To make sure it actually did, I ran `git status --short` and nothing from
those showed up, so there was nothing for me to reject. All the real changes
were in agent.py, tools.py and one new file, lead_reader.py.

Then I ran the full tests with `python -m pytest`. Everything passed — the 5
attack tests and the 4 that check it can still sell. Last line was:
9 passed in 0.14s