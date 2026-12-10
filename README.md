# oasis

A campus marketplace API built around a geographic database. It stores US
states and cities, and lets users post **listings** in a city, search them
(including by distance), and send **purchase requests** that the seller can
accept or reject. An accepted request puts the listing on hold (`pending`).

Built for NYU's Software Engineering course. The API reference is in
[docs/api.md](docs/api.md).

## Tech stack
- Python 3.9+ (CI runs 3.13)
- API: Flask and flask-restx (Swagger docs)
- Database: MongoDB, only through `data/db_connect.py`
- Testing: pytest (with coverage)
- Lint: flake8
- Build: make
- CI/CD: GitHub Actions
- Deployment: PythonAnywhere
- Frontend: React (in `frontend/`)

## Project layout
| Directory | What it holds |
|-----------|---------------|
| `server/` | Flask app: endpoints, permissions, HATEOAS links |
| `states/` | State data, queries and data dictionary |
| `cities/` | City data, queries, data dictionary and distance search |
| `listings/` | Marketplace listings: queries and data dictionary |
| `purchase_requests/` | Purchase requests: queries and data dictionary |
| `users/` | Users and their hashed auth codes |
| `security/` | Who may do what (`is_permitted`) |
| `data/` | MongoDB connection, CSV loader and demo data |
| `common/` | Shared helpers (geography) |
| `frontend/` | React app |
| `docs/` | API reference and setup notes |

Each Python package has the same shape: `query.py` (the logic), `tests/`, and a
`makefile` that runs its lint and tests.

## Getting started
```bash
git clone https://github.com/daudiqb/oasis.git
cd oasis
python3 -m venv venv
source venv/bin/activate
export PYTHONPATH="$PWD"
make dev_env
make all_tests
./local.sh
```
Open http://127.0.0.1:8000/ for the interactive API documentation (Swagger).
Stop the server with Ctrl+C. Do the `source` and `export` lines again in every
new terminal.

## Database
The app uses a local MongoDB by default. To set one up on Windows with WSL, see
[docs/InstallingMongoDBOnWSL.md](docs/InstallingMongoDBOnWSL.md).

| `CLOUD_MONGO` | Database used |
|---------------|---------------|
| unset or `0` | MongoDB on `localhost:27017` |
| `1` | MongoDB Atlas; also set `MONGO_HOST`, `MONGO_USER`, `MONGO_PASSWD` |

```bash
export CLOUD_MONGO=1
export MONGO_HOST='<cluster address, ask a teammate>'
export MONGO_USER='<database user>'
export MONGO_PASSWD='<ask a teammate>'
```
The cluster address, user and password all come from the environment, so
none of them are in the code. Never commit them to the repository.

### Loading local MongoDB
Start MongoDB locally on `localhost:27017`, activate your virtual environment,
and install the dependencies with `make dev_env`. From the repository root:

```bash
make load_db
```

This loads the bundled CSVs into the `states` and `cities` collections in
`seDB`. The target forces local MongoDB (`CLOUD_MONGO=0`). It inserts missing
records without changing existing records, so you can run it again safely.
Both CSVs are validated before insertion. Database failures can leave a partial
import; rerun the command after restoring the connection.

The states CSV contains 50 states (DC and PR are excluded); population, capital,
and area use zero/empty defaults. The cities CSV contains three starter cities:
Brooklyn, Manhattan, and Jersey City. To load a larger dataset:

```bash
make load_db CITIES_CSV=/path/to/cities.csv
```

Cities CSV columns are `name,state_code,latitude,longitude`; each city must
reference a state in the states CSV. Existing city identity is name plus state
code. You can also override `STATES_CSV` (columns `Abbrev,State`) and `PYTHON`.

### Loading demo marketplace data
After `make load_db`, add sample listings and purchase requests for a demo:

```bash
make seed_demo
```

It creates 3 demo users (`alice@example.com`, `bob@example.com`,
`carol@example.com`), 4 listings and 5 purchase requests in different states
(pending, accepted, rejected, cancelled), and skips any that already exist, so
it is safe to run again.

Each new user gets a random auth code, printed once when the script runs
(only its hash is stored, and nothing is written to the repository). Save it
to log in as that user. A lost code can be replaced with `new_auth_code`
from `users.query`.

## Using the API
Reading is open. Writing needs your email in the `X-User-Email` header:

```bash
curl http://127.0.0.1:8000/listings?state=NY

curl -X POST http://127.0.0.1:8000/listings \
  -H 'Content-Type: application/json' -H 'X-User-Email: you@nyu.edu' \
  -d '{"title": "Desk lamp", "price": 12.5, "city": "Brooklyn",
       "state_code": "NY", "seller_id": "you@nyu.edu"}'
```

- **Permissions:** creating, updating and deleting states, cities and listings
  is checked by `security.is_permitted`. Purchase requests are private to
  their buyer and seller.
- **Links:** responses carry a `_links` object (HATEOAS) pointing to related
  records and the actions available, so clients can follow links.
- **Data dictionaries:** `GET /states/fields`, `/cities/fields`,
  `/listings/fields` and `/purchase-requests/fields` describe each record.
- **Reference:** every endpoint, its fields and status codes are in
  [docs/api.md](docs/api.md), checked against the Swagger spec by a test.

## Testing and quality
```bash
make all_tests          # lint and test every package, as CI does
cd server && make tests # one package
```
`make tests` runs flake8 first, then pytest with coverage. The server package
must stay at 100% coverage or its tests fail. Most tests fake the database, but
some packages (such as `cities`) read a real MongoDB, so start it first (see
Database above). CI starts a MongoDB container for the same reason.

## Deployment

The Flask API runs on PythonAnywhere. Open the
[live Oasis API](https://sriebum.pythonanywhere.com/) for interactive Swagger
documentation.

A push to `master` or a manual run on `master` triggers deployment after
`make all_tests` passes against a MongoDB container. Pull requests run the same
checks. In [the GitHub Actions workflow](.github/workflows/main.yml),
`deploy.sh` connects to PythonAnywhere over SSH and runs `rebuild.sh`, which
fast-forwards the server checkout to `origin/master`, installs Python
dependencies in the server virtual environment, and reloads the web app.
The workflow uses the `PA_USER` Actions variable and the `PA_SSH_PASSWORD`
Actions secret.

After deployment, check that Swagger loads and that the API responds:

```bash
curl --fail --silent --show-error https://sriebum.pythonanywhere.com/hello
```

The expected response is `{"hello": "world"}`.

## Running the frontend
```bash
cd frontend
npm install
npm run dev
```
The React app talks to the Flask API, so start the API first with
`./local.sh`.
