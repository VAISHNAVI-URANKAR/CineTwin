"""
Idempotent database seeding for CineTwin.

Creates:
- 32 curated movies across Action, Sci-Fi, Thriller, Comedy, Romance, Drama, and Animation
  in English, Hindi, Korean, and Japanese (with real metadata & YouTube trailer keys).
- 4 demo accounts so users can immediately explore social features, recommendations,
  and Twin Playlists:
    - vaishnavi / demo1234  (vaishnavi@cinetwin.dev)
    - aarav     / demo1234  (aarav@cinetwin.dev)
    - maya      / demo1234  (maya@cinetwin.dev)
    - rohan     / demo1234  (rohan@cinetwin.dev)
- Pre-populated friendships, a pending friend request, recommendations, watchlist items,
  watch history, notifications, and the signature Twin Playlist: "Our Weekend Movies".
"""

import json

from auth import hash_password
from config import Config
from db import execute, query_one


SEED_MOVIES = [
    {
        "tmdb_id": 157336,
        "title": "Interstellar",
        "overview": "When Earth becomes uninhabitable in the future, a farmer and ex-NASA pilot is tasked with piloting a spacecraft along with a team of researchers to find a new home for humanity.",
        "release_year": 2014,
        "genres": ["Sci-Fi", "Drama", "Adventure"],
        "language": "English",
        "rating": 8.7,
        "vote_count": 35600,
        "runtime_minutes": 169,
        "cast_members": ["Matthew McConaughey", "Anne Hathaway", "Jessica Chastain", "Michael Caine"],
        "director": "Christopher Nolan",
        "trailer_key": "zSWdZVtXT7E",
        "categories": ["trending", "popular", "top_rated"],
        "accent_color": "#0ea5e9",
    },
    {
        "tmdb_id": 27205,
        "title": "Inception",
        "overview": "A skilled thief who steals corporate secrets through dream-sharing technology is offered a chance to have his criminal history erased by planting an idea into a CEO's mind.",
        "release_year": 2010,
        "genres": ["Sci-Fi", "Action", "Thriller"],
        "language": "English",
        "rating": 8.8,
        "vote_count": 36200,
        "runtime_minutes": 148,
        "cast_members": ["Leonardo DiCaprio", "Joseph Gordon-Levitt", "Elliot Page", "Tom Hardy"],
        "director": "Christopher Nolan",
        "trailer_key": "YoHD9XEInc0",
        "categories": ["trending", "popular", "top_rated"],
        "accent_color": "#38bdf8",
    },
    {
        "tmdb_id": 693134,
        "title": "Dune: Part Two",
        "overview": "Paul Atreides unites with Chani and the Fremen while seeking revenge against the conspirators who destroyed his family, facing a choice between love and the fate of the universe.",
        "release_year": 2024,
        "genres": ["Sci-Fi", "Action", "Adventure"],
        "language": "English",
        "rating": 8.6,
        "vote_count": 15400,
        "runtime_minutes": 166,
        "cast_members": ["Timothée Chalamet", "Zendaya", "Rebecca Ferguson", "Javier Bardem"],
        "director": "Denis Villeneuve",
        "trailer_key": "Way9Dexny3w",
        "categories": ["trending", "popular", "top_rated", "recently_added"],
        "accent_color": "#d97706",
    },
    {
        "tmdb_id": 155,
        "title": "The Dark Knight",
        "overview": "When the menace known as the Joker wreaks havoc on Gotham, Batman must accept one of the greatest psychological and physical tests of his ability to fight injustice.",
        "release_year": 2008,
        "genres": ["Action", "Thriller", "Crime"],
        "language": "English",
        "rating": 9.0,
        "vote_count": 32900,
        "runtime_minutes": 152,
        "cast_members": ["Christian Bale", "Heath Ledger", "Aaron Eckhart", "Gary Oldman"],
        "director": "Christopher Nolan",
        "trailer_key": "EXeTwQWrcwY",
        "categories": ["popular", "top_rated"],
        "accent_color": "#e50914",
    },
    {
        "tmdb_id": 496243,
        "title": "Parasite",
        "overview": "Greed and class discrimination threaten the newly formed symbiotic relationship between the wealthy Park family and the destitute Kim clan.",
        "release_year": 2019,
        "genres": ["Thriller", "Drama", "Comedy"],
        "language": "Korean",
        "rating": 8.5,
        "vote_count": 18200,
        "runtime_minutes": 132,
        "cast_members": ["Song Kang-ho", "Lee Sun-kyun", "Cho Yeo-jeong", "Choi Woo-shik"],
        "director": "Bong Joon-ho",
        "trailer_key": "5xH0HfJHsaY",
        "categories": ["trending", "top_rated"],
        "accent_color": "#f59e0b",
    },
    {
        "tmdb_id": 313369,
        "title": "La La Land",
        "overview": "While navigating their careers in Los Angeles, a passionate pianist and an aspiring actress fall in love while attempting to reconcile their aspirations for the future.",
        "release_year": 2016,
        "genres": ["Romance", "Drama", "Comedy"],
        "language": "English",
        "rating": 8.0,
        "vote_count": 16700,
        "runtime_minutes": 128,
        "cast_members": ["Ryan Gosling", "Emma Stone", "John Legend", "Rosemarie DeWitt"],
        "director": "Damien Chazelle",
        "trailer_key": "0pdqf4P9MB8",
        "categories": ["popular", "top_rated"],
        "accent_color": "#ec4899",
    },
    {
        "tmdb_id": 372058,
        "title": "Your Name.",
        "overview": "Two teenagers share a profound, magical connection upon discovering they are swapping bodies. Things manage to become even more complicated when they decide to meet in person.",
        "release_year": 2016,
        "genres": ["Romance", "Animation", "Drama"],
        "language": "Japanese",
        "rating": 8.5,
        "vote_count": 11500,
        "runtime_minutes": 106,
        "cast_members": ["Ryunosuke Kamiki", "Mone Kamishiraishi", "Ryo Narita", "Aoi Yuki"],
        "director": "Makoto Shinkai",
        "trailer_key": "xU47nhruN-Q",
        "categories": ["trending", "top_rated"],
        "accent_color": "#8b5cf6",
    },
    {
        "tmdb_id": 20453,
        "title": "3 Idiots",
        "overview": "Two friends search for their long-lost college buddy while recalling how his infectious curiosity and courage inspired them to question the pressure of engineering school.",
        "release_year": 2009,
        "genres": ["Comedy", "Drama", "Romance"],
        "language": "Hindi",
        "rating": 8.4,
        "vote_count": 6900,
        "runtime_minutes": 170,
        "cast_members": ["Aamir Khan", "R. Madhavan", "Sharman Joshi", "Kareena Kapoor"],
        "director": "Rajkumar Hirani",
        "trailer_key": "K0eDlFX9GMc",
        "categories": ["popular", "top_rated"],
        "accent_color": "#22c55e",
    },
    {
        "tmdb_id": 329865,
        "title": "Arrival",
        "overview": "A linguist works with the military to communicate with alien lifeforms after twelve mysterious spacecraft appear around the world.",
        "release_year": 2016,
        "genres": ["Sci-Fi", "Drama", "Mystery"],
        "language": "English",
        "rating": 7.9,
        "vote_count": 17400,
        "runtime_minutes": 116,
        "cast_members": ["Amy Adams", "Jeremy Renner", "Forest Whitaker", "Michael Stuhlbarg"],
        "director": "Denis Villeneuve",
        "trailer_key": "tFMo3UJ4B4g",
        "categories": ["top_rated"],
        "accent_color": "#06b6d4",
    },
    {
        "tmdb_id": 569094,
        "title": "Spider-Man: Across the Spider-Verse",
        "overview": "Miles Morales catapults across the Multiverse, where he encounters a team of Spider-People charged with protecting its very existence.",
        "release_year": 2023,
        "genres": ["Animation", "Action", "Sci-Fi"],
        "language": "English",
        "rating": 8.6,
        "vote_count": 7200,
        "runtime_minutes": 140,
        "cast_members": ["Shameik Moore", "Hailee Steinfeld", "Oscar Isaac", "Jake Johnson"],
        "director": "Joaquim Dos Santos",
        "trailer_key": "cqGjhVJWtEg",
        "categories": ["trending", "popular", "recently_added"],
        "accent_color": "#f43f5e",
    },
    {
        "tmdb_id": 245891,
        "title": "John Wick",
        "overview": "An ex-hitman comes out of retirement to track down the gangsters who took everything from him.",
        "release_year": 2014,
        "genres": ["Action", "Thriller", "Crime"],
        "language": "English",
        "rating": 7.5,
        "vote_count": 18900,
        "runtime_minutes": 101,
        "cast_members": ["Keanu Reeves", "Michael Nyqvist", "Alfie Allen", "Willem Dafoe"],
        "director": "Chad Stahelski",
        "trailer_key": "C0BMx-qxsP4",
        "categories": ["popular"],
        "accent_color": "#dc2626",
    },
    {
        "tmdb_id": 546554,
        "title": "Knives Out",
        "overview": "A sharp detective investigates the death of a patriarch of an eccentric, combative family where everyone is a suspect.",
        "release_year": 2019,
        "genres": ["Comedy", "Mystery", "Thriller"],
        "language": "English",
        "rating": 7.9,
        "vote_count": 12400,
        "runtime_minutes": 130,
        "cast_members": ["Daniel Craig", "Ana de Armas", "Chris Evans", "Jamie Lee Curtis"],
        "director": "Rian Johnson",
        "trailer_key": "qGqiHJTsRkQ",
        "categories": ["popular", "trending"],
        "accent_color": "#f59e0b",
    },
    {
        "tmdb_id": 120467,
        "title": "The Grand Budapest Hotel",
        "overview": "A whimsical tale of a legendary concierge at a famous European hotel between the wars and the lobby boy who becomes his most trusted friend.",
        "release_year": 2014,
        "genres": ["Comedy", "Drama", "Adventure"],
        "language": "English",
        "rating": 8.1,
        "vote_count": 14600,
        "runtime_minutes": 99,
        "cast_members": ["Ralph Fiennes", "Tony Revolori", "Saoirse Ronan", "Willem Dafoe"],
        "director": "Wes Anderson",
        "trailer_key": "1Fg5iWmQjwk",
        "categories": ["top_rated"],
        "accent_color": "#ec4899",
    },
    {
        "tmdb_id": 616037,
        "title": "Past Lives",
        "overview": "Nora and Hae Sung, two deeply connected childhood sweethearts, are wrested apart when Nora's family emigrates from South Korea. Decades later they reunite for one fateful week.",
        "release_year": 2023,
        "genres": ["Romance", "Drama"],
        "language": "Korean",
        "rating": 7.8,
        "vote_count": 2100,
        "runtime_minutes": 106,
        "cast_members": ["Greta Lee", "Teo Yoo", "John Magaro"],
        "director": "Celine Song",
        "trailer_key": "kA244xewjcI",
        "categories": ["recently_added", "top_rated"],
        "accent_color": "#c084fc",
    },
    {
        "tmdb_id": 361743,
        "title": "Top Gun: Maverick",
        "overview": "After thirty years as one of the Navy's top aviators, Maverick is called back to train a detachment of graduates for a daring specialized mission.",
        "release_year": 2022,
        "genres": ["Action", "Drama"],
        "language": "English",
        "rating": 8.2,
        "vote_count": 9100,
        "runtime_minutes": 130,
        "cast_members": ["Tom Cruise", "Miles Teller", "Jennifer Connelly", "Glen Powell"],
        "director": "Joseph Kosinski",
        "trailer_key": "giXco2jaZ_4",
        "categories": ["popular", "trending"],
        "accent_color": "#ef4444",
    },
    {
        "tmdb_id": 666277,
        "title": "Yeh Jawaani Hai Deewani",
        "overview": "Bunny and Naina meet on a trekking trip in Manali and reunite years later at a friend's wedding, discovering how their dreams and feelings have evolved.",
        "release_year": 2013,
        "genres": ["Romance", "Comedy", "Drama"],
        "language": "Hindi",
        "rating": 7.6,
        "vote_count": 2900,
        "runtime_minutes": 160,
        "cast_members": ["Ranbir Kapoor", "Deepika Padukone", "Aditya Roy Kapur", "Kalki Koechlin"],
        "director": "Ayan Mukerji",
        "trailer_key": "Rbp2XUSeUNE",
        "categories": ["popular"],
        "accent_color": "#f472b6",
    },
    {
        "tmdb_id": 335984,
        "title": "Blade Runner 2049",
        "overview": "Young Blade Runner K's discovery of a long-buried secret leads him to track down former Blade Runner Rick Deckard, missing for thirty years.",
        "release_year": 2017,
        "genres": ["Sci-Fi", "Thriller", "Mystery"],
        "language": "English",
        "rating": 8.0,
        "vote_count": 13600,
        "runtime_minutes": 164,
        "cast_members": ["Ryan Gosling", "Harrison Ford", "Ana de Armas", "Sylvia Hoeks"],
        "director": "Denis Villeneuve",
        "trailer_key": "gCcx85zbxz4",
        "categories": ["top_rated"],
        "accent_color": "#0284c7",
    },
    {
        "tmdb_id": 210577,
        "title": "Gone Girl",
        "overview": "With his wife's sudden disappearance becoming the focus of an intense media circus, a man sees the spotlight turned on him when it's suspected he may not be innocent.",
        "release_year": 2014,
        "genres": ["Thriller", "Mystery", "Drama"],
        "language": "English",
        "rating": 8.1,
        "vote_count": 18500,
        "runtime_minutes": 149,
        "cast_members": ["Ben Affleck", "Rosamund Pike", "Neil Patrick Harris", "Carrie Coon"],
        "director": "David Fincher",
        "trailer_key": "2-_-1nJf8Vg",
        "categories": ["popular", "top_rated"],
        "accent_color": "#b45309",
    },
    {
        "tmdb_id": 603,
        "title": "The Matrix",
        "overview": "Set in the 22nd century, a hacker joins a group of underground insurgents fighting the vast and powerful computers that control humanity.",
        "release_year": 1999,
        "genres": ["Sci-Fi", "Action"],
        "language": "English",
        "rating": 8.7,
        "vote_count": 25400,
        "runtime_minutes": 136,
        "cast_members": ["Keanu Reeves", "Laurence Fishburne", "Carrie-Anne Moss", "Hugo Weaving"],
        "director": "Lana & Lilly Wachowski",
        "trailer_key": "vKQi3bBA1y8",
        "categories": ["popular", "top_rated"],
        "accent_color": "#10b981",
    },
    {
        "tmdb_id": 76341,
        "title": "Mad Max: Fury Road",
        "overview": "An apocalyptic story set in the furthest reaches of our planet, where two rebels on the run just might be able to restore order.",
        "release_year": 2015,
        "genres": ["Action", "Sci-Fi", "Adventure"],
        "language": "English",
        "rating": 8.1,
        "vote_count": 22300,
        "runtime_minutes": 120,
        "cast_members": ["Tom Hardy", "Charlize Theron", "Nicholas Hoult"],
        "director": "George Miller",
        "trailer_key": "hEJnMQG9ev8",
        "categories": ["popular"],
        "accent_color": "#ea580c",
    },
    {
        "tmdb_id": 872585,
        "title": "Oppenheimer",
        "overview": "The story of J. Robert Oppenheimer's role in the development of the atomic bomb and the moral consequences that followed.",
        "release_year": 2023,
        "genres": ["Drama", "Thriller"],
        "language": "English",
        "rating": 8.3,
        "vote_count": 9400,
        "runtime_minutes": 180,
        "cast_members": ["Cillian Murphy", "Emily Blunt", "Matt Damon", "Robert Downey Jr."],
        "director": "Christopher Nolan",
        "trailer_key": "uYPbbksJxIg",
        "categories": ["trending", "recently_added", "top_rated"],
        "accent_color": "#f97316",
    },
    {
        "tmdb_id": 11324,
        "title": "Shutter Island",
        "overview": "In 1954, a U.S. Marshal investigates the disappearance of a murderer who escaped from a hospital for the criminally insane.",
        "release_year": 2010,
        "genres": ["Thriller", "Mystery", "Drama"],
        "language": "English",
        "rating": 8.2,
        "vote_count": 23800,
        "runtime_minutes": 138,
        "cast_members": ["Leonardo DiCaprio", "Mark Ruffalo", "Ben Kingsley", "Michelle Williams"],
        "director": "Martin Scorsese",
        "trailer_key": "5iaYLCiq5RM",
        "categories": ["popular", "top_rated"],
        "accent_color": "#64748b",
    },
    {
        "tmdb_id": 614934,
        "title": "Zindagi Na Milegi Dobara",
        "overview": "Three friends decide to turn their fantasy bachelor road trip across Spain into reality, confronting their fears and rediscovering life along the way.",
        "release_year": 2011,
        "genres": ["Comedy", "Drama", "Adventure"],
        "language": "Hindi",
        "rating": 8.2,
        "vote_count": 3200,
        "runtime_minutes": 155,
        "cast_members": ["Hrithik Roshan", "Farhan Akhtar", "Abhay Deol", "Katrina Kaif"],
        "director": "Zoya Akhtar",
        "trailer_key": "FJrpcDgC3zU",
        "categories": ["popular", "top_rated"],
        "accent_color": "#14b8a6",
    },
    {
        "tmdb_id": 667,
        "title": "Before Sunrise",
        "overview": "On his way to Vienna, American Jesse meets Céline, a French student, and convinces her to get off the train for one magical night wandering the city together.",
        "release_year": 1995,
        "genres": ["Romance", "Drama"],
        "language": "English",
        "rating": 8.1,
        "vote_count": 4300,
        "runtime_minutes": 101,
        "cast_members": ["Ethan Hawke", "Julie Delpy"],
        "director": "Richard Linklater",
        "trailer_key": "6MUcuqbGTxc",
        "categories": ["top_rated"],
        "accent_color": "#fb7185",
    },
    {
        "tmdb_id": 396535,
        "title": "Train to Busan",
        "overview": "While a zombie virus breaks out in South Korea, passengers struggle to survive on a speeding train from Seoul to Busan.",
        "release_year": 2016,
        "genres": ["Action", "Thriller", "Horror"],
        "language": "Korean",
        "rating": 7.8,
        "vote_count": 7800,
        "runtime_minutes": 118,
        "cast_members": ["Gong Yoo", "Jung Yu-mi", "Ma Dong-seok", "Kim Su-an"],
        "director": "Yeon Sang-ho",
        "trailer_key": "1ovgxN2VWNc",
        "categories": ["trending"],
        "accent_color": "#dc2626",
    },
    {
        "tmdb_id": 286217,
        "title": "The Martian",
        "overview": "An astronaut becomes stranded on Mars after his team assumes him dead, and must rely on his ingenuity to find a way to signal to Earth.",
        "release_year": 2015,
        "genres": ["Sci-Fi", "Adventure", "Comedy"],
        "language": "English",
        "rating": 8.0,
        "vote_count": 19700,
        "runtime_minutes": 144,
        "cast_members": ["Matt Damon", "Jessica Chastain", "Kristen Wiig", "Jeff Daniels"],
        "director": "Ridley Scott",
        "trailer_key": "ej3ioOneTy8",
        "categories": ["popular"],
        "accent_color": "#ea580c",
    },
    {
        "tmdb_id": 514999,
        "title": "Palm Springs",
        "overview": "When carefree Nyles and reluctant maid of honor Sarah meet at a Palm Springs wedding, things get complicated when they find themselves trapped in a time loop.",
        "release_year": 2020,
        "genres": ["Comedy", "Romance", "Sci-Fi"],
        "language": "English",
        "rating": 7.4,
        "vote_count": 3300,
        "runtime_minutes": 90,
        "cast_members": ["Andy Samberg", "Cristin Milioti", "J.K. Simmons"],
        "director": "Max Barbakow",
        "trailer_key": "CpBLtXduh_k",
        "categories": ["recently_added"],
        "accent_color": "#eab308",
    },
    {
        "tmdb_id": 152601,
        "title": "Her",
        "overview": "In a near future, a lonely writer develops an unlikely relationship with an operating system designed to meet his every need.",
        "release_year": 2013,
        "genres": ["Romance", "Sci-Fi", "Drama"],
        "language": "English",
        "rating": 8.0,
        "vote_count": 14300,
        "runtime_minutes": 126,
        "cast_members": ["Joaquin Phoenix", "Scarlett Johansson", "Amy Adams", "Rooney Mara"],
        "director": "Spike Jonze",
        "trailer_key": "WzV6mXIOVl4",
        "categories": ["top_rated"],
        "accent_color": "#e11d48",
    },
    {
        "tmdb_id": 530385,
        "title": "Andhadhun",
        "overview": "A pianist pretending to be blind unwittingly becomes embroiled in the murder of a former film actor, sparking a wild chain of twists.",
        "release_year": 2018,
        "genres": ["Thriller", "Comedy", "Crime"],
        "language": "Hindi",
        "rating": 8.2,
        "vote_count": 1400,
        "runtime_minutes": 139,
        "cast_members": ["Ayushmann Khurrana", "Tabu", "Radhika Apte"],
        "director": "Sriram Raghavan",
        "trailer_key": "2iVYI99VGaw",
        "categories": ["top_rated", "recently_added"],
        "accent_color": "#f59e0b",
    },
    {
        "tmdb_id": 129,
        "title": "Spirited Away",
        "overview": "During her family's move to the suburbs, a sullen 10-year-old girl wanders into a world ruled by gods, witches, and spirits where humans are changed into beasts.",
        "release_year": 2001,
        "genres": ["Animation", "Adventure", "Drama"],
        "language": "Japanese",
        "rating": 8.6,
        "vote_count": 16400,
        "runtime_minutes": 125,
        "cast_members": ["Rumi Hiiragi", "Miyu Irino", "Mari Natsuki"],
        "director": "Hayao Miyazaki",
        "trailer_key": "ByXuk9QqQkk",
        "categories": ["top_rated", "popular"],
        "accent_color": "#14b8a6",
    },
    {
        "tmdb_id": 346698,
        "title": "The Fall Guy",
        "overview": "A battle-scarred stuntman is drafted back into service when the star of a mega-budget studio movie mysteriously goes missing.",
        "release_year": 2024,
        "genres": ["Action", "Comedy", "Romance"],
        "language": "English",
        "rating": 7.3,
        "vote_count": 3100,
        "runtime_minutes": 126,
        "cast_members": ["Ryan Gosling", "Emily Blunt", "Aaron Taylor-Johnson"],
        "director": "David Leitch",
        "trailer_key": "j7jPnwVGdZ8",
        "categories": ["trending", "recently_added"],
        "accent_color": "#ef4444",
    },
    {
        "tmdb_id": 640146,
        "title": "Game Night",
        "overview": "A group of friends who meet regularly for game nights find themselves entangled in a real-life mystery when one of them is apparently kidnapped.",
        "release_year": 2018,
        "genres": ["Comedy", "Action", "Mystery"],
        "language": "English",
        "rating": 7.0,
        "vote_count": 5900,
        "runtime_minutes": 100,
        "cast_members": ["Jason Bateman", "Rachel McAdams", "Kyle Chandler", "Jesse Plemons"],
        "director": "John Francis Daley",
        "trailer_key": "qmxMAdV6s4U",
        "categories": ["popular", "recently_added"],
        "accent_color": "#22c55e",
    },
]


def _get_movie_id(title: str) -> int | None:
    row = query_one("SELECT id FROM movies WHERE title = ?", (title,))
    return int(row["id"]) if row else None


def _get_user_id(username: str) -> int | None:
    row = query_one("SELECT id FROM users WHERE username = ?", (username,))
    return int(row["id"]) if row else None


def seed_database() -> None:
    """Populate initial movies and demo social data if the database is empty."""
    existing_movies = query_one("SELECT COUNT(*) AS c FROM movies") or {"c": 0}
    if int(existing_movies["c"]) == 0:
        for m in SEED_MOVIES:
            execute(
                """
                INSERT INTO movies (
                    tmdb_id, title, overview, release_year, genres, language, rating,
                    vote_count, runtime_minutes, cast_members, director, poster_url,
                    backdrop_url, trailer_key, categories, accent_color
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    m["tmdb_id"],
                    m["title"],
                    m["overview"],
                    m["release_year"],
                    json.dumps(m["genres"]),
                    m["language"],
                    m["rating"],
                    m["vote_count"],
                    m["runtime_minutes"],
                    json.dumps(m["cast_members"]),
                    m["director"],
                    "",  # PosterArt renders rich key art offline; TMDB sync populates real URLs when configured.
                    "",
                    m["trailer_key"],
                    json.dumps(m["categories"]),
                    m["accent_color"],
                ),
            )

    if not Config.SEED_DEMO_USERS:
        return

    existing_users = query_one("SELECT COUNT(*) AS c FROM users") or {"c": 0}
    if int(existing_users["c"]) > 0:
        return

    demo_pw = hash_password("demo1234")
    demo_users = [
        (
            "vaishnavi",
            "vaishnavi@cinetwin.dev",
            "Vaishnavi",
            "Sci-fi dreamer, thriller fan & weekend movie marathon planner.",
            "preset:crimson",
            ["Sci-Fi", "Thriller", "Romance"],
            ["English", "Hindi"],
        ),
        (
            "aarav",
            "aarav@cinetwin.dev",
            "Aarav Sharma",
            "Christopher Nolan devotee & soundtrack collector.",
            "preset:ocean",
            ["Sci-Fi", "Action", "Thriller"],
            ["English", "Hindi"],
        ),
        (
            "maya",
            "maya@cinetwin.dev",
            "Maya Lin",
            "Always down for indie romances, Studio Ghibli & late-night mysteries.",
            "preset:violet",
            ["Romance", "Animation", "Drama"],
            ["English", "Korean", "Japanese"],
        ),
        (
            "rohan",
            "rohan@cinetwin.dev",
            "Rohan Patel",
            "Comedy nights, mind-bending plot twists & road-trip cinema.",
            "preset:emerald",
            ["Comedy", "Thriller", "Action"],
            ["English", "Hindi"],
        ),
    ]

    for username, email, display, bio, avatar, genres, langs in demo_users:
        execute(
            """
            INSERT INTO users (username, email, password_hash, display_name, bio, avatar_url, favorite_genres, preferred_languages)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (username, email, demo_pw, display, bio, avatar, json.dumps(genres), json.dumps(langs)),
        )

    v_id = _get_user_id("vaishnavi")
    a_id = _get_user_id("aarav")
    m_id = _get_user_id("maya")
    r_id = _get_user_id("rohan")

    # Friendships: Vaishnavi <-> Aarav, Vaishnavi <-> Maya (Rohan sends pending request)
    for x, y in [(v_id, a_id), (a_id, v_id), (v_id, m_id), (m_id, v_id)]:
        execute("INSERT INTO friends (user_id, friend_id) VALUES (?, ?)", (x, y))
    execute("INSERT INTO friend_requests (sender_id, receiver_id, status) VALUES (?, ?, 'accepted')", (v_id, a_id))
    execute("INSERT INTO friend_requests (sender_id, receiver_id, status) VALUES (?, ?, 'accepted')", (m_id, v_id))
    execute("INSERT INTO friend_requests (sender_id, receiver_id, status) VALUES (?, ?, 'pending')", (r_id, v_id))

    # Vaishnavi's initial watch history & ratings (fuels content-based recommender!)
    for title, rating, note in [
        ("Inception", 9, "The dream layers blew my mind."),
        ("3 Idiots", 10, "Ultimate comfort watch!"),
        ("Your Name.", 9, "Animation and soundtrack are pure magic."),
    ]:
        mid = _get_movie_id(title)
        if mid:
            execute(
                "INSERT INTO watch_history (user_id, movie_id, user_rating, review_note) VALUES (?, ?, ?, ?)",
                (v_id, mid, rating, note),
            )

    # Vaishnavi's watchlist
    for title in ["Dune: Part Two", "Arrival", "Past Lives"]:
        mid = _get_movie_id(title)
        if mid:
            execute("INSERT INTO watchlists (user_id, movie_id) VALUES (?, ?)", (v_id, mid))

    # Recommendations
    interstellar = _get_movie_id("Interstellar")
    parasite = _get_movie_id("Parasite")
    la_la_land = _get_movie_id("La La Land")
    knives_out = _get_movie_id("Knives Out")

    if interstellar:
        execute(
            """
            INSERT INTO recommendations (sender_id, receiver_id, movie_id, message, status)
            VALUES (?, ?, ?, ?, 'pending')
            """,
            (
                a_id,
                v_id,
                interstellar,
                "Hey! I think you'll love Interstellar. The storyline is amazing. Watch this when you're free!",
            ),
        )
    if parasite:
        execute(
            """
            INSERT INTO recommendations (sender_id, receiver_id, movie_id, message, status)
            VALUES (?, ?, ?, ?, 'accepted')
            """,
            (m_id, v_id, parasite, "Zero spoilers — just trust me on this thriller!"),
        )
    if la_la_land:
        execute(
            """
            INSERT INTO recommendations (sender_id, receiver_id, movie_id, message, status)
            VALUES (?, ?, ?, ?, 'pending')
            """,
            (v_id, m_id, la_la_land, "The music and color palette feel totally like your vibe!"),
        )
    if knives_out:
        execute(
            """
            INSERT INTO recommendations (sender_id, receiver_id, movie_id, message, status)
            VALUES (?, ?, ?, ?, 'watched')
            """,
            (a_id, v_id, knives_out, "Fun Sunday whodunit with hilarious twists."),
        )

    # Signature Twin Playlist: "Our Weekend Movies"
    pid = execute(
        """
        INSERT INTO twin_playlists (name, description, cover_url, created_by)
        VALUES (?, ?, ?, ?)
        """,
        (
            "Our Weekend Movies",
            "Our shared Saturday night lineup — add picks, vote with likes, and decide together!",
            "gradient:crimson",
            v_id,
        ),
        return_id=True,
    )
    execute(
        "INSERT INTO playlist_members (playlist_id, user_id, role, status) VALUES (?, ?, 'owner', 'accepted')",
        (pid, v_id),
    )
    execute(
        "INSERT INTO playlist_members (playlist_id, user_id, role, status) VALUES (?, ?, 'member', 'accepted')",
        (pid, a_id),
    )

    pm_entries = [
        ("Interstellar", a_id, "approved_by_both", True),
        ("Dune: Part Two", v_id, "suggested", False),
        ("Knives Out", v_id, "watching", True),
        ("The Dark Knight", a_id, "watched", True),
    ]
    for title, adder, status, both_approved in pm_entries:
        mid = _get_movie_id(title)
        if not mid:
            continue
        pmid = execute(
            "INSERT INTO playlist_movies (playlist_id, movie_id, added_by, status) VALUES (?, ?, ?, ?)",
            (pid, mid, adder, status),
            return_id=True,
        )
        execute("INSERT INTO playlist_movie_approvals (playlist_movie_id, user_id) VALUES (?, ?)", (pmid, adder))
        if both_approved:
            other = v_id if adder == a_id else a_id
            execute("INSERT INTO playlist_movie_approvals (playlist_movie_id, user_id) VALUES (?, ?)", (pmid, other))
        execute("INSERT INTO likes (playlist_movie_id, user_id) VALUES (?, ?)", (pmid, v_id if adder == a_id else a_id))
        if title == "Interstellar":
            execute(
                "INSERT INTO comments (playlist_movie_id, user_id, content) VALUES (?, ?, ?)",
                (pmid, a_id, "Save this for a big screen with good headphones!"),
            )
            execute(
                "INSERT INTO comments (playlist_movie_id, user_id, content) VALUES (?, ?, ?)",
                (pmid, v_id, "Deal! Making popcorn for Saturday 8 PM."),
            )

    execute(
        "INSERT INTO playlist_activity (playlist_id, user_id, action_type, summary) VALUES (?, ?, 'created', ?)",
        (pid, v_id, 'Vaishnavi created "Our Weekend Movies" and invited Aarav Sharma.'),
    )
    execute(
        "INSERT INTO playlist_activity (playlist_id, user_id, action_type, summary) VALUES (?, ?, 'joined', ?)",
        (pid, a_id, 'Aarav Sharma accepted the invitation to "Our Weekend Movies".'),
    )
    execute(
        "INSERT INTO playlist_activity (playlist_id, user_id, action_type, summary) VALUES (?, ?, 'approved_by_both', ?)",
        (pid, v_id, 'Both members approved "Interstellar" — ready to watch!'),
    )
    execute(
        "INSERT INTO playlist_activity (playlist_id, user_id, action_type, summary) VALUES (?, ?, 'commented', ?)",
        (pid, v_id, 'Vaishnavi commented on "Interstellar": "Deal! Making popcorn for Saturday 8 PM."'),
    )

    # Initial notifications for Vaishnavi
    notifications = [
        (
            v_id,
            r_id,
            "friend_request",
            "New friend request",
            "Rohan Patel (@rohan) sent you a friend request.",
            "/friends",
        ),
        (
            v_id,
            a_id,
            "recommendation",
            "Aarav Sharma recommended Interstellar",
            'Hey! I think you\'ll love Interstellar. The storyline is amazing. Watch this when you\'re free!',
            "/recommendations",
        ),
        (
            v_id,
            a_id,
            "playlist_comment",
            "New comment in Our Weekend Movies",
            'Aarav Sharma on "Interstellar": Save this for a big screen with good headphones!',
            f"/twin-playlists/{pid}",
        ),
    ]
    for uid, actor, ntype, title, msg, link in notifications:
        execute(
            """
            INSERT INTO notifications (user_id, actor_id, type, title, message, link_path)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (uid, actor, ntype, title, msg, link),
        )
