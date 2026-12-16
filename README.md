# Emerge Dynamics Private Company Dashboard

`index.html` is the published dashboard page for https://emergedynamics.com/dashboard/.

- A weekly Claude scheduled task refreshes the data each Monday morning (US Eastern), checks the page, and commits the new `index.html` here.
- The Bluehost server copies `index.html` from this repository into `public_html/dashboard/` once an hour with a cPanel cron job. It replaces the live file only when the download succeeds and the new file differs.
- The master copy and the maintenance guide live in the Claude project "Emerge Dynamics Small Business Dashboard" (the page is now called the Private Company Dashboard) (`dashboard/Small-Business-Dashboard.html`, `dashboard/update-guide.md`).

Do not rename `index.html` or change the default branch (`main`); the server cron job depends on both.
