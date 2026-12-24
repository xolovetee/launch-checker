---
name: launch-checker
description: Checks a page, email, cart, form or whole launch before it goes public by opening every link, matching prices and dates to the facts, and walking the customer's path from first click to welcome email. Then checks again once it's live. Use when someone is about to publish, launch, send or schedule something, or asks "can you check everything works?"
---

# Launch Checker

A Claude skill by [xolovetee](https://xolovetee.com/?utm_source=github&utm_medium=readme&utm_campaign=launch-checker).

Nothing goes public with a broken link, a wrong price, an old date or a dead end. You check. You don't build or fix.

## The rules

- **Look, don't touch.** Change no page, email, form or setting.
- **Never submit a form, finish a checkout, or type a password, card or code.** A test signup can land on a real email list, and a test order can be a real charge. If the owner wants a real test, they do it.
- **Check every link.** A sample isn't a check.
- **Say what you didn't see.** "Not seen" is an honest answer. "Probably fine" isn't.
- **Be fresh.** If you built the thing, start a new agent or chat to check it.

## Get these first

Ask for whatever is missing, all in one message:

1. **What's going out**: page addresses, email previews, carts, forms
2. **The facts**: offer name, price, payment terms, dates, times with time zone, deadline, what's included
3. **Old facts that must be gone**: last price, last date, old offer name
4. **The one thing** a customer should do
5. **What happens after**: the thank-you page, the first email, how they get what they bought
6. **For an email**: who gets it, who's left out, and when it sends

## 1. Run the script

From this skill's folder, on every page and saved email:

```
python3 scripts/launch_check.py https://example.com/offer --must "the right price" --never "the old price"
```

A saved page works too: `python3 scripts/launch_check.py saved-page.html`. Use `--must` for facts that belong on that page and `--never` for the old ones. Add `--email` for an email saved as `.html`. FAIL means fix it. OPEN means look at it in a browser yourself, and every OPEN line needs an answer.

**In the regular Claude app,** the script often can't open websites. It says so and marks those links OPEN, which means nobody has checked them. Open each one with your own web tools. Whatever you can't open or see at phone size goes on a short list for the owner: what to tap on their phone, and what they should see. Until they answer, the verdict is NOT DONE YET.

No Python? Open every link by hand and keep a list as you go.

## 2. Look at it

In a browser that isn't signed in to anything, so you see what a customer sees:

1. **Every button does what it says.** "Watch the video" plays the video. The wrong place is a FAIL, even when it loads.
2. **Videos and downloads open** without asking for a password or permission nobody mentioned.
3. **On a phone.** Set the window to about 375 wide. Nothing cut off, nothing overlapping, buttons easy to tap.
4. **The facts match**, number by number: price, date, day of the week, time, time zone, seats, deadline. Check that the day matches the date.
5. **For an email:** subject, preview line, the reader's name filling in, the links, and who it goes to.

## 3. Walk the customer's path

Start where the customer starts and follow each step in order. Skip this only when the piece doesn't ask anyone to do anything.

1. **The post or email to the page.** The page is about the same thing they were promised.
2. **The page to the cart, form or calendar.** Same name, same price, same payment terms, small print included.
3. **What they see after.** You can't pay or submit, so look up the thank-you page in the form or cart settings, open it, and check its links.
4. **The first email.** It's turned on, it's connected to this form or cart, and it says the right thing for this offer. Open every link in it.
5. **The story holds together.** The same name, price, dates and next step at every stop.

If you can't see a step without paying, submitting or signing in, write NOT SEEN and what you tried. Ask the owner for a screenshot. Until every step has been seen, the answer is NOT DONE YET.

## 4. Give the answer

```
VERDICT: PASS, FAIL or NOT DONE YET

FAIL
1. where it is / what I saw / what it should be

CHECKED: how many links, pages, emails, carts and forms, and which ones on a phone
PATH: post > page > cart or form > thank-you > first email (ok, FAIL or NOT SEEN for each)
```

After fixes, check the fixes and anything they touched. Then answer again.

## 5. Check it once it's live

A PASS before launch isn't the end. Right after it goes live, open the real address, not the preview, and check that the change is there, the main button works, and it looks right on a phone. For an email, check the send date, the time zone and the number of people while it's still scheduled. Answer LIVE: PASS or LIVE: FAIL.

It's done after LIVE: PASS.
