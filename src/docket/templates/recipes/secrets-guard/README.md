# secrets-guard

## What it is for

Keep credentials out of files and tool calls. An agent debugging a failing build, or one following
an instruction smuggled into its context, can read a real credential and then write it where it
should never live (a `.env` file or a private key in the repository) or carry it in the text of a
tool call. This policy pack blocks both: path-shaped rules catch the first whatever the file holds
(an empty `.env` is as sensitive a target as a full one), and text-shaped rules catch the second
whichever tool carries it, `bash` included.

## What it adds

Two guardrail policies, for every role, and nothing else: no member, role or pipeline. Each one
blocks.

- `policies/secrets-guard-block-paths.yaml`: a `write` or `edit` to `**/.env*`, `**/*.pem`,
  `**/*.key`, `**/id_rsa*` or `**/*.p12`.
- `policies/secrets-guard-block-credential-text.yaml`: any tool call whose rendered text carries a
  private-key header, an AWS access-key id, or an `sk`-prefixed bearer token.

## How to use it

```bash
docket init --recipe secrets-guard    # a new pod for the current repository
docket pod update secrets-guard       # onto an existing pod
```

`docket pod update` checks both policy files before it writes anything and is safe to run again;
`--dry-run` shows the plan without writing.

See it fire:

```bash
docket pod check "" --role implementer --tool write --arg path=config/.env    # blocks
docket pod check "" --role implementer --tool write --arg path=README.md      # allows
```

To undo:

```bash
rm ~/.docket/config/pods/<project>/policies/secrets-guard-block-paths.yaml
rm ~/.docket/config/pods/<project>/policies/secrets-guard-block-credential-text.yaml
```

## What it does not do

- It carries no output rule: docket already redacts credentials from a hop's output, with or
  without this pack.
- It matches shapes, not secrets: a credential in another format passes, and a test fixture that
  looks like a key is blocked.
- It covers the tool calls docket dispatches for agents, not the whole machine.
