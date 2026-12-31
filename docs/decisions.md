# Decisions

Each entry gives the decision, the reason and what we gave up.

## Fixed at the start (31 December 2026)

- **Python and Django 5.2, with server-rendered pages.**
- **Leaflet map with OpenStreetMap tiles.**
- **Bucharest only, with at least 300 restaurants from OpenStreetMap.** They are
  corrected by hand in the Django admin. No Google Places content is stored.
- **The model is trained offline with scikit-learn on the Yelp Open Dataset.**
  The website only loads exported weights.

## Step 1: project setup (31 December 2026)

### 1. Deploy and test the ML approach early
- **Decision:** after setup, deploy a bare app and run a quick Yelp experiment
  before building the features.
- **Reason:** hosting and ML are the riskiest parts, and there are 9 days until
  the app must be online.
- **Trade-off:** visible features start slightly later.

### 2. SQLite locally, PostgreSQL in CI and production
- **Reason:** nothing to install locally, while CI runs the tests on the same
  database type as production.
- **Trade-off:** local and production databases are not identical, so some
  problems may only appear in CI.
- **Rejected:** PostgreSQL everywhere (more setup) and SQLite everywhere (needs
  a host with a persistent disk).

### 3. `uv` with a lockfile for dependencies
- **Reason:** exact, repeatable versions, and ML packages stay off the web
  server.
- **Trade-off:** one more tool to install.
- **Rejected:** `pip` with requirements files, where versions drift more easily.

### 4. pytest with pytest-django, and Ruff
- **Reason:** short, readable tests, and one tool for linting and formatting.
- **Trade-off:** extra development dependencies.
- **Rejected:** Django's own test runner, which needs wordier tests.

### 5. Four Django apps and a separate `ml/` folder
- **Decision:** `accounts`, `restaurants` (including ratings), `recommendations`
  and `pilot`.
- **Reason:** each app has one clear purpose, without too many small pieces for
  one developer.
- **Trade-off:** a few more files than a single app.
- **Rejected:** one app, which would mix unrelated code.

### 6. Romanian interface, English code and README
- **Reason:** it suits most pilot users, and an unfamiliar language could affect
  the timing results. Supporting both languages means translating every text.
- **Trade-off:** international readers rely on the README and its screenshots.

### 7. Planning documents stay out of git
- **Reason:** the repository is public and the documents contain teammates'
  names and the group number.
- **Trade-off:** they must be shared and backed up separately.

### 11. One settings file, with values from the environment (`django-environ`)
- **Reason:** one place to look, and secrets never appear in the code. The app
  refuses to start without a secret key, and debug mode is off unless enabled.
- **Trade-off:** one small dependency.
- **Rejected:** separate local and production files, which can drift apart, and
  plain `os.environ`, where we would parse database addresses ourselves.

### 12. Custom user model from the first migration
- **Decision:** `accounts.User` starts identical to Django's own user.
- **Reason:** changing the user model after tables exist is difficult.
- **Still open:** whether people log in with an email or a username (step 3).

## Step 1b: bare deployment (31 December 2026)

### 13. Render for the app and Neon for PostgreSQL, both free and in Frankfurt
- **Reason:** no cost, data stored in the EU, and Neon's free database does not
  expire, so the demo can stay online after the project ends.
- **Trade-off:** the app sleeps after 15 minutes without visitors and takes about
  a minute to wake. This must not count in the pilot's timing results. Both
  companies must be named on the privacy page.
- **Rejected:** Render for both (its free database expires after 30 days), a paid
  always-on plan for the pilot, Railway, PythonAnywhere and Heroku.

### 14. Deploy automatically after CI passes on `main`
- **Reason:** broken code is less likely to go live, and nothing is forgotten.
- **Trade-off:** every push changes the live site, so pause it during the pilot.
- **Rejected:** manual deployment.

### 15. Gunicorn and WhiteNoise
- **Reason:** Django's own server is not meant for production. Gunicorn runs the
  app and WhiteNoise serves static files, with no extra service.
- **Trade-off:** slower for static files than a CDN, which does not matter here.
- **Rejected:** a separate file host.

## Step 1c: Yelp data (31 December 2026)

### 8. Stream the raw reviews into Parquet with `pyarrow`
- **Decision:** read the review file in chunks and keep only the user,
  restaurant, stars and date of restaurant reviews.
- **Reason:** the file is too large to load at once. Parquet is small, fast to
  read and keeps column types.
- **Also dropped:** Yelp's average rating and review count for each restaurant,
  because they include ratings from the future test period.

### 9. Use Philadelphia, New Orleans and Nashville
- **Reason:** shows whether results hold across different cities and still runs
  quickly. The other cities stay untouched, so one can later test the model on a
  city it has never seen, which is the situation with Bucharest.
- **Trade-off:** slightly more to report than with one city.
- **Rejected:** Philadelphia only (may learn one city's habits) and all 11 cities
  (slower, with very different city sizes).

### 10. At least 5 reviews per user in a city
- **Decision:** count only reviews from before the test period.
- **Reason:** enough history for a reasonable taste profile while keeping many
  test users. Counting later reviews would leak future information.
- **Trade-off:** results do not describe users with fewer ratings. The app uses
  the questionnaire for new users.

### 16. Split by calendar year: learn from 2017, tune on 2018, test on 2019
- **Reason:** similar years, all before COVID changed restaurant habits. User
  profiles use only reviews from before each period.
- **Trade-off:** ignores the most recent data.
- **Rejected:** splitting at the latest reviews, which COVID affects.

### 17. "Liked" means 4 or 5 stars
- **Reason:** the usual meaning, with more examples than 5 stars only.
- **Trade-off:** a weaker signal than 5 stars only.

### 18. Include popularity, and also measure the model without it
- **Reason:** popularity is hard to beat, but the app starts with no ratings. The
  second score shows how the app behaves on its first day.
- **Trade-off:** two scores to explain instead of one.
- **Rejected:** leaving popularity out completely.

### 19. Features: cuisine, price, similarity and distance to liked restaurants
- **Reason:** all can be calculated for both Yelp and Bucharest, and each can be
  explained to a user. Distance stays only if it helps on the tuning year.
- **Trade-off:** new users must choose an area, or distance is ignored for them.

### 20. Learn from random unvisited restaurants as well as low ratings
- **Reason:** this matches the real task of choosing 10 from a whole city.
- **Trade-off:** some random examples may be places the user would like.
- **Rejected:** learning only from rated restaurants, which predicts star ratings
  instead of finding good options.

### 21. Feature code in plain Python, in `recommendations/features.py`
- **Reason:** training and the website use exactly the same code, and the website
  needs no ML packages.
- **Trade-off:** slower than NumPy during training.

### 22. Add recent popularity and average rating, with two baselines
- **Decision:** add ratings from the last 12 months and a smoothed average rating.
  Compare the model with both the most popular and the recently popular
  restaurants.
- **Reason:** the second, stricter baseline shows how much of any gain comes from
  personalisation and how much from recency.
- **Also changed:** cuisines are compared with their share of the city, and
  distance uses all the places a user visited, not only the liked ones.
- **Trade-off:** the new features have no effect until local users add ratings.
- **Rejected:** "people who liked X also liked Y", which needs far more local
  ratings than the pilot can collect.

## Open questions

- Do the planning targets still apply to the shorter pilot? They are 30 users,
  70% relevant recommendations, 4/5 satisfaction, 30% less time and 300 ratings.
- How may we publish the weights and results? Yelp's terms (section 3) require
  its approval before academic results are presented publicly, and say to allow 5
  business days. Section 5 says works derived from the data belong to Yelp. Both
  stay out of the public repository until this is settled.
