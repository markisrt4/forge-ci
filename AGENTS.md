# Development and validation

Work on the existing approved branch. Fetch and fast-forward before testing.
For Python development, apply safe corrections before formal validation:

```sh
forge-ci fix --push
```

Use this publication command when authorized to push to the existing branch.
It validates before publishing. Use forge-ci fix and forge-ci validate separately
when publication is not authorized. Never use unsafe Ruff fixes. Use the existing
quality environment and run hardware-independent tests on supported runners.
Do not dispatch central CI merely because a feature branch was pushed. Report
local validation results and the pushed revision; the maintainer initiates
formal CI. Explicit agent dispatch requires trusted repository opt-in.
