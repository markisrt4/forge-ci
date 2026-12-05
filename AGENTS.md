# Development and validation

Work on the existing approved branch. Fetch and fast-forward before testing.
For Python development, apply safe corrections before formal validation:

```sh
forge-ci fix
forge-ci validate
```

Review the resulting diff before committing. Do not use unsafe Ruff fixes or
publish corrections automatically without explicit approval. Use the existing
quality environment and run hardware-independent tests on supported runners.
Do not dispatch central CI merely because a feature branch was pushed. Report
local validation results and the pushed revision; the maintainer initiates
formal CI. Explicit agent dispatch requires trusted repository opt-in.
