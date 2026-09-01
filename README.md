# pvars-cli

A small CLI that reads prompt files, collects variables declared in front matter, and reports names that are never referenced.

Declare variables on a `vars:` line inside front matter, then reference them as `$name` or `${name}` in the prompt body. Strict mode exits with status 1 when it finds unused, unknown, or invalid variable names.

The scanner uses only the Python standard library.

```sh
python -m pvars prompts/*.md --strict
```
