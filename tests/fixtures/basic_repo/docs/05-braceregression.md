**Source:** `notes/Qwen2.5-7B-Instruct-{short,long}-ctx8192.json`

Regression fixture: a version-number-like "2.5" inside a longer reference
that itself uses brace-expansion syntax. This used to get misparsed as a
truncated "notes/Qwen2" + ".5" partial match instead of being read as the
full brace-expression it actually is.
