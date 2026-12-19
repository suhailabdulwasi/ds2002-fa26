# ACC Reality Check

**DS 2002 Fall 2026 | University of Virginia**  
**Author:** Suhail Abdulwasi (Individual Project)

## Project Overview

This project investigates whether ACC men's basketball teams' winning records reflect underlying performance or weaker schedules. It combines ESPN game results and box scores with Bart Torvik ratings through a Python ETL pipeline, SQLite database, SQL analyses, visualizations, and a deployed FastAPI service.

## Data Sources

Data collected December 16, 2026, covering completed games from November 1 through December 16, 2026.

- [Bart Torvik — 2027 Team Ratings](https://barttorvik.com/2027_team_results.csv)
- [ESPN Scoreboard API](https://site.api.espn.com/apis/site/v2/sports/basketball/mens-college-basketball/scoreboard)
- [ESPN Game Summary API](https://site.api.espn.com/apis/site/v2/sports/basketball/mens-college-basketball/summary)

## Repository Structure

| File | Description |
| --- | --- |
| DS2002_Final_Capstone_Suhail.ipynb | Complete ETL pipeline, SQL analysis, visualizations, validation and reflection |
| acc.db | Processed SQLite database |
| api/main.py | FastAPI source code |
| api/requirements.txt | API dependencies |
| README.md | Project documentation |

## Database Structure

| Table | Rows |
| --- | ---: |
| teams | 170 |
| team_crosswalk | 170 |
| crosswalk | 170 |
| games | 214 |
| team_games | 428 |
| player_games | 4,644 |
| ratings | 365 |
| **Total** | **6,161** |

Primary keys and upserts prevent duplicate records during repeated loading. Database integrity checks passed.

## Running the Notebook

1. Open the notebook in Google Colab.
2. Mount Google Drive.
3. Set up the DS2002_Capstone project directory.
4. Place the original Torvik CSV in the raw_data directory.
5. Run all cells sequentially.

The original December 16 ratings snapshot and cached ESPN responses are necessary to reproduce the exact historical dataset. The committed database and saved notebook outputs can be inspected without rebuilding the pipeline.

## Live API

**Base URL:** [https://suhailabdulwasi.pythonanywhere.com](https://suhailabdulwasi.pythonanywhere.com)

**Interactive Documentation:** [https://suhailabdulwasi.pythonanywhere.com/docs](https://suhailabdulwasi.pythonanywhere.com/docs)

| Endpoint | Description |
| --- | --- |
| /teams | Performance summaries for all 18 ACC teams |
| /teams/Virginia | Team statistics and five recent games |
| /games?date=2026-11-14 | Games on a specified date |
| /matchup?a=Virginia&b=Duke | Team comparison and predicted favorite |
| /leaders?stat=points | Player statistical rankings |

### Running the API Locally

From the Final directory, execute:

`python -m pip install -r api/requirements.txt`

`python -m uvicorn main:app --app-dir api`

Open [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs).

## Validation

- 18/18 ACC teams successfully matched across sources.
- Zero duplicate game, team-game or player-game records.
- Zero missing possession estimates.
- Successful repeated database loading.
- 47/47 API validation checks passed, including 12 HTTP status tests and 35 response-content checks.

## Key Findings

- Winning percentage and adjusted efficiency margin had a correlation of approximately 0.56.
- Louisville faced the strongest rated opponents, with an average opponent Barthag of 0.6884.
- Virginia recorded an 11–1 record and an adjusted efficiency margin of 27.22, narrowly behind Duke's 27.27.
- Adams State was the sole unmatched opponent. Its missing rating was excluded from opponent-strength calculations rather than replaced with zero.

## Limitations

Only one historical Torvik ratings snapshot was available. Consequently, none of the 214 games qualified for retrospective prediction evaluation.

Prediction accuracy is therefore undefined rather than zero. Future iterations should collect daily rating snapshots to prevent look-ahead bias and enable valid prediction evaluation.

## Decision Log and Reflection

The notebook contains 20 documented engineering and analytical decisions alongside five reflection answers addressing team matching, missing data, pipeline reliability, adjusted versus raw statistics, and individual contributions.

## Presentation

[Watch the final ACC Reality Check presentation](https://drive.google.com/file/d/1y4iDkOznNFICvyXVD9mW6HAryjaE5LMv/view?usp=sharing)
