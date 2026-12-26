# CineTwin

A modern, cinematic social movie discovery platform where friends explore films, swap personal recommendations, and build collaborative **Twin Playlists** together.

---

## Key Features

1. **Cinematic Streaming-Inspired UI**
   - Dark charcoal design system (`#141414` background, `#E50914` accent), responsive on desktop, tablet, and mobile.
   - Featured hero banner, horizontally scrolling movie rows with smooth snap & arrows, hover elevation, and custom offline-ready SVG theatrical poster art (automatically replaced by real TMDB artwork when `TMDB_API_KEY` is configured).
   - No Netflix trademarks, logos, or proprietary assets.

2. **Authentication & Profiles**
   - Registration, login, logout, protected routes.
   - Secure password hashing via Werkzeug (`scrypt`).
   - Signed session tokens via `itsdangerous` (HttpOnly cookie + Bearer header support).
   - Editable display name, username, bio, avatar image upload or gradient presets, and favorite genres/languages.

3. **Home Discovery & Movie Details**
   - Rows: **Recommended For You**, **Trending Now**, **Popular**, **Top Rated**, **Action**, **Sci-Fi**, **Thriller**, **Comedy**, **Romance**, and **Recently Added**.
   - Full movie modal with poster, description, release year, genres, language, rating, runtime, director, cast, official YouTube trailer embed, personal 1–10 rating, and *More Like This*.
   - Actions: **Add to Watchlist**, **Recommend to Friend**, **Add to Twin Playlist**, **Mark as Watched**.

4. **Social Friend System (with Privacy Gates)**
   - Search users by display name or `@username`.
   - Send, accept, decline, cancel friend requests, and remove friends.
   - Friends' public profiles show shared taste compatibility; private watch history and shared playlists are visible **only** to accepted friends.

5. **Direct Movie Recommendations**
   - Recommend movies exclusively to accepted friends with a personal message.
   - Duplicate prevention via database `UNIQUE` constraint.
   - Dedicated tabs: **Received**, **Sent**, **Accepted**, **Watched**, and **AI Taste Picks**.
   - Accept, Save & Accept (adds to Watchlist), Dismiss, or Mark Watched — triggering live notifications.

6. **Twin Playlists (Signature Feature)**
   - Create a shared playlist with an accepted friend (e.g., **"Our Weekend Movies"**).
   - Invitation acceptance workflow, member list, shared taste compatibility score, and cover theme.
   - Both members can add movies, see **who added each movie**, **like** picks, post **comments**, and view a real-time **activity history** timeline.
   - Real dual-member approval status workflow:
     `Suggested` → `Approved by both` → `Watching` → `Watched`.
   - Permission checks: only the member who added a movie (or the playlist owner) can remove it.

7. **Notifications**
   - Real notifications for friend requests, accepted requests, recommendations, Twin Playlist invites, new playlist movies, dual approvals, likes, and comments — with unread badge polling and mark-read controls.

8. **Search & Filtering**
   - Live backend search across title, actor, director, and synopsis.
   - Filter by genre, language, release year, and minimum rating + sort options.

9. **Transparent Content-Based Recommendation Engine**
   - Honest rule-based / content-based scoring algorithm (**not** claimed as machine learning):
     - Favorite genres: **40%**
     - Similarity to watched & rated movies: **30%**
     - Similarity to saved watchlist: **15%**
     - Preferred languages: **10%**
     - Community rating quality: **5%**
   - Displays match % and plain-English reasons (e.g., *"Matches Sci-Fi & Thriller"*, *"Similar to Inception"*).

10. **TMDB API Integration (Optional, Backend-Only)**
    - Set `TMDB_API_KEY` in `.env` and click **Sync Trending (TMDB)** on the Home page.
    - The API key is **never** sent to or exposed in frontend code.
    - Works seamlessly offline using the curated 32-movie local catalog.

---

## Tech Stack

| Layer | Technology |
| --- | --- |
| Frontend | React 18, Vite, React Router 6, Lucide Icons, custom CSS design system |
| Backend | Python 3, Flask 3.1 REST API, Werkzeug (`scrypt`), `itsdangerous` |
| Database | PostgreSQL (`psycopg2`) via `DATABASE_URL`, with zero-setup SQLite dev fallback (`backend/cinetwin.db`) |
| Movie Data | Optional TMDB v3 API (server-side proxy) + curated 32-movie local seed catalog |

---

## Folder Structure

```text
cinetwin/
├── .env.example
├── README.md
├── start.ps1
├── backend/
│   ├── app.py                  # Flask entry point & SPA serving
│   ├── config.py               # Env loader & config
│   ├── db.py                   # Dual-engine PostgreSQL/SQLite layer
│   ├── schema_postgres.sql     # Production PostgreSQL DDL (15 normalized tables)
│   ├── schema_sqlite.sql       # Matching SQLite DDL (FKs enforced)
│   ├── auth.py                 # scrypt hashing & signed session tokens
│   ├── recommender.py          # Content-based recommendation engine
│   ├── tmdb_service.py         # Backend-only TMDB API sync
│   ├── seed.py                 # 32 movies, 4 demo users & sample Twin Playlist
│   ├── requirements.txt
│   └── routes/
│       ├── auth_routes.py
│       ├── movie_routes.py
│       ├── social_routes.py
│       ├── rec_routes.py
│       ├── playlist_routes.py
│       └── notif_routes.py
└── frontend/
    ├── index.html
    ├── package.json
    ├── vite.config.js
    └── src/
        ├── App.jsx
        ├── main.jsx
        ├── index.css
        ├── api/client.js
        ├── context/ (AuthContext, ToastContext)
        ├── components/ (Navbar, HeroBanner, MovieRow, MovieCard, MovieModal, RecommendModal, AddToPlaylistModal, PosterArt, Avatar, ProtectedRoute)
        └── pages/ (LandingAuthPage, HomePage, SearchPage, WatchlistPage, FriendsPage, FriendProfilePage, RecommendationsPage, TwinPlaylistsPage, TwinPlaylistDetailPage, NotificationsPage, ProfilePage)
```

---

## Demo Accounts (Password: `demo1234`)

| Username | Email | Notes |
| --- | --- | --- |
| `vaishnavi` | `vaishnavi@cinetwin.dev` | Friends with Aarav & Maya; pending request from Rohan; owns **"Our Weekend Movies"** |
| `aarav` | `aarav@cinetwin.dev` | Collaborator on **"Our Weekend Movies"** |
| `maya` | `maya@cinetwin.dev` | Friend of Vaishnavi; loves Romance, Animation & Drama |
| `rohan` | `rohan@cinetwin.dev` | Sent a pending friend request to Vaishnavi |

---

## Quick Start (Windows PowerShell)

### Option A: One-command production build & run
Build the React app once and serve everything from Flask on `http://127.0.0.1:5000`:

```powershell
cd cinetwin\frontend
npm install
npm run build

cd ..\backend
pip install -r requirements.txt
python app.py
```

### Option B: Development mode (two terminals)
Terminal 1 (Backend API on port 5000):
```powershell
cd cinetwin\backend
python app.py
```

Terminal 2 (React + Vite hot reload on port 5173):
```powershell
cd cinetwin\frontend
npm run dev
```

Or simply run:
```powershell
.\start.ps1
```

---

## Using PostgreSQL (Recommended for Production)

1. Create a PostgreSQL database named `cinetwin`.
2. Copy `.env.example` to `.env`:
   ```env
   DATABASE_URL=postgresql://postgres:YOUR_PASSWORD@localhost:5432/cinetwin
   SECRET_KEY=a-long-random-secret-string
   TMDB_API_KEY=your_optional_tmdb_v3_key
   ```
3. Start `python backend/app.py` — CineTwin automatically applies `backend/schema_postgres.sql` and seeds the initial catalog and demo accounts!

*(When `DATABASE_URL` is left empty, CineTwin runs immediately with SQLite at `backend/cinetwin.db` using the exact same relational schema and enforced foreign keys.)*

---

## Database Schema Summary

15 normalized relational tables with primary keys, foreign keys, `ON DELETE CASCADE`, `CHECK`, and `UNIQUE` constraints:

- `users`
- `movies`
- `friend_requests` (`UNIQUE(sender_id, receiver_id)`)
- `friends` (`UNIQUE(user_id, friend_id)`)
- `watchlists` (`UNIQUE(user_id, movie_id)`)
- `watch_history` (`UNIQUE(user_id, movie_id)`, `user_rating` 1–10)
- `recommendations` (`UNIQUE(sender_id, receiver_id, movie_id)`)
- `twin_playlists`
- `playlist_members` (`UNIQUE(playlist_id, user_id)`)
- `playlist_movies` (`UNIQUE(playlist_id, movie_id)`)
- `playlist_movie_approvals` (`UNIQUE(playlist_movie_id, user_id)`)
- `likes` (`UNIQUE(playlist_movie_id, user_id)`)
- `comments`
- `playlist_activity`
- `notifications`

---

## Key REST API Endpoints

| Area | Endpoints |
| --- | --- |
| Auth | `POST /api/auth/register`, `POST /api/auth/login`, `POST /api/auth/logout`, `GET /api/auth/me`, `PUT /api/auth/profile`, `POST /api/auth/avatar` |
| Movies | `GET /api/movies/home`, `GET /api/movies`, `GET /api/movies/filters`, `GET /api/movies/:id`, `POST /api/movies/tmdb/sync` |
| Watchlist & History | `GET /api/movies/watchlist`, `POST/DELETE /api/movies/:id/watchlist`, `GET /api/movies/history`, `POST/DELETE /api/movies/:id/watched` |
| Social | `GET /api/social/users`, `GET /api/social/friends`, `DELETE /api/social/friends/:id`, `GET/POST /api/social/requests`, `POST /api/social/requests/:id/respond`, `GET /api/social/profile/:id` |
| Recommendations | `GET /api/recommendations`, `POST /api/recommendations`, `PATCH /api/recommendations/:id`, `GET /api/recommendations/ai` |
| Twin Playlists | `GET/POST /api/playlists`, `GET/DELETE /api/playlists/:id`, `POST /api/playlists/:id/respond`, `POST /api/playlists/:id/movies`, `POST /api/playlists/:id/movies/:pmid/approve`, `PATCH /api/playlists/:id/movies/:pmid/status`, `DELETE /api/playlists/:id/movies/:pmid`, `POST /api/playlists/:id/movies/:pmid/like`, `POST /api/playlists/:id/movies/:pmid/comments` |
| Notifications | `GET /api/notifications`, `GET /api/notifications/unread-count`, `PATCH /api/notifications/:id/read`, `POST /api/notifications/read-all` |
