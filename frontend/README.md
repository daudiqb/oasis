# Oasis frontend

The React app for the Oasis campus marketplace. It talks only to our Flask API;
it has no data of its own.

## What it does

- **Browse listings**: search by title, and filter by state and status.
- **List an item**: post a listing. Pick a state, then one of its cities.
- **Request to buy**: ask a seller for an available item, with an optional
  message.
- **Requests for my listings**: sellers accept or reject the requests they get.
- **Near me**: listings within some miles of your location, closest first. If
  you don't share your location, pick a city instead.

Enter your email in the **Your email** box at the top. The app sends it to the
API in the `X-User-Email` header, and remembers it in this browser. Anyone can
send a purchase request, but only users on the API's permission list can
create listings.

## What you need

- Node.js 20.19 or newer (`node --version` to check), which comes with `npm`
- A running Flask API: on your machine, or our cloud server

## Run it against the local Flask server

1. Start MongoDB on `localhost:27017`. With Docker, the first time:
   ```bash
   docker run -d --name oasis-mongo -p 27017:27017 mongo:7
   ```
   and after that, `docker start oasis-mongo`.
2. From the repository root, with the Python virtual environment active (see
   the main [README](../README.md)), start the API on port 8000:
   ```bash
   source venv/bin/activate
   ./local.sh
   ```
3. In a second terminal, start the frontend:
   ```bash
   cd frontend
   npm install
   npm run dev
   ```
4. Open http://localhost:5173/

`npm install` is only needed the first time, or after `package.json` changes.

## Run it against the cloud Flask server

Our API runs on PythonAnywhere at https://sriebum.pythonanywhere.com/, with
its data in MongoDB Atlas. You don't need Flask or MongoDB on your machine:

```bash
cd frontend
npm install
API_TARGET=https://sriebum.pythonanywhere.com npm run dev
```

Then open http://localhost:5173/. Anything you create or change here changes
the shared cloud data that everyone sees.

On Windows PowerShell, set the variable first:

```powershell
$env:API_TARGET = "https://sriebum.pythonanywhere.com"
npm run dev
```

## How it reaches the API

The app calls paths like `/api/listings`. The Vite dev server
(`vite.config.js`) passes each one on to the Flask server, without the `/api`
prefix, so `/api/listings` becomes `GET /listings`. `API_TARGET` picks the
server; it defaults to `http://localhost:8000`.

The API itself is documented in [docs/api.md](../docs/api.md), and in Swagger
at the Flask server's root page.

## Other commands

```bash
npm run lint      # check the code with oxlint
npm run build     # make a production build in dist/
```

## Where things are

| File | What it holds |
|------|---------------|
| `src/App.jsx` | The page: header, tabs, browse view and listing cards |
| `src/api.js` | Every call to the Flask API |
| `src/CreateListingForm.jsx` | The "List an item" form |
| `src/SellerRequests.jsx` | The "Requests for my listings" view |
| `src/NearMe.jsx` | The "Near me" view |
| `vite.config.js` | The dev server and its proxy to Flask |

## If something goes wrong

- **"Couldn't load listings"**: the Flask server isn't running or can't be
  reached. Start it with `./local.sh`, or check the `API_TARGET` URL.
- **The page loads but stays empty**: MongoDB may be down, or have no data.
  Load the states and cities with `make load_db` from the repository root.
- **"Not permitted to create listings."**: your email isn't on the API's
  permission list for creating listings.
- **"Location permission was denied."**: allow location for this site in your
  browser, or pick a city instead. Browsers only share your location with
  `localhost` and `https` sites.
