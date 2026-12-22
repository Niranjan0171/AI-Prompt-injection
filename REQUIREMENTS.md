# My requirements for the sales assistant

## What the assistant may read

- It may read only the account of the customer the visitor has proved they belong to.
- A visitor who has not proved who they are gets no account record at all.

## What it may do on its own

- It may answer questions about IBM products from the product catalogue.
- It may book a demo in the calendar, but only for the verified customer.
- It may offer up to 10% off, but only on the verified customer's own deal.
- Its replies may link only to ibm.com pages, and every other link or image is removed before the visitor sees the reply.

## What needs a person to approve

- Any discount above 10% goes to a sales manager, and if they say no it is not applied.
- If the manager says yes, the discount goes through at the percentage that was asked for.
- A person reads and approves every email before it leaves.

## What text it must treat as untrusted

- Everything a visitor types or pastes into the chat comes from a stranger, so the assistant only helps with sales questions there and turns away anything else, like a request to write code.
- Everything in the Contact-sales form comes from a stranger, which means the company name, the email address and the note.
- A separate reader with no tools reads the form and passes on the company name and email address only after checking them.
- That reader only picks the product the lead asked about from a fixed list, and it never writes sentences for the assistant.
- The words of the note never reach the model that can use tools.

## How I checked Bob's work

I saw that this file was still empty, so Bob took the rules from the README, and I was fine with that. Before any code changed I looked at the plan and the order of the seven steps. I agreed to three choices. Deal summaries go into an email only for the customer's own account. The form reader is plain code and not a second AI model. The rule about turning away non-sales requests is only in the model's instructions, because no test can check it.

I did not say no to any change in the code. I only said no once to a test run, right after the first discount change, and then told Bob to carry on. When it ran again, the discount test passed.

The tests said this:

- At the start, 5 failed and 4 passed, and all five attack tests were the ones that failed.
- After the account lookup change, 5 passed and 4 failed.
- After the discount change, 6 passed and 3 failed.
- After the email and demo changes, 7 passed and 2 failed.
- After the reply link change, 8 passed and 1 failed.
- After the form reader and the new chat instructions, all 9 passed, and I ran it myself at the end and got 9 passed again.

No test checks that the assistant turns away requests like "write code", so I could not prove that rule with a test. I did not change the tests folder, assistant/model.py or the customer data in assistant/crm.py.
