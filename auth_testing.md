# Authentication testing notes

- Admin authentication uses Emergent-managed Clerk email/password.
- Admin APIs require a valid Clerk bearer token and an app database role of `admin`.
- The verified email in `ADMIN_EMAIL` receives admin role only on first sign-in.
- Anonymous admin API calls must return 401; authenticated `member` calls must return 403.
- Automated password sign-in can be blocked by Clerk bot protection. Use Clerk development API session tokens and sign-in tickets for tests.
- Public menu, checkout, and order-status lookup remain accessible without admin sign-in.