import aiosqlite

DB_NAME = "places.db"

async def init_db():
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS places (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                city TEXT NOT NULL,
                district TEXT NOT NULL,
                category TEXT NOT NULL,
                name TEXT NOT NULL,
                address TEXT,
                description TEXT,
                photo_url TEXT,
                lat REAL,
                lon REAL
            )
        """)
        await db.commit()

async def add_place(city, district, category, name, address, description, photo_url, lat, lon):
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute(
            "INSERT INTO places (city, district, category, name, address, description, photo_url, lat, lon) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (city, district, category, name, address, description, photo_url, lat, lon)
        )
        await db.commit()

async def get_places(city, district, category):
    async with aiosqlite.connect(DB_NAME) as db:
        cursor = await db.execute(
            "SELECT name, address, description, photo_url, lat, lon FROM places WHERE city=? AND district=? AND category=?",
            (city, district, category)
        )
        return await cursor.fetchall()