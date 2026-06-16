import streamlit as st
import sqlite3
import pandas as pd
from datetime import date

st.set_page_config(page_title="Personal Expense Tracker", page_icon="💰", layout="wide")

DB_PATH = "expenses.db"


def get_connection():
    return sqlite3.connect(DB_PATH, check_same_thread=False)


def create_table():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            expense_date TEXT NOT NULL,
            category TEXT NOT NULL,
            description TEXT,
            amount REAL NOT NULL,
            payment_mode TEXT,
            notes TEXT
        )
    """)
    conn.commit()
    conn.close()


def add_expense(expense_date, category, description, amount, payment_mode, notes):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO expenses
        (expense_date, category, description, amount, payment_mode, notes)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (str(expense_date), category, description, amount, payment_mode, notes))
    conn.commit()
    conn.close()


def update_expense(record_id, expense_date, category, description, amount, payment_mode, notes):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        UPDATE expenses
        SET expense_date=?, category=?, description=?, amount=?, payment_mode=?, notes=?
        WHERE id=?
    """, (str(expense_date), category, description, amount, payment_mode, notes, record_id))
    conn.commit()
    conn.close()


def delete_expense(record_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM expenses WHERE id=?", (record_id,))
    conn.commit()
    conn.close()


def load_expenses():
    conn = get_connection()
    df = pd.read_sql_query("SELECT * FROM expenses ORDER BY expense_date DESC", conn)
    conn.close()
    return df


create_table()

st.title("💰 Personal Expense Tracker")
st.write("Track daily expenses, analyze monthly spending, view category-wise summaries, and export records.")

menu = st.sidebar.radio("Menu", ["Dashboard", "Add Expense", "Update / Delete Expense", "Upload CSV", "Export Data"])

df = load_expenses()

if not df.empty:
    df["expense_date"] = pd.to_datetime(df["expense_date"])
    df["month"] = df["expense_date"].dt.to_period("M").astype(str)

if menu == "Dashboard":
    st.subheader("Expense Dashboard")

    if df.empty:
        st.info("No expenses available. Add your first expense from the sidebar.")
    else:
        total_expense = df["amount"].sum()
        current_month = date.today().strftime("%Y-%m")
        current_month_expense = df[df["month"] == current_month]["amount"].sum()
        highest_category = df.groupby("category")["amount"].sum().idxmax()

        c1, c2, c3 = st.columns(3)
        c1.metric("Total Expense", f"₹ {total_expense:,.2f}")
        c2.metric("Current Month Expense", f"₹ {current_month_expense:,.2f}")
        c3.metric("Highest Spending Category", highest_category)

        st.divider()

        col1, col2, col3 = st.columns(3)
        with col1:
            month_filter = st.selectbox("Filter by Month", ["All"] + sorted(df["month"].unique().tolist(), reverse=True))
        with col2:
            category_filter = st.selectbox("Filter by Category", ["All"] + sorted(df["category"].unique().tolist()))
        with col3:
            payment_filter = st.selectbox("Filter by Payment Mode", ["All"] + sorted(df["payment_mode"].dropna().unique().tolist()))

        filtered = df.copy()

        if month_filter != "All":
            filtered = filtered[filtered["month"] == month_filter]
        if category_filter != "All":
            filtered = filtered[filtered["category"] == category_filter]
        if payment_filter != "All":
            filtered = filtered[filtered["payment_mode"] == payment_filter]

        st.dataframe(filtered, use_container_width=True)

        st.subheader("Category-wise Expense")
        category_summary = filtered.groupby("category")["amount"].sum().reset_index()
        st.bar_chart(category_summary.set_index("category"))

        st.subheader("Monthly Expense Trend")
        monthly_summary = df.groupby("month")["amount"].sum().reset_index()
        st.line_chart(monthly_summary.set_index("month"))

elif menu == "Add Expense":
    st.subheader("Add New Expense")

    with st.form("add_expense_form"):
        expense_date = st.date_input("Expense Date", value=date.today())
        category = st.selectbox("Category", ["Food", "Travel", "Shopping", "Bills", "Education", "Health", "Rent", "Other"])
        description = st.text_input("Description")
        amount = st.number_input("Amount", min_value=0.0, step=10.0)
        payment_mode = st.selectbox("Payment Mode", ["Cash", "UPI", "Card", "Bank Transfer", "Other"])
        notes = st.text_area("Notes")

        submitted = st.form_submit_button("Save Expense")

        if submitted:
            if amount <= 0:
                st.warning("Amount should be greater than zero.")
            else:
                add_expense(expense_date, category, description, amount, payment_mode, notes)
                st.success("Expense added successfully.")

elif menu == "Update / Delete Expense":
    st.subheader("Update or Delete Expense")

    if df.empty:
        st.info("No expense records available.")
    else:
        df["display"] = df["id"].astype(str) + " - " + df["expense_date"].astype(str) + " - " + df["category"] + " - ₹" + df["amount"].astype(str)
        selected = st.selectbox("Select Expense", df["display"].tolist())
        record_id = int(selected.split(" - ")[0])
        record = df[df["id"] == record_id].iloc[0]

        with st.form("update_expense_form"):
            expense_date = st.date_input("Expense Date", value=pd.to_datetime(record["expense_date"]).date())
            categories = ["Food", "Travel", "Shopping", "Bills", "Education", "Health", "Rent", "Other"]
            category = st.selectbox("Category", categories, index=categories.index(record["category"]) if record["category"] in categories else 0)
            description = st.text_input("Description", value=record["description"])
            amount = st.number_input("Amount", min_value=0.0, step=10.0, value=float(record["amount"]))
            modes = ["Cash", "UPI", "Card", "Bank Transfer", "Other"]
            payment_mode = st.selectbox("Payment Mode", modes, index=modes.index(record["payment_mode"]) if record["payment_mode"] in modes else 0)
            notes = st.text_area("Notes", value=record["notes"])

            updated = st.form_submit_button("Update Expense")

            if updated:
                update_expense(record_id, expense_date, category, description, amount, payment_mode, notes)
                st.success("Expense updated successfully.")

        if st.button("Delete Selected Expense"):
            delete_expense(record_id)
            st.warning("Expense deleted. Refresh the page to see updated data.")

elif menu == "Upload CSV":
    st.subheader("Upload Expenses CSV")

    st.write("CSV columns required: expense_date, category, description, amount, payment_mode, notes")

    sample = pd.DataFrame({
        "expense_date": ["2026-06-01", "2026-06-02"],
        "category": ["Food", "Travel"],
        "description": ["Lunch", "Bus ticket"],
        "amount": [250, 100],
        "payment_mode": ["UPI", "Cash"],
        "notes": ["", ""]
    })

    sample_csv = sample.to_csv(index=False).encode("utf-8")
    st.download_button("Download Sample CSV", sample_csv, "sample_expenses.csv", "text/csv")

    uploaded_csv = st.file_uploader("Upload CSV", type=["csv"])

    if uploaded_csv:
        try:
            upload_df = pd.read_csv(uploaded_csv)
            st.dataframe(upload_df, use_container_width=True)

            required_cols = ["expense_date", "category", "description", "amount", "payment_mode", "notes"]
            if all(col in upload_df.columns for col in required_cols):
                if st.button("Import CSV to Database"):
                    conn = get_connection()
                    upload_df[required_cols].to_sql("expenses", conn, if_exists="append", index=False)
                    conn.close()
                    st.success("CSV imported successfully.")
            else:
                st.error("CSV format is incorrect. Please use the sample format.")
        except Exception as e:
            st.error(f"Could not read CSV: {e}")

elif menu == "Export Data":
    st.subheader("Export Expense Records")

    if df.empty:
        st.info("No data to export.")
    else:
        export_df = df.drop(columns=["display", "month"], errors="ignore")
        st.dataframe(export_df, use_container_width=True)
        csv = export_df.to_csv(index=False).encode("utf-8")
        st.download_button(
            "Download Expenses CSV",
            data=csv,
            file_name="expense_records.csv",
            mime="text/csv"
        )
