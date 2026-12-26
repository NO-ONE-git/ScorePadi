# ScorePadi
Free JAMB and WAEC practice (English, Mathematics, Physics, Chemistry) with a news bot.

## Publish it free on GitHub
1. Create a public repository named `scorepadi`.
2. Upload these files, keeping the folders. On a phone, use Add file > Create new file
   and type the full path, e.g. `.github/workflows/update.yml`.
3. Settings > Pages > Source: **GitHub Actions**.
4. Actions tab > Update news > Run workflow.

Site: `https://YOUR-USERNAME.github.io/scorepadi/`

## Add past questions
1. Get an API key at https://aloc.com.ng and read its terms first.
2. Settings > Secrets and variables > Actions > New repository secret: `ALOC_API_KEY`.
3. Run the workflow again. Each run uses up to 12 API requests.

The 12 starter questions are original samples, not past questions.
News refreshes every 3 hours. GitHub pauses schedules after 60 days without repository activity.
