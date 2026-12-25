# 0009: Protect tender content on public static hosting

- **Status:** Accepted
- **Date:** 2026-12-25

## Context

A personal GitHub Pages deployment has no native password gate. The old portal and its first snapshot were public. A password check in JavaScript alone leaves JSON readable.

## Decision

Publish only an unlock screen and an authenticated encrypted bundle. Use Node and browser Web Crypto with PBKDF2-SHA256 (600,000 iterations), a random 16-byte salt, AES-256-GCM and a fresh 12-byte IV. Use a high-entropy shared password via the PORTAL_PASSWORD Actions secret. Never store the password or decrypted content in browser storage. Keep current indexes out of Git in plaintext. Stage only ciphertext on automated updates.

## Consequences

- **Positive:** Direct requests cannot retrieve new plaintext indexes or attachments.
- **Trade-offs / Risks:** Public ciphertext allows offline password guesses. Previous public versions cannot be recalled. Repository code and the unlock screen remain visible. Anyone with the password can share the content. Trusted workflow editors and the build runner can access the secret. Password rotation requires re-encryption.
