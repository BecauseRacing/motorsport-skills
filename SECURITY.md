# Security policy

## Report a vulnerability

Report it privately through
[GitHub](https://github.com/BecauseRacing/motorsport-skills/security/advisories/new)
(**Security** tab, **Report a vulnerability**). Do not open a public issue.

Say what is affected, how to reproduce it and what an attacker gains. A sample
file helps. We aim to reply within a week.

## What counts

- A crafted tune, project, log or definition file that makes a script in a
  skill run code, write outside the files it was given, or connect to a network
  or an ECU.
- Skill text that makes an agent do something the user did not ask for, such
  as writing to an ECU, running a command or sending data out.
- A problem in the CI workflow or the generated manifests that would let
  someone change what users install.

## What does not

A wrong fact, value or method in a skill is a bug, not a vulnerability, even
when it could damage an engine. Open a public issue with the **Wrong or missing
fact** form, so others can see it and check the fix.

## Supported versions

Only the latest version on `main` gets fixes.
