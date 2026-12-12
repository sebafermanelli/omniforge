---
name: confirm-destructive-actions
description: Use when adding a control that deletes or irreversibly changes something the user cares about - delete account, remove a project, cancel a subscription, empty, reset, overwrite. Requires a confirmation step that names what will be lost, or an undo, before anything is sent; and never showing success unless the server confirmed it.
metadata:
  tier: measured
---

# Confirm destructive actions

One mis-click should not delete an account. Make the user say it twice, or let them take it back.

**Why:** buttons get clicked by accident: a slipped finger, the wrong row, a double tap. For most
actions that costs a second. For a delete it costs the data.

## Steps

1. **Choose the protection by what is lost**:
   - **Undo** (preferred when the server can restore): act, then offer "Undo" for a few seconds.
   - **Confirmation** when it cannot be undone: a dialog before anything is sent.
   - **Typed confirmation** (type the name) for the largest losses: an account, a workspace.
2. **Write a confirmation that can be read**: say what will be deleted and that it cannot be
   undone. Label the buttons with the action ("Delete account", "Keep account"), not "OK".
   Put focus on the safe choice.
3. **Use a real dialog**: `<dialog>` with `showModal()`, or `role="alertdialog"` with focus
   kept inside and Escape to cancel. `window.confirm()` is acceptable as a minimum.
4. **Make it look different from safe actions**, and keep it away from them.
5. **Report honestly**: disable the control while sending; show "deleted" only after the server
   says so; on failure say it failed and that nothing was deleted.

| Thought | Answer |
|---|---|
| "The request says: when clicked, it sends DELETE" | It describes the outcome, not that one slip should be enough. |
| "A confirm dialog is annoying" | For saving, yes. For deleting an account it is the point. |
| "They can contact support to restore it" | Then say so in the dialog. Do not skip it. |

## When not to use

- Actions that are cheap to redo: closing a panel, removing a filter, clearing a search box.
- Removing an item when an undo is offered right after.
