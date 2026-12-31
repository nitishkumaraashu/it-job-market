# IT Job Market in India

Which skills do tech companies in India ask for, in which cities, and at what experience level?
This project collects open jobs every day, cleans them with Python and stores them in SQLite for analysis with SQL.

**Live dashboard:** https://nitishkumaraashu.github.io/it-job-market/

**Status:** the data, the database and the web dashboard update every day. A Tableau version comes next; `dashboard/design.html` is its design, with the data of 31 December 2026.

**Latest data:** [download the database and CSV files](https://github.com/nitishkumaraashu/it-job-market/archive/refs/heads/data.zip)

## How it works

```
Greenhouse + Lever job-board APIs  ->  Python cleaning  ->  SQLite  ->  SQL views  ->  web dashboard
```

1. **Fetch** (`jobmarket/fetch.py`): downloads the open jobs of the companies in `config/companies.json` and keeps those in India. If one company fails, the rest continue.
2. **Clean** (`jobmarket/clean.py`): unifies city names, assigns a job category, reads the required years of experience and finds about 70 skills. Repeated "About us" text and a company's own products (Okta at Okta) are ignored.
3. **Store** (`jobmarket/database.py`): updates each job and records when it was first seen, last seen and closed.
4. **Analyse** (`sql/`): table definitions, views and the business questions.
5. **Show** (`jobmarket/page.py`): puts the current data into `dashboard/template.html`, a single page without external libraries.

## Run it

Needs Python 3.11 or newer. Nothing to install.

```
python run.py              # fetch today's jobs and save them
python run.py --report     # print the answers to the questions in sql/analysis.sql
python run.py --export     # write the CSV files for Tableau to data/tableau
python run.py --page       # build the web dashboard in site/index.html
python run.py --from-raw   # apply changed cleaning rules to today's download
python -m unittest         # run the tests
```

The database is `data/jobs.db`.

## Daily automation

`.github/workflows/daily.yml` runs every morning at about 09:23 India time, or from the "Run workflow" button.
It tests the code, runs `scripts/daily.sh` and saves the database and the CSV files for Tableau to the `data` branch, one commit per day. Then it publishes the dashboard on GitHub Pages.
If the internet, the repository or more than half of the companies fail, nothing is saved or published and the history stays as it was.

GitHub can start scheduled runs late or skip one when it is busy. In a public repository it also switches the
schedule off after 60 days without activity; it can be switched on again in the Actions tab.

## Data source

Job posts come from the public [Greenhouse Job Board API](https://docs.greenhouse.io/job-board.html) and
[Lever Postings API](https://github.com/lever/postings-api). Lever is called at most once per second, as its robots.txt asks.
The database keeps the title, facts taken from the text and a link to the original post, not the job description.

## Limits of the data

- It covers selected tech companies that use Greenhouse or Lever, not the whole Indian market. Large IT service companies such as TCS and Infosys are not included.
- Categories, skills and experience are found with text rules, so some jobs are classified wrongly.
- Salaries are not included because most postings do not state them.
- Trends start on the day of the first run.
- A role advertised in several cities is counted once overall and once in each city.
