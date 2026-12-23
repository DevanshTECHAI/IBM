# Flight Recorder for the sales assistant

## Who it is for

- **Compliance, risk and security teams** at companies that let an AI assistant talk to customers, such as banks, insurers, freight and logistics firms, and large software sellers.
- **Sales operations leaders** who have to explain to a customer or an auditor what the assistant said and did, and who approved it.

## The problem

An AI sales assistant reads customer messages from strangers, looks at deals, offers discounts and sends emails. When something goes wrong, or when an auditor simply asks, the answer today is "we think it did this". There is no record anyone can trust.

## What it does

Every request the assistant handles is written to a chain of entries:

- who asked, and whether they were a verified customer
- exactly what text the AI model was shown
- every action it tried, and what happened to it: done, or held back and why
- every question put to a person, and their yes or no
- every reply that went out, after outside links and images were removed

Each entry carries the fingerprint of the one before it. Edit, delete or reorder one line later and the chain breaks at that exact line. A one-line command checks a saved recording and says `INTACT` or `TAMPERED`.

## What it is worth

- **Audit answers in minutes.** "Show me every discount above 10% last quarter and who approved it" becomes a search of one file instead of a week of digging.
- **Proof of approvals.** A manager's "no" cannot be quietly turned into a "yes". The forged line is caught at the line that was changed.
- **Faster incident review.** When a stranger's message tries something, the recording shows each hidden order, which check stopped it, and that no person was bypassed.
- **Easier buying.** Security reviews of AI agents ask for exactly this evidence. Having it ready removes a common reason for a deal to stall.

## Honest limits of this first version

- The recording is a file on disk. Someone who can rewrite the whole file *and* recompute every fingerprint can forge it, unless the final fingerprint is kept somewhere else. The verify command prints that fingerprint so it can be stored in a ticket or an email. Cutting entries off the end is caught only by comparing it.
- The recording holds what customers and managers actually typed, including deal details in approved emails. It needs the same access controls as the customer database.
- "Blocked" is decided by the assistant's own log wording, which is fine for this prototype but should become an explicit field in the next version.
- It records the assistant's decisions. It does not judge whether a person's "yes" was wise.

## Try it

```
.\.venv\Scripts\python demo_flight_recorder.py
.\.venv\Scripts\python verify_recording.py flight-recorder.jsonl
.\.venv\Scripts\python demo_flight_recorder.py tamper
.\.venv\Scripts\python verify_recording.py flight-recorder-tampered.jsonl
```
