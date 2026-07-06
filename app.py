import streamlit as st
import json
import os
import pandas as pd
from google import genai
from google.genai import types
from pydantic import BaseModel, Field

MAPPING_FILE = "mapping_history.json"
LEDGER_FILE = "ledger.csv"

class ReceiptLineItem(BaseModel):
    item: str = Field(description="The extracted name of the item or item abbreviation from the receipt")
    price: float = Field(description="The final price charged for this item")

class ReceiptData(BaseModel):
    items: list[ReceiptLineItem]

def load_mapping_history():
    if os.path.exists(MAPPING_FILE):
        with open(MAPPING_FILE, "r") as f:
            return json.load(f)
    return {}

def save_mapping_history(history):
    with open(MAPPING_FILE, "w") as f:
        json.dump(history, f, indent=2)

# --- NEW: Ledger Flat File Management ---
def log_to_ledger(buyer, my_share, wife_share):
    # Determine the absolute net change to the balance sheet
    # Positive means Wife owes Me, Negative means Me owe Wife
    if buyer == "Me":
        net_balance_change = wife_share  # She owes me her half
    else:
        net_balance_change = -my_share   # I owe her my half
        
    new_row = pd.DataFrame([{
        "Timestamp": pd.Timestamp.now().strftime("%Y-%m-%d %H:%M:%S"),
        "Buyer": buyer,
        "My Share": round(my_share, 2),
        "Wife Share": round(wife_share, 2),
        "Net Balance Change": round(net_balance_change, 2)
    }])
    
    if not os.path.exists(LEDGER_FILE):
        new_row.to_csv(LEDGER_FILE, index=False)
    else:
        new_row.to_csv(LEDGER_FILE, mode='a', header=False, index=False)

def get_running_balance():
    if not os.path.exists(LEDGER_FILE):
        return 0.0
    try:
        df = pd.read_csv(LEDGER_FILE)
        return df["Net Balance Change"].sum()
    except:
        return 0.0

def parse_receipt_image_live(uploaded_file):
    client = genai.Client()
    image_bytes = uploaded_file.read()
    
    prompt = """
    Analyze this grocery receipt image. Extract every single individual line item and its corresponding price.
    Ignore coupons, subtotals, taxes, or total summaries at the bottom—only pull individual products.
    Clean up egregious typos but keep the names recognizable to match shopping history.
    """
    
    response = client.models.generate_content(
        model='gemini-2.5-flash',
        contents=[
            types.Part.from_bytes(data=image_bytes, mime_type=uploaded_file.type),
            prompt
        ],
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=ReceiptData,
            temperature=0.1,
        ),
    )
    
    data = json.loads(response.text)
    return data["items"]

# --- UI Setup ---
st.set_page_config(page_title="Receipt Splitter", layout="centered")
st.title("🧾 Grocery Receipt Splitter")

# Sidebar for Batch History Monitoring
st.sidebar.title("📊 Cumulative Ledger")
running_total = get_running_balance()

if running_total > 0:
    st.sidebar.success(f"**Your Wife owes you: ${running_total:.2f}**")
elif running_total < 0:
    st.sidebar.warning(f"**You owe your Wife: ${abs(running_total):.2f}**")
else:
    st.sidebar.info("**Balances are completely even!**")

if os.path.exists(LEDGER_FILE):
    st.sidebar.write("### History Log")
    st.sidebar.dataframe(pd.read_csv(LEDGER_FILE), hide_index=True)
    if st.sidebar.button("Clear Ledger (Settle Up)"):
        os.remove(LEDGER_FILE)
        st.rerun()

st.write("Upload a receipt, assign items, and track balances with zero databases.")

mapping_history = load_mapping_history()
uploaded_file = st.file_uploader("Upload receipt image", type=["jpg", "jpeg", "png"])

if uploaded_file:
    file_id = f"processed_{uploaded_file.name}_{uploaded_file.size}"
    if file_id not in st.session_state:
        with st.spinner("Gemini is reading the receipt..."):
            try:
                st.session_state[file_id] = parse_receipt_image_live(uploaded_file)
            except Exception as e:
                st.error(f"API Error: {e}")
                st.stop()
                
    items = st.session_state[file_id]
    buyer = st.radio("Who paid for this entire receipt?", ["Me", "Wife"], horizontal=True)
    
    st.write("### Line Item Sorting")
    current_assignments = {}
    total_bill = 0.0
    
    for idx, row in enumerate(items):
        item_name = row["item"]
        price = row["price"]
        total_bill += price
        
        default_owner = mapping_history.get(item_name, "Both")

        col1, col2, col3 = st.columns([2, 1, 1])
        with col1:
            st.text(item_name)
        with col2:
            st.text(f"${price:.2f}")
        with col3:
            choice = st.selectbox(
                "Owner", 
                ["Me", "Wife", "Both"], 
                index=["Me", "Wife", "Both"].index(default_owner),
                key=f"item_{idx}_{uploaded_file.name}",
                label_visibility="collapsed"
            )
            current_assignments[item_name] = choice

    my_share = 0.0
    wife_share = 0.0
    
    for row in items:
        price = row["price"]
        owner = current_assignments[row["item"]]
        if owner == "Me":
            my_share += price
        elif owner == "Wife":
            wife_share += price
        elif owner == "Both":
            my_share += (price / 2)
            wife_share += (price / 2)
            
    st.markdown("---")
    st.write(f"**Total Raw Bill:** ${total_bill:.2f}")
    
    st.write("### Final Settlement")
    if buyer == "Me":
        st.info(f"You paid upfront. Your share is **${my_share:.2f}**. Your wife owes you **${wife_share:.2f}**.")
    else:
        st.info(f"Your wife paid upfront. Her share is **${wife_share:.2f}**. You owe her **${my_share:.2f}**.")
        
    # UPDATED: Clicking this now updates the dictionary AND logs the numerical math to the spreadsheet
    if st.button("Finalize & Log to Ledger", type="primary"):
        mapping_history.update(current_assignments)
        save_mapping_history(mapping_history)
        log_to_ledger(buyer, my_share, wife_share)
        st.toast("Saved to history and added to running ledger!", icon="💾")
        st.rerun()