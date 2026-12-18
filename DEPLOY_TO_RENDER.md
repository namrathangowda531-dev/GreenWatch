# Deploy GreenWatch on Render Free

This version uses a Render free web service and does not request a persistent disk.

## Render setup
1. Upload the contents of this folder to your GitHub repository, including `render.yaml`.
2. In Render, choose **New → Blueprint** and connect the GitHub repository.
3. Review the Blueprint and confirm that the web service plan is **Free** and that no disk or paid database is being created.
4. Apply the Blueprint and wait for the build/deploy to finish.
5. Open the `onrender.com` URL shown on the service page.
6. Test `/api/health`, registration, complaint submission, and the main dashboards.

## Free-tier limitations
- The free service can sleep when idle and may take time to wake up.
- The local filesystem is ephemeral. SQLite data and uploaded photos can be lost when the service restarts, redeploys, or is recycled. This build is for a temporary academic demonstration only; do not use it for real citizen data or important records.
- A persistent database and file storage require separate durable hosting, which may incur charges.

## Important
- This is an academic demonstration, not an official BBMP service.
- Change demo admin/worker passwords before sharing the URL.
- Do not use real citizen personal data until production security, privacy, CSRF, upload scanning, backups, and access controls have been reviewed.
- Park locations and map zones are illustrative demo data.
