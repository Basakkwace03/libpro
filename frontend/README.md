# Library Pro Frontend

Static multi-page frontend for the Library Pro MVP.

## Local setup

Serve the directory over HTTP:

```powershell
python -m http.server 4173
```

Open `http://localhost:4173`. By default, API requests use `http://127.0.0.1:8000` on localhost.

## API configuration

For a deployed backend, add this meta tag to every HTML page that loads `js/api.js`:

```html
<meta name="librarypro-api" content="https://your-api.example.com">
```

Alternatively, set `window.LIBRARYPRO_API_BASE_URL` before `js/api.js` loads. The API URL must not include a trailing slash.

The backend must allow the Vercel domain and custom domain in CORS and expose the routes used by the frontend. The current MVP authentication routes are `/auth/auth/login` and `/auth/auth/register`; the catalogue routes are `/books/books/` and `/books/books/{book_id}`.

## Vercel

Import this directory as a Vercel project. Use the **Other** framework preset, no build command, and `.` as the output/root directory.

Do not add a catch-all SPA rewrite: this project uses separate HTML pages.

## MVP scope

The implemented MVP foundation includes login, registration, authentication state, a role-aware entry point, and the book catalogue create/list/details flow. Additional administrative modules remain dependent on backend route contracts and server-side authorization.
