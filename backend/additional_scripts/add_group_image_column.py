import sqlite3
import os

# Match config.py: instance/chat.db
DB_PATH = os.path.join(os.path.dirname(__file__), "instance", "chat.db")

def main():
    if not os.path.exists(DB_PATH):
        print(f"Database not found at {DB_PATH}. Skip (create_all will add the column for new DBs).")
        return
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("PRAGMA table_info(conversations)")
    columns = [row[1] for row in cur.fetchall()]
    if "image_url" in columns:
        print("Column image_url already exists.")
    else:
        cur.execute("ALTER TABLE conversations ADD COLUMN image_url VARCHAR(512)")
        conn.commit()
        print("Added image_url to conversations.")
    conn.close()

if __name__ == "__main__":
    main()
