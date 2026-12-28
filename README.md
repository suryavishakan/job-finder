# My Job Finder

Scans thousands of company job boards every 5 minutes, alerts your phone, and has a resume tool that scores your resume against each job and rewrites it with AI.

## Setup (about 10 minutes, free)

1. **Phone:** install the **GitHub** app (App Store or Play Store) and sign in. In the app: Profile > Settings > Notifications, and turn on push notifications.
2. **GitHub on the web:** create a new **public** repository (public = unlimited free runs). Upload everything in this folder, including the hidden `.github` folder (Mac Finder: Cmd+Shift+.).
3. **Test the alert:** Actions tab > Find jobs > Run workflow > tick the test box > Run. In about a minute your phone should buzz with a "Job alerts" notification, and you'll get an email too.
4. **Find companies:** Actions > Discover companies > Run workflow. This takes 10-40 minutes and fills `discovered.txt` with thousands of company job boards (Hacker News "Who is hiring" threads + the Common Crawl web index). It then repeats every Monday by itself.
5. **Start scanning:** Actions > Find jobs > Run workflow (box unticked). It then keeps itself going: each run checks every 5 minutes for about 50 minutes, and the next run starts right behind it. You'll see a few "canceled" runs in the list. That's normal.
6. **Job page + resume tool:** Settings > Pages > Deploy from a branch > main > / (root). Open `https://YOUR-USERNAME.github.io/REPO-NAME/`

The first scan of each company is silent so you don't get hundreds of alerts. After that you only hear about new jobs. Alerts arrive as comments on one issue called "Job alerts" in your repo. Each lists the new jobs with tap-to-open links. If notifications are slow, make sure you're "Watching" the repo (Watch > All activity).

Optional: if you'd rather use the ntfy app, add a repo secret called `NTFY_TOPIC` (any long random name, subscribed to in ntfy) and you'll get those pushes too.

## The job page

A sidebar and cards in a dashboard style. Sort by newest, highest or lowest salary, or best resume match. Filter by minimum salary, posted date (24 hours or 3 days), remote, or jobs with a listed salary. Mark jobs Opened, Applied or Skipped (saved in your browser). The "Checked X min ago" badge turns amber or red if checks fall behind.

Salary comes from the company's own posting when it lists one, otherwise from a pay range written in the job text. Many jobs show "—" because the company didn't publish pay. Posted dates come from the job system when available. Match % appears once you've pasted your resume in the Resume tool.

## Resume tool (the Tailor button next to each job)

- Paste your resume once (it stays in your browser only). The match score updates as you type.
- Tap missing keywords you truly have, then press **Tailor with AI**. The AI is told to use only facts in your resume plus the skills you confirmed, and never to invent anything.
- The result appears in the same layout as your original resume (same font, headings, bold style, one letter page). Tap the page to fix any word.
- **Download PDF** opens your print screen. Choose "Save as PDF" and turn headers and footers off. The file is named like `Your_Name_Resume_Company.pdf`, and the text can be read by ATS systems.
- **PDF of my resume as is** formats your resume in that layout with no changes.
- It needs your own Anthropic API key (tap "API key"), stored only in your browser. Each rewrite costs a few cents.
- The score is a keyword-coverage estimate, not what a real ATS reports. Read the result before you send it.

## Changing things

- `config.json`: `titles` (roles to alert on), `exclude` (add "senior" to skip senior roles), `locations`, `exclude_locations`, `job_boards`
- `companies.txt`: your own picks, `greenhouse:NAME`, `lever:NAME` or `ashby:NAME` (NAME is in the careers URL)

## Good to know

- Each run checks every known board. Boards that don't exist are skipped for 14 days.
- Checks run every 5 minutes while the workflow is going. If you ever see "Checks are delayed" on the page, open the Actions tab to see what happened. Each check also saves a small status file, so your repo gets a commit every 5 minutes. That's expected.
- Not covered: companies on Workday or their own careers site.
- The repo is public, so the job list is public. Don't put your resume or personal info in the repo.
