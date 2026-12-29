# Security policy

## Reporting a vulnerability

Please do **not** open a public issue. Use GitHub's private reporting:
**Security → Report a vulnerability** on this repository.

## Operational guidance

- Never commit `.env` or `*.pem`; both are git-ignored.
- Set a strong `POSTGRES_PASSWORD` and `ADMIN_API_KEY` before exposing anything.
- Back up the `corekeys` volume: losing the Ed25519 key invalidates verification of past signatures
  against any newly generated key.
- Terminate TLS in front of the stack and use mTLS (or a mesh) for gRPC across hosts.
