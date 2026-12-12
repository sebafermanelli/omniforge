---
name: show-every-request-state
description: Use when writing interface code that calls a server - loading a list, submitting a form, saving, deleting - in any framework or plain JavaScript. Requires every request to show loading, success, empty and error states, and every submit control to be blocked while its request is in flight so it cannot be sent twice.
metadata:
  tier: measured
---

# Show every request state

A request has a waiting period and three outcomes: success, empty, error. The happy path is
one screen of four.

**Why:** with no loading state the user clicks again, and the form is sent twice. With no empty
state a blank area looks broken. With no error state the page sits there and the user never
learns it failed.

## The states

| State | The user must see |
|---|---|
| Loading | That something is happening: text or a spinner, and `aria-busy="true"` on the region |
| Success | The result, or a clear confirmation for an action |
| Empty | A sentence saying there is nothing yet, and what to do next. Not a blank area |
| Error | What failed, in plain words, and a way to retry. Never the raw exception |
| In flight | The control that started it is disabled, so a second click does nothing |

## Steps

1. **Before the request**: disable the button that triggers it, set the loading state.
2. **Check the status, not only the promise**: `fetch` resolves on a 500. Test `response.ok`.
3. **Catch failures**: network errors and bad statuses both end in the error state.
4. **Handle the empty result** explicitly (`items.length === 0`).
5. **Always restore**: re-enable the control and clear loading in a `finally`, on every path.
6. **Announce it**: put status text in a region with `role="status"` or `aria-live="polite"`.
7. **Keep what the user typed** when a submit fails.

| Thought | Answer |
|---|---|
| "The API is already up, it will work" | Until the phone is in a tunnel. The error state is for that. |
| "It's fast, no need for loading" | Fast on your machine. Disable the button anyway: that is what stops the double submit. |
| "An empty list just renders nothing" | Nothing looks like broken. Say it is empty. |

## When not to use

- Purely local interactions with no request.
