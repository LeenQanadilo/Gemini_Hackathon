import streamlit as st
import sqlite3
import pandas as pd
from datetime import date

# --- CONFIGURATION & SETUP ---
st.set_page_config(page_title="Classroom RPG", page_icon="🛡️", layout="wide")

# Database Connection
def get_connection():
    conn = sqlite3.connect("classroom_rpg.db")
    return conn

def init_db():
    conn = get_connection()
    c = conn.cursor()
    
    # Create Heroes Table
    c.execute('''CREATE TABLE IF NOT EXISTS heroes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT,
                    email TEXT,
                    avatar TEXT,
                    total_xp INTEGER DEFAULT 0,
                    current_level INTEGER DEFAULT 1,
                    guild_team TEXT
                )''')
    
    # Create QuestBoard Table
    c.execute('''CREATE TABLE IF NOT EXISTS quest_board (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    quest_name TEXT,
                    description TEXT,
                    type TEXT,
                    xp_reward INTEGER,
                    due_date DATE,
                    status TEXT
                )''')
    
    # Create AdventureLog Table
    c.execute('''CREATE TABLE IF NOT EXISTS adventure_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    quest_id INTEGER,
                    student_id INTEGER,
                    submission_text TEXT,
                    proof_of_work TEXT,
                    ai_feedback TEXT,
                    score INTEGER,
                    FOREIGN KEY(quest_id) REFERENCES quest_board(id),
                    FOREIGN KEY(student_id) REFERENCES heroes(id)
                )''')
    conn.commit()
    conn.close()

# Initialize DB on first run
init_db()

# --- HELPER FUNCTIONS ---
def get_xp_for_next_level(current_level):
    return current_level * 1000  # Simple logic: Level 1 needs 1000XP, Level 2 needs 2000XP

def calculate_level(total_xp):
    # Very basic level logic
    return (total_xp // 1000) + 1

# --- SIDEBAR NAVIGATION ---
st.sidebar.title("🏰 Classroom Menu")
menu = st.sidebar.radio("Navigate", ["🏆 Leaderboard", "📜 Quest Board", "⚔️ Submit Work", "⚙️ Teacher Admin"])

# --- PAGE: LEADERBOARD ---
if menu == "🏆 Leaderboard":
    st.title("🏆 Hall of Heroes")
    st.markdown("Here stand the bravest students in the realm.")
    
    conn = get_connection()
    df = pd.read_sql_query("SELECT name, guild_team, current_level, total_xp, avatar FROM heroes ORDER BY total_xp DESC", conn)
    conn.close()

    if not df.empty:
        # Display as a styled dataframe or metrics
        for index, row in df.iterrows():
            col1, col2, col3, col4 = st.columns([1, 2, 2, 1])
            with col1:
                st.image(row['avatar'] if row['avatar'] else "https://api.dicebear.com/7.x/adventurer/svg?seed=default", width=60)
            with col2:
                st.subheader(f"{row['name']}")
                st.caption(f"Guild: {row['guild_team']}")
            with col3:
                st.progress(min((row['total_xp'] % 1000) / 1000, 1.0))
                st.caption(f"Level {row['current_level']} ({row['total_xp']} XP)")
            with col4:
                st.metric("Rank", f"#{index + 1}")
            st.divider()
    else:
        st.info("No heroes registered yet. Go to Admin to add students!")

# --- PAGE: QUEST BOARD ---
elif menu == "📜 Quest Board":
    st.title("📜 Quest Board")
    st.markdown("Accept challenges to earn XP and glory.")

    conn = get_connection()
    quests = pd.read_sql_query("SELECT * FROM quest_board WHERE status='Active'", conn)
    conn.close()

    if not quests.empty:
        col1, col2, col3 = st.columns(3)
        for index, quest in quests.iterrows():
            # Create a card-like layout using columns
            with col1 if index % 3 == 0 else col2 if index % 3 == 1 else col3:
                with st.container(border=True):
                    st.markdown(f"### {quest['quest_name']}")
                    st.caption(f"Type: {quest['type']}")
                    st.write(quest['description'])
                    st.markdown(f"**💰 Reward:** {quest['xp_reward']} XP")
                    st.markdown(f"**📅 Due:** {quest['due_date']}")
                    st.button(f"Accept Quest", key=f"q_{quest['id']}")
    else:
        st.info("No active quests available.")

# --- PAGE: SUBMIT WORK ---
elif menu == "⚔️ Submit Work":
    st.title("⚔️ Adventure Log")
    
    conn = get_connection()
    students = pd.read_sql_query("SELECT id, name FROM heroes", conn)
    active_quests = pd.read_sql_query("SELECT id, quest_name, xp_reward FROM quest_board WHERE status='Active'", conn)
    conn.close()

    if students.empty or active_quests.empty:
        st.warning("You need both Students and Active Quests to submit work.")
    else:
        with st.form("submission_form"):
            student_choice = st.selectbox("Who are you?", students['name'])
            quest_choice = st.selectbox("Which quest did you complete?", active_quests['quest_name'])
            
            # Map names back to IDs
            student_id = students[students['name'] == student_choice]['id'].values[0]
            quest_row = active_quests[active_quests['quest_name'] == quest_choice]
            quest_id = quest_row['id'].values[0]
            potential_xp = quest_row['xp_reward'].values[0]

            submission_text = st.text_area("Submission Text (Paste link or answer)")
            proof_file = st.file_uploader("Proof of Work (Image/Screenshot)", type=['png', 'jpg', 'jpeg'])
            
            submitted = st.form_submit_button("Submit to Log")
            
            if submitted:
                # SIMULATED AI FEEDBACK (To replace with real AI API later)
                simulated_ai_feedback = f"Great job on {quest_choice}! The submission looks valid."
                
                # Update Adventure Log
                conn = get_connection()
                c = conn.cursor()
                c.execute("INSERT INTO adventure_log (quest_id, student_id, submission_text, proof_of_work, ai_feedback, score) VALUES (?, ?, ?, ?, ?, ?)",
                          (quest_id, student_id, submission_text, str(proof_file.name) if proof_file else "None", simulated_ai_feedback, potential_xp))
                
                # Update Hero XP immediately (Gamification hook)
                c.execute("UPDATE heroes SET total_xp = total_xp + ? WHERE id = ?", (potential_xp, int(student_id)))
                
                # Recalculate Level
                c.execute("SELECT total_xp FROM heroes WHERE id = ?", (int(student_id),))
                new_total = c.fetchone()[0]
                new_level = calculate_level(new_total)
                c.execute("UPDATE heroes SET current_level = ? WHERE id = ?", (new_level, int(student_id)))
                
                conn.commit()
                conn.close()
                st.success(f"Work submitted! You earned {potential_xp} XP!")
                st.balloons()

# --- PAGE: ADMIN PANEL ---
elif menu == "⚙️ Teacher Admin":
    st.title("⚙️ Teacher Admin Panel")
    
    tab1, tab2 = st.tabs(["Add Hero", "Add Quest"])
    
    with tab1:
        st.subheader("Enroll a New Student")
        with st.form("add_hero"):
            name = st.text_input("Name")
            email = st.text_input("Email")
            guild = st.selectbox("Guild Team", ["Griffins", "Serpents", "Badgers", "Ravens"])
            # Generate a random avatar based on name using DiceBear API
            submit_hero = st.form_submit_button("Enroll Student")
            
            if submit_hero and name:
                avatar_url = f"https://api.dicebear.com/7.x/adventurer/svg?seed={name}"
                conn = get_connection()
                c = conn.cursor()
                c.execute("INSERT INTO heroes (name, email, avatar, guild_team) VALUES (?, ?, ?, ?)", (name, email, avatar_url, guild))
                conn.commit()
                conn.close()
                st.success(f"Hero {name} added to guild {guild}!")

    with tab2:
        st.subheader("Create New Quest")
        with st.form("add_quest"):
            q_name = st.text_input("Quest Name")
            q_desc = st.text_area("Description")
            q_type = st.selectbox("Type", ["Daily Challenge", "Boss Fight", "Side Quest"])
            q_xp = st.number_input("XP Reward", min_value=10, step=10)
            q_date = st.date_input("Due Date")
            q_status = st.selectbox("Status", ["Active", "Closed"])
            submit_quest = st.form_submit_button("Post Quest")
            
            if submit_quest and q_name:
                conn = get_connection()
                c = conn.cursor()
                c.execute("INSERT INTO quest_board (quest_name, description, type, xp_reward, due_date, status) VALUES (?, ?, ?, ?, ?, ?)",
                          (q_name, q_desc, q_type, q_xp, q_date, q_status))
                conn.commit()
                conn.close()
                st.success(f"Quest '{q_name}' posted!")
