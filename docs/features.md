# Features

## Automation

* **Daily autopilot.** Switch on **Automatic search** in Settings and pick a time. Stellenpilot sets up Task Scheduler on Windows or cron on macOS and Linux for you. The dashboard does not need to be open. A search missed because the computer was off runs when you log in or open Stellenpilot. Doing it by hand: [docs/scheduling.md](https://github.com/srvskr1/stellenpilot/blob/main/docs/scheduling.md)
* **Company watchlist.** Switch on the ready made list of about 200 companies with offices in Germany, or add your dream companies that use Greenhouse, Lever, Ashby, Personio, SmartRecruiters or Workable. Their new roles often appear here before they reach the job boards.
* **Email sync.** Read only. Connect Gmail (or GMX, web.de and others) in **Settings, Email** with your address and an app password, in about 2 minutes, and statuses move forward as replies arrive. It never sends, deletes, moves or labels mail. If your Google account has no app passwords, use your own Google key file instead: run `stellenpilot gmail --install` in a terminal, then follow the steps the dashboard shows. Details: [docs/gmail.md](https://github.com/srvskr1/stellenpilot/blob/main/docs/gmail.md)
* **Daily digest** to Telegram or email: top new matches, documents ready to send, interviews. See [docs/digest.md](https://github.com/srvskr1/stellenpilot/blob/main/docs/digest.md)
* **Jobs you found yourself.** Paste a link or the ad text from LinkedIn, a friend or anywhere, and the AI scores and tailors it like the rest.

## The dashboard

Five calm pages, in your browser, on your computer:

* **Today**: your job hunt on one page. Pick 4, 8 or 12 weeks and Compare with the weeks before. Five numbers (new matches, applied, reply rate, average match, interviews) drive a weekly chart; tap a bar to read that week. Below it: when an offer could come (a simulation from your pace and your funnel, with a slider for applications a week), Apply next (your best new matches, ordered by match or For you, which learns from your swipes), skills in demand (rising or falling, tested so noise stays grey), why your CV misses jobs, and how many matches a skill would add. Then Ready to apply, the swipe cards for new jobs, Coming up, your applications ranked by match, stage or waiting time, where applications stop, the German level jobs ask for, a breakdown by source, job type and city with reply rates and their likely range, and when jobs are posted. The agent office shows while a search runs. Problems you can fix show as one line at the bottom of the page.
* **Jobs**: every job with its score, why it fits, honest gaps, your documents, notes and interview prep. Filter by word, source, type, place, day, match or status, and see which tools of the ad you have, which ones you are missing, and what the job would score with each of them.
* **Applications**: a board you drag cards across (Applied, Interview, Offer, Rejected).
* **My CV**: your profile, with tips to improve your matches.
* **Settings**: seven tabs (what you are looking for, job sources, the AI, CV and letters, the daily search, email, and the app itself), each with a short status line. Job titles and excluded words are chips, distance is a slider, and every change saves by itself. Step by step help for every key.

Something broken? **Report a bug** in the sidebar or in Settings opens the bug report form on GitHub.


[Back to the README](https://github.com/srvskr1/stellenpilot#readme)
