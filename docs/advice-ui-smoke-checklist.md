# Advice UI Smoke Checklist

Use this after changes to Decision Advisor, `/decision/advice`, parser defaults, or recommendation rendering.

- Open the Decision Advisor page.
- Enter a manual flop situation and request advice.
- Confirm the result shows source, status, confidence, and spot id.
- Confirm the best action is visually prominent when available.
- Confirm every action row shows EV, frequency, and category.
- Enable fallback and confirm the UI clearly warns that it is not exact GTO.
- Disable fallback for an unknown spot and confirm it does not look like a solved GTO answer.
- Use quick text parsing and apply the parsed situation to the form.
- Confirm the recent request history updates after an advice request.
- Confirm long source/spot text does not overflow the result panel.
