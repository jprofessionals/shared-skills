# Cloudflare Tunnel and Access for self-hosting

Read this when Q5 lands on a self-hosted server. JPro recommends a Cloudflare
Tunnel in front of every self-hosted service: the server needs no open inbound
ports, and Cloudflare Access puts a login in front of the hostname before the
application's own sign-in. Create the Access application before the DNS
record, so the hostname is never reachable without a login.

## The API token

Verified in the Cloudflare dashboard on 2026-11-29. The owner creates the
token; an agent never sees its value.

1. Use an **account** token, so it is not tied to one person:
   **Manage Account → Account API Tokens → Create Token → Custom token**.
   Check the account switcher first: the token works only in the account that
   owns the zone and Zero Trust.
2. Name it `<owner>_tunnel-access-dns_<zone>`.
3. Policy 1, scope **Specified Domains → `<zone>`**:
   - **DNS** → Edit
4. Policy 2, **+ Add policy**, scope **Entire Account**:
   - **Access** → Edit ("Can read and edit Cloudflare Access applications and
     policies")
   - **Cloudflare One Connector: cloudflared** → Edit (the tunnel permission)
   - **Access: Organizations, Identity Providers, and Groups** → Read
5. Expiration: 90 days, with renewal planned.
6. Press **Create** and paste the token straight into the project's encrypted
   secrets (for example SOPS). It is shown once. Never paste it into a chat.

## Gotchas

- **The editor's names are not the API's names**, and its search box finds only
  the editor's names.

  | Editor | API permission group |
  | --- | --- |
  | DNS → Edit | DNS Write |
  | Access → Edit | Access: Apps and Policies Write |
  | Cloudflare One Connector: cloudflared → Edit | Cloudflare One Connector: cloudflared Write |
  | Argo Tunnel (Legacy) | Cloudflare Tunnel, the old name: do not pick it |

- **A zone-scoped policy hides account permissions.** Tunnel and Access appear
  only in a policy scoped to the account, so they need the second policy.
- **"Access: Apps and Policies" exists for both scopes.** Pick the account one;
  Access applications and reusable policies live on the account.
- **The token stays on the operator's machine** and in encrypted secrets. A
  server gets only its own run-only tunnel credentials.
- **Keep the tunnel secret out of infrastructure-as-code state.** If OpenTofu or
  Terraform creates the tunnel, its secret is stored in state. Create the
  tunnel once with a script that writes the credentials straight into encrypted
  secrets, and let the IaC tool manage only the Access application and the DNS
  record.
- The API names every permission group at
  `GET /accounts/<account-id>/tokens/permission_groups`.
