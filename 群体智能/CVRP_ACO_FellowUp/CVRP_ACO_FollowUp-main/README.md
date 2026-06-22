# CVRP_ACO_FollowUp

Follow-up reproduction of `onRubik/CVRP-ACO` for a Swarm Intelligence course project.

This version keeps the original idea:

- solve CVRP with ACO
- store points, distances, and routes in SQLite
- visualize routes with Flask + Plotly

It also adds a cleaner course-demo flow:

- built-in demo data in `data/demo_points.csv`
- no API key required for basic use
- map falls back to straight-line mode when `ORS_API_KEY` is missing
- clearer result-set status on the dashboard

## Project Structure

- `main.py`: start the Flask app
- `website/utils.py`: prepare demo data and build distance permutations
- `website/cdvrp.py`: run the ACO solver
- `website/views.py`: Flask routes and dashboard APIs
- `data/demo_points.csv`: built-in demo points
- `data/demo_input.csv`: demo input list

## Quick Start

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe website\utils.py prepare_demo db_path=instance/vrp_db.db
.\.venv\Scripts\python.exe website\cdvrp.py run_aco dvrp_id=demo_route in_file=data/demo_input.csv db_path=instance/vrp_db.db origin=DEPOT_SH max_pall=22 max_lbs=38000 n_ants=35 n_iterations=120 alpha=1 beta=3 evaporation_rate=0.35 Q=120 seed=2026 overwrite=true
.\.venv\Scripts\python.exe main.py
```

Open:

```text
http://127.0.0.1:5000/
```

## Simplest Demo Flow

If you only want to show the project:

1. Start the app with `.\.venv\Scripts\python.exe main.py`
2. Open the dashboard in the browser
3. Click `Prepare Demo Data`
4. Click `Run ACO Demo`
5. The page will auto-select and load `demo_route`

## Optional ORS Support

If you want real road geometry instead of the local straight-line fallback:

```powershell
$env:ORS_API_KEY="your_api_key"
.\.venv\Scripts\python.exe main.py
```

## Run Commands

The minimal commands are also listed in `command_steps.txt`.
