# How To Get Advice

The practical flow is:

1. Open the Decision Advisor page.
2. Enter hero cards, board cards, stacks, pot, position, street, and action history.
3. Choose whether similar spots, auto-queue, or fallback are allowed.
4. Click the recommendation button.
5. Read the source label before trusting the result.

## What Is Reliable Now

The best answer is `source=library`: an exact solved spot already exists in the local database.

`source=similar_library` is useful for study, but it is not exact GTO for the current hand.

`source=mock_fallback` is only a preliminary estimate. It helps test the app flow, but it is not a real solver answer.

`source=queued` means the app accepted the spot and created a solver job, but no ready recommendation exists yet.

## How To Improve Answers

Populate the solved spot database:

1. Generate or import spot packs.
2. Run batch solves.
3. Activate a high-quality knowledge-base build.
4. Re-run `/decision/advice` for the same situation.

The app becomes closer to a GTO Wizard-like advisor as the solved spot library grows.

## API Example

```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/decision/advice -ContentType application/json -Body (Get-Content .\example-advice-request.json -Raw)
```

The response includes `best_action`, all action options, Russian explanation, warnings, and next steps.
