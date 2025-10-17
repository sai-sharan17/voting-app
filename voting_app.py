import streamlit as st
import sqlite3
import uuid
import qrcode
from PIL import Image
import io
import os

DB_FILE = 'voting.db'

# ---- Initialize DB ----
def init_db():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute('CREATE TABLE IF NOT EXISTS voters (id TEXT PRIMARY KEY, name TEXT, has_voted INTEGER)')
    c.execute('CREATE TABLE IF NOT EXISTS votes (candidate TEXT PRIMARY KEY, count INTEGER)')
    for candidate in ['Alice', 'Bob', 'Charlie']:
        c.execute('INSERT OR IGNORE INTO votes (candidate, count) VALUES (?, 0)', (candidate,))
    conn.commit()
    conn.close()

# ---- QR Code Generation ----
def generate_qr_code(data):
    qr = qrcode.make(data)
    buffer = io.BytesIO()
    qr.save(buffer, format="PNG")
    buffer.seek(0)
    return buffer

# ---- Pages ----
def home():
    st.title("🗳️ Welcome to the Voting Poll App")
    st.write("Use the sidebar to register, vote, or view results.")

def register():
    st.header("📝 Register as a Voter")
    name = st.text_input("Enter your full name")
    if st.button("Register"):
        if not name.strip():
            st.warning("Name is required.")
        else:
            voter_id = str(uuid.uuid4())
            conn = sqlite3.connect(DB_FILE)
            c = conn.cursor()
            c.execute("INSERT INTO voters (id, name, has_voted) VALUES (?, ?, 0)", (voter_id, name))
            conn.commit()
            conn.close()

            st.success("Voter registered successfully!")
            st.write("Your Voter ID:")
            st.code(voter_id)

            st.write("Scan or save your QR code below:")
            qr_img = generate_qr_code(voter_id)
            st.image(qr_img, width=200)

def vote():
    st.header("🗳️ Cast Your Vote")
    voter_id = st.text_input("Enter your Voter ID")
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT candidate FROM votes")
    candidates = [row[0] for row in c.fetchall()]
    candidate = st.selectbox("Select a candidate", candidates)
    if st.button("Submit Vote"):
        c.execute("SELECT has_voted FROM voters WHERE id = ?", (voter_id,))
        result = c.fetchone()
        if not result:
            st.error("Invalid Voter ID.")
        elif result[0] == 1:
            st.warning("You have already voted.")
        else:
            c.execute("UPDATE votes SET count = count + 1 WHERE candidate = ?", (candidate,))
            c.execute("UPDATE voters SET has_voted = 1 WHERE id = ?", (voter_id,))
            conn.commit()
            st.success(f"Vote cast for {candidate}!")
    conn.close()

def results():
    st.header("📊 Voting Results")
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT candidate, count FROM votes")
    results = c.fetchall()
    conn.close()

    for candidate, count in results:
        st.write(f"**{candidate}**: {count} votes")
    
    if results:
        winner = max(results, key=lambda x: x[1])[0]
        st.success(f"🏆 Leading: {winner}")

def admin_login():
    st.header("🔐 Admin Login")
    user = st.text_input("Username")
    pwd = st.text_input("Password", type="password")
    if st.button("Login"):
        if user == "admin" and pwd == "admin123":
            st.session_state["admin"] = True
            st.success("Logged in as admin.")
        else:
            st.error("Invalid credentials.")

# ---- Streamlit App ----
def main():
    st.set_page_config(page_title="Voting App", layout="centered")
    st.sidebar.title("📋 Menu")
    init_db()

    menu = st.sidebar.radio("Go to", ["Home", "Register", "Vote", "Admin Login", "Results"])

    if menu == "Home":
        home()
    elif menu == "Register":
        register()
    elif menu == "Vote":
        vote()
    elif menu == "Admin Login":
        admin_login()
    elif menu == "Results":
        if st.session_state.get("admin"):
            results()
        else:
            st.warning("Admin login required to view results.")

if __name__ == '__main__':
    main()
