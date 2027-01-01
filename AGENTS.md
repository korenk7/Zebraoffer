
# Staging copy safety rules

- This checkout is used only by `/home/zebraadmin/zebra-staging`.
- Do not modify, deploy to, or connect to production at `/opt/zebra-offer`.
- Production backup procedures apply only before changes to production,
  not before staging-only changes and tests.
- Never copy production secrets or data into staging. Do not print secrets.
- Do not deploy to production or change the `main` branch without approval.
