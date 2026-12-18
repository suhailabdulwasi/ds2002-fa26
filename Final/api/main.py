import sqlite3
from pathlib import Path
from contextlib import closing
from datetime import date
from fastapi import FastAPI, HTTPException

app = FastAPI(
    title="ACC Reality Check API",
    description="DS2002 Capstone - Suhail Abdulwasi",
    version="1.0"
)

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR.parent / "acc.db"


def query(sql, params=()):
    with closing(sqlite3.connect(DB_PATH)) as conn:
        conn.row_factory = sqlite3.Row
        return [
            dict(row)
            for row in conn.execute(sql, params).fetchall()
        ]


TEAM_SQL = """
WITH latest_ratings AS (
    SELECT *
    FROM ratings
    WHERE snapshot_date = (
        SELECT MAX(snapshot_date) FROM ratings
    )
),

records AS (
    SELECT
        tg.team_name AS team,
        COUNT(*) AS games_played,
        SUM(tg.win) AS wins,
        COUNT(*) - SUM(tg.win) AS losses,
        AVG(1.0 * tg.win) AS win_pct,
        AVG(tg.margin) AS avg_margin,
        AVG(r.barthag) AS avg_opponent_barthag,
        COUNT(r.barthag) AS rated_opponents,
        COUNT(*) - COUNT(r.barthag) AS unrated_opponents
    FROM team_games tg
    LEFT JOIN latest_ratings r
        ON tg.opponent_name = r.team
    WHERE tg.is_acc = 1
    GROUP BY tg.team_name
)

SELECT
    rec.team,
    rec.games_played,
    rec.wins,
    rec.losses,
    rec.wins || '-' || rec.losses AS record,
    ROUND(rec.win_pct, 4) AS win_pct,
    ROUND(rec.avg_margin, 2) AS avg_margin,
    r.adj_oe,
    r.adj_de,
    ROUND(r.adj_oe - r.adj_de, 2) AS efficiency_margin,
    r.barthag,
    r.sos,
    r.adj_tempo,
    ROUND(rec.avg_opponent_barthag, 4)
        AS avg_opponent_barthag,
    rec.rated_opponents,
    rec.unrated_opponents,
    r.snapshot_date,

    CASE
        WHEN rec.win_pct >= 0.75
         AND rec.avg_opponent_barthag < 0.50
            THEN 'Strong record, weaker schedule'

        WHEN rec.win_pct >= 0.75
         AND rec.avg_opponent_barthag >= 0.50
            THEN 'Strong record, stronger schedule'

        WHEN rec.win_pct < 0.75
         AND r.barthag >= 0.85
            THEN 'Strong rating, modest record'

        ELSE 'Mixed performance'
    END AS label

FROM records rec
JOIN latest_ratings r
    ON rec.team = r.team
"""


def resolve_team(name):
    rows = query("""
        SELECT DISTINCT torvik_name AS team
        FROM crosswalk
        WHERE torvik_name IS NOT NULL
          AND (
              LOWER(torvik_name) = LOWER(?)
              OR LOWER(espn_name) = LOWER(?)
          )
    """, (name, name))

    if not rows:
        raise HTTPException(
            status_code=404,
            detail=f"Unknown team: {name}"
        )

    if len(rows) > 1:
        raise HTTPException(
            status_code=400,
            detail="Ambiguous team name. Use its Torvik name."
        )

    return rows[0]["team"]


@app.get("/")
def home():
    return {
        "project": "ACC Reality Check",
        "author": "Suhail Abdulwasi",
        "documentation": "/docs",
        "routes": [
            "/teams",
            "/teams/{team}",
            "/games?date=YYYY-MM-DD",
            "/matchup?a=Virginia&b=Duke",
            "/leaders?stat=points"
        ]
    }


@app.get("/teams")
def teams():
    return query(
        TEAM_SQL + " ORDER BY efficiency_margin DESC"
    )


@app.get("/teams/{team}")
def team_details(team: str):

    canonical = resolve_team(team)

    rows = query(
        TEAM_SQL + " WHERE rec.team = ?",
        (canonical,)
    )

    if not rows:
        raise HTTPException(
            status_code=404,
            detail="ACC team not found"
        )

    recent_games = query("""
        SELECT
            tg.game_date,
            COALESCE(
                tg.opponent_name,
                c.espn_name
            ) AS opponent,
            tg.points,
            tg.opponent_points,
            tg.margin,
            tg.win,
            CASE
                WHEN tg.neutral_site = 1 THEN 'neutral'
                ELSE tg.home_away
            END AS venue
        FROM team_games tg
        JOIN games g
            ON tg.game_id = g.game_id
        LEFT JOIN crosswalk c
            ON tg.opponent_id = c.team_id
        WHERE tg.team_name = ?
        ORDER BY g.start_utc DESC, tg.game_id DESC
        LIMIT 5
    """, (canonical,))

    return {
        "summary": rows[0],
        "last_five_games": recent_games
    }


@app.get("/games")
def games(date: date):

    return query("""
        SELECT
            game_id,
            game_date,
            home_team,
            away_team,
            home_score,
            away_score,
            neutral_site
        FROM games
        WHERE game_date = ?
        ORDER BY start_utc
    """, (date.isoformat(),))


@app.get("/matchup")
def matchup(a: str, b: str):

    team_a = resolve_team(a)
    team_b = resolve_team(b)

    if team_a == team_b:
        raise HTTPException(
            status_code=400,
            detail="Choose two different teams"
        )

    def get_rating(team):
        rows = query("""
            SELECT
                team,
                record,
                barthag,
                adj_oe,
                adj_de,
                ROUND(adj_oe - adj_de, 2)
                    AS efficiency_margin,
                snapshot_date
            FROM ratings
            WHERE team = ?
            AND snapshot_date = (
                SELECT MAX(snapshot_date)
                FROM ratings
            )
        """, (team,))

        if not rows:
            raise HTTPException(
                status_code=404,
                detail=f"No rating for {team}"
            )

        return rows[0]

    ra = get_rating(team_a)
    rb = get_rating(team_b)

    if ra["barthag"] > rb["barthag"]:
        favorite = team_a
    elif rb["barthag"] > ra["barthag"]:
        favorite = team_b
    else:
        favorite = None

    return {
        "team_a": ra,
        "team_b": rb,
        "favorite": favorite,
        "efficiency_margin_gap": round(
            abs(
                ra["efficiency_margin"]
                - rb["efficiency_margin"]
            ), 2
        )
    }


@app.get("/leaders")
def leaders(stat: str = "points"):

    allowed = {
        "points": "points",
        "rebounds": "rebounds",
        "assists": "assists",
        "steals": "steals",
        "blocks": "blocks"
    }

    stat = stat.lower()

    if stat not in allowed:
        raise HTTPException(
            status_code=400,
            detail={
                "message": "Invalid statistic",
                "allowed": list(allowed.keys())
            }
        )

    column = allowed[stat]

    rows = query(f"""
        SELECT
            pg.player_id,
            pg.player_name,
            pg.team_name AS team,
            COUNT(*) AS games_played,
            COUNT(pg.{column}) AS games_with_stat,
            ROUND(AVG(pg.{column}), 2) AS per_game
        FROM player_games pg
        JOIN team_games tg
            ON pg.game_id = tg.game_id
            AND pg.team_id = tg.team_id
        WHERE tg.is_acc = 1
        GROUP BY
            pg.player_id,
            pg.player_name,
            pg.team_name
        HAVING COUNT(pg.{column}) > 0
        ORDER BY per_game DESC,
                 games_played DESC,
                 pg.player_name
    """)

    return {
        "stat": stat,
        "players": rows
    }