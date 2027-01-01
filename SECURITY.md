# Security

**Found a security problem?** Please don't open a public issue. Use [Report a vulnerability](https://github.com/Deovandski/Repo-Badges/security/advisories/new), which only I can read.

Fixes go into the newest version, and `@v1` takes them by itself.

## What the action can do

- It needs `contents: write` in the one job that publishes, and only pushes to the branch you name (`badges`). It refuses a branch that holds something else. Give no other job that permission.
- With `publish: "false"` it writes no branch and needs no permission beyond reading.
- It sends nothing anywhere except to your own repository, and downloads nothing.
- To be sure the code never changes under you, use the full commit of a release instead of `@v1`.
