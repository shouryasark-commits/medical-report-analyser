
import streamlit as st
import pandas as pd
from streamlit_option_menu import option_menu
import time
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import plotting_cp as grph
import backend_cp as bcd
import os
import extraction as patil 
from datetime import datetime
from matplotlib.backends.backend_pdf import PdfPages

# --- top of ui_cp.py -------------------------------------------------------------------------------

# --- PAGE CONFIG ---
st.set_page_config(page_title="Medical Report Analyser", layout="wide", page_icon="🏥")
# on hovering on the web tab, the title "Medical Report Analyzer" gets listed, page_icon is already
# on the tab on the left 


RECORD_FILE = 'record.csv'
# Ensure the file exists with the CORRECT headers including 'User'
EXPECTED_HEADER = "Filename,Date,Parameter,Value,Status,User,FilePath,Gender\n"

# Logic to clear record.csv contents on page refresh (start of new session) or launching the app
df_record = pd.read_csv(RECORD_FILE)

overwrite = 0
for col in df_record.columns:
    if (df_record[col] == "").all():
        overwrite = 1
        break
if overwrite == 1:
    if 'session_initialized' not in st.session_state:
        with open(RECORD_FILE, 'w') as f:
            f.write(EXPECTED_HEADER)
        st.session_state['session_initialized'] = True

status_map = {
            "HIGH": "🔴 HIGH",
            "LOW": "🔵 LOW",
            "Normal": "✅ Normal"
            }

UPLOAD_DIR = "uploaded_reports"

# Create the physical folder "uploaded_reports" if it doesn't exist on your computer
if not os.path.exists(UPLOAD_DIR):
    os.makedirs(UPLOAD_DIR)

# --- 1. INITIALIZE SESSION STATE variables in session_state dictionary to retain their values----------
if 'user_name' not in st.session_state:
    st.session_state.user_name = ""
if 'analysis_performed' not in st.session_state:
    st.session_state['analysis_performed'] = False
if 'current_analysis_files' not in st.session_state:
    st.session_state['current_analysis_files'] = []
if "user_gender" not in st.session_state:
    st.session_state.user_gender = ""
if "user_age" not in st.session_state:
    st.session_state.user_age = ""
if "user_blood_group" not in st.session_state:
    st.session_state.user_blood_group = ""
if "abnormal_df" not in st.session_state:
    st.session_state.abnormal_df = pd.DataFrame()
if "normal_df" not in st.session_state:
    st.session_state.normal_df = pd.DataFrame()
if "params" not in st.session_state:
    st.session_state.params = []
if "check" not in st.session_state:
    st.session_state.check = ""


# --- 2. LOGIN SCREEN ----------------------------------------------------------------------------------
if st.session_state.user_name == "":
    st.title("🏥 HealthTrack AI Login")
    name_input = st.text_input("Please enter your name to access your reports:")
    gender = st.selectbox("PLease select your gender", options = ["Male","Female"])
    age = st.number_input("Please enter your age", min_value=1, max_value=120, step=1)
    bg = st.selectbox("Please select your blood group", options = ["A+","A-","B+","B-","AB+","AB-","O+","O-"])
    st.session_state.user_gender = gender
    st.session_state.user_age = age
    st.session_state.user_blood_group = bg
    
    if st.button("Sign In"):
        # checking if return value of st.button("Sign In") = True when "Sign In" button is clicked
        if name_input.strip():
            # checking if it is not None
            st.session_state.user_name = name_input.strip()
            st.rerun() # Refresh the page to show the dashboard
        else:
            st.error("Name cannot be empty!")
    st.stop() # Prevents the rest of the app from loading until signed in
    # useful when the app doesn't try to show the dashboard before the login is complete

st.markdown("""
    <style>
    /* Sidebar stays blue gradient */
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #1e3a8a 0%, #0d1b2a 100%);
    }
    

    /* Main app body gets dark grey → black */
    .main, .block-container {
        background: linear-gradient(to bottom, #2e2e2e, #000000) fixed;
        color: #e6e9ef;}
    .block-container
        {
            padding-top: 4rem;
        }
    .nav-link:hover
    {
        border:2px solid green;
        translateY: 2px
    }
    </style>
""", unsafe_allow_html=True)
    #  CSS attribute selector.

# [data-testid="stSidebar"] targets any HTML element that has an attribute data-testid="stSidebar".
# In this case, Streamlit internally renders the sidebar <div> with that attribute so developers can style or test it.

# --- SIDEBAR NAVIGATION --------------------------------------------------------------------------------------

with st.sidebar:

    user_account = f"""
        <div style="background:linear-gradient(135deg, #00bfa5 0%, #0d47a1 100%); box-shadow: 0 4px 12px rgba(0, 0, 0, 0.3);border: 3px solid darkblue; box-shadow: 3px 3px 3px black; padding:6px
        ;border-radius:8px; font-size:20px; color:black; justify-content: center; font-weight: bold; backdrop-filter: blur(10px);
        -webkit-backdrop-filter: blur(10px); padding-bottom: 20px; padding-left:18px; height: 220px;"> 
        
        <h1 style = "color: white; font-size: 24px;">👤User Account:</h1>
        <div style = "background-color: white; padding-left: 20px; width: 240px; border-radius: 10px; text-align: left;">
        <b>Name:</b> {st.session_state.user_name}<br><b>Gender:</b> {st.session_state.user_gender}
        <br><b>Age:</b> {st.session_state.user_age} {"year" if st.session_state.user_age == 1 else "years"}
        <br><b>Blood Group:</b> {st.session_state.user_blood_group}
        </div>
        </div>"""
    logout_button = st.button("↩️ Logout", key="sidebar_logout", help="Log out of your session")
    st.markdown(user_account, unsafe_allow_html=True)

    st.markdown("""
    <style>
    .block-container {
        padding-top: 0rem;   /* reduce top padding */
    }
    h4 {
        margin-top: 0px;     /* reduce heading margin */
    }
    </style>
""", unsafe_allow_html=True)

    # ------------menu options in sidebar navigation-----------------------------------------------------------------------
    # st.divider()
    selected = option_menu(
        menu_title="🖥️ Main Menu", # Change "Navigation" to "Main Menu"
        options=["🏠 Home", "📊 Analyse Report", "🕒 View History"], 
        menu_icon="cast",
        default_index=0,
        styles={
            "container": {"padding": "5px", "background-color": "rgb(253, 253, 253, 0.8)", "border": "4px solid #ff4b4b"}, # Darker background for menu
            "menu-title": {"color": "#000000", "font-size": "20px", "font-weight": "bold"}, # Styled title to ensure visibility
            "nav-link": {"color": "black", "font-size": "18px", "font-weight": "bold", "border-bottom": "2px solid #000000"}, # Bold and big unselected text with divider
            "nav-link-selected": {"background-color": "#ff4b4b", "color": "#ffffff", "font-size": "18px", "font-weight": "bold", "border-bottom": "2px solid #000000"}, # Bold and big selected text with divider
        }
    )
    st.divider()

    
# --- PAGE: HOME ------------------------------------------------------------------------------------------------

col1, col2 = st.columns([6, 2])
with col1:
    animated_box_css = """
<style>
@keyframes glossySwipe {
    0% {
        background-position: 0% 50%;
    }
    50% {
        background-position: 100% 50%;
    }
    100% {
        background-position: 0% 50%;
    }
}

.glossy-card {
    /* Create a wide gradient. 
       Adding a bright white/translucent streak in the middle (#ffffff50) creates that "glossy reflection" look.
    */
    background: linear-gradient(
        135deg, 
        #00bfa5 0%, 
        #0d47a1 40%, 
        #ffffff40 50%, 
        #0d47a1 60%, 
        #00bfa5 100%
    );
    
    /* Make the background 3x wider than the card so it can slide back and forth */
    background-size: 300% 300%;
    
    /* Attach the animation: 6 seconds long, infinite loop, smooth easing */
    animation: glossySwipe 6s ease infinite;
    
    /* Card styling */
    border-radius: 12px;
    padding: 24px;
    color: white;
    box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.3);
    border: 1px solid rgba(255, 255, 255, 0.1);
    backdrop-filter: blur(10px);
    -webkit-backdrop-filter: blur(10px);
}

.glossy-card h2 {
    color: white;
    margin-top: 0;
    font-size: 24px;
}

.glossy-card p {
    color: rgba(255, 255, 255, 0.9);
    margin-bottom: 0;
}
</style>
"""

# 2. Inject the CSS into your Streamlit app
    st.markdown(animated_box_css, unsafe_allow_html=True)

# 3. Create the HTML box using your new glossy class
    st.markdown(
        """
        <div class="glossy-card">
            <h2 style = "font-size: 40px">✨ HealthTrack AI Premium</h2>
            <p>Advanced diagnostic models are online and actively monitoring telemetry data.</p>
        </div>
    """, 
    unsafe_allow_html=True
)
with col2:
    extra_style = """
<style>
.status-card {
    background: rgba(21, 115, 71, 0.15); /* Sleek translucent dark green */
    border: 1px solid rgba(25, 135, 84, 0.4);
    border-radius: 12px;
    padding: 24px; /* Matches the padding of your main banner */
    height: 100%;  /* Tells it to fill the available height */
    min-height: 140px; /* Forces it to be tall and match the banner */
    box-sizing: border-box;
    display: flex;
    flex-direction: column;
    justify-content: center;

}
</style>

"""
    st.markdown(extra_style, unsafe_allow_html=True)

# Use this HTML snippet in your right-hand column instead of st.success
    st.markdown(
    f"""
    <div class="status-card">
        <span style="color: #4ade80; font-weight: bold; font-size: 18px;">✅ System Status: Online</span>
        <span style="color: white; font-size: 16px; margin-top: 8px; margin-left: 3px;">📅Date: {datetime.now().strftime("%A, %B %d: %Y")}</span>
    </div>
    """,
    unsafe_allow_html=True
)

    if logout_button:
        st.session_state.user_name = ""
        st.session_state.user_gender = ""
        st.session_state.user_age = ""
        st.session_state.user_blood_group = ""
        st.toast("Logging out...!", icon="✅")
        time.sleep(2)
        st.rerun()
        

st.space()

if selected == "🏠 Home":
    st.markdown("""
        <div style="background-color: #ff4b4b; padding: 15px; border-radius: 20px; margin-bottom: 10px; box-shadow: 0 4px 6px rgba(0,0,0,0.1);">
            <h1 style="color: white; text-align: center; margin: 0; font-size: 2.2rem;">🏥 Medical Report Dashboard</h1>
        </div>
    """, unsafe_allow_html=True)
    st.divider()
    if st.session_state.check == "Analysis_Done":
        st.markdown(f"### 👋 Welcome **{st.session_state.user_name}**")
    else:
         st.markdown(f"### 👋 Welcome **{st.session_state.user_name}**")
         st.info("Please proceed to the **Analysis Report** option to generate your report.")
    st.caption("Monitoring your health records with precision.")
    st.write("Use this portal to integrate clinical data and visualise patient health trends.")
    
    # Consolidated unified HTML dashboard for displaying parameters analysed
    unified_dashboard_html = """
    <div style="border: 2px solid black; border-radius: 20px; overflow: hidden; box-shadow: 0 4px 6px rgba(0,0,0,0.05);">
        <table style="width: 100%; border-collapse: collapse; table-layout: fixed; background-color: white;">
            <thead>
                <tr style="background-color: #f39c12; color: white;">
                    <th colspan="3" style="padding: 15px; text-align: center; font-size: 1.2rem; border-bottom: 2px solid black; border-top-left-radius: 20px; border-top-right-radius: 20px;">📊 Biometric Parameters Analysed</th>
                </tr>
            </thead>
            <tbody style="color: #2c3e50;">
                <tr>
                    <td style="padding: 12px; border-right: 2px solid black; background-color: #FFF5F5; color: #C92A2A; font-weight: 900;">🩸Blood Sugar</td>
                    <td style="padding: 12px; border-right: 2px solid black; background-color: #E6F7FF; color: #0050B3; font-weight: 900;">💧Kidney Health</td>
                    <td style="padding: 12px; background-color: #F3E8FF; color: #6B21A8; font-weight: 900;">⚡Electrolyte</td>
                </tr>
                <tr>
                    <td style="padding: 12px; border-right: 2px solid black; background-color: #FFF9F9; font-weight: 600; color: black;">Glucose (Fasting)</td>
                    <td style="padding: 12px; border-right: 2px solid black; background-color: #F4FAFF; font-weight: 600; color: black;">Creatinine (Male)</td>
                    <td style="padding: 12px; background-color: #FAF5FF; font-weight: 600; color: black;">Sodium</td>
                </tr>
                <tr>
                    <td style="padding: 12px; border-right: 2px solid black; background-color: #FFF5F5; color: #C92A2A; font-weight: 900;">🧬Blood Health (Haemotology)</td>
                    <td style="padding: 12px; border-right: 2px solid black; background-color: #F4FAFF; font-weight: 600; color: black;">Creatinine (Female)</td>
                    <td style="padding: 12px; background-color: #FAF5FF; font-weight: 600; color: black;">Potassium</td>
                </tr>
                <tr>
                    <td style="padding: 12px; border-right: 2px solid black; background-color: #FFF9F9; font-weight: 600; color: black;">Haemoglobin (Male)</td>
                    <td style="padding: 12px; border-right: 2px solid black; background-color: #E6F7FF; color: #0050B3; font-weight: 900;">🧪Liver Health</td>
                    <td style="padding: 12px; background-color: #FAF5FF; font-weight: 600; color: black;">Calcium</td>
                </tr>
                <tr>
                    <td style="padding: 12px; border-right: 2px solid black; background-color: #FFF9F9; font-weight: 600; color: black;">Haemoglobin (Female)</td>
                    <td style="padding: 12px; border-right: 2px solid black; background-color: #F4FAFF; font-weight: 600; color: black;">ALT</td>
                    <td style="padding: 12px; background-color: #F3E8FF; color: #6B21A8; font-weight: 900;">🛡️Immune System Health</td>
                </tr>
                <tr>
                    <td style="padding: 12px; border-right: 2px solid black; background-color: #FFF9F9; font-weight: 600; color: black;">Platelets</td>
                    <td style="padding: 12px; border-right: 2px solid black; background-color: #F4FAFF; font-weight: 600; color: black;">AST</td>
                    <td style="padding: 12px; background-color: #FAF5FF; font-weight: 600; color: black;">WBC</td>
                </tr>
                <tr>
                    <td style="padding: 12px; border-right: 2px solid black; background-color: #FFF5F5; color: #C92A2A; font-weight: 900;">🧈Lipids</td>
                    <td style="padding: 12px; border-right: 2px solid black; background-color: #F4FAFF; font-weight: 600; color: black;">Albumin</td>
                    <td style="padding: 12px; background-color: #FAF5FF; font-weight: 600; color: black;">Eosinophils</td>
                </tr>
                <tr>
                    <td style="padding: 12px; border-right: 2px solid black; background-color: #FFF9F9; font-weight: 600; color: black;">Cholesterol</td>
                    <td style="padding: 12px; border-right: 2px solid black;"></td>
                    <td style="padding: 12px;"></td>
                </tr>
            </tbody>
        </table>
    </div>
    """
    st.markdown(unified_dashboard_html, unsafe_allow_html=True)
    st.divider()
   
    st.subheader("📋 Reports Center")
    report_tabs = st.tabs(["👁️View Report", "💾Download Report"])
    if st.session_state.check == "Analysis_Done":
        with report_tabs[0]:
                            
                                    filename = "report_analysis1.pdf"
                                    df_standards_analysis = pd.read_csv("standards.csv")
                                    
                                    # ----------READING BIOMETRICS PARAMETERS ANALYSED--------
                                    with PdfPages(filename) as pdf:
                                        # need to define fig, ax = plt.subplots(figsize = (10, 7)) for every new page 
                                        fig, ax = plt.subplots(figsize=(10, 7.8))
                                        ax.axis("off")
                                        x_pos = 0.03
                                        # --- HEADER TEXT ---
                                        ax.text(x_pos, 0.98,
                                                f'HealthTrack-AI Analysis Report\nDate of Report: {st.session_state.abnormal_df["Date"].values[0]}',
                                                color="darkblue", fontsize=24, fontweight="bold",
                                                transform=ax.transAxes)

                                        # --- SUBTITLE TEXT ---
                                        ax.text(x_pos, 0.90,
                                                "List of Biometric Parameters Analysed:",
                                                color="darkorange", fontsize=20, fontweight="bold",
                                                transform=ax.transAxes)

                                        # --- IMAGE ---
                                        img = plt.imread(r"C:\Users\supri\OneDrive\Pictures\Screenshots\Screenshot 2026-06-20 222224.png")

                                        

                                        # Fix vertical height, extend horizontally
                                        y_min, y_max = 0.04, 0.85                # keep vertical height fixed
                                        x_min, x_max = 0.00, 0.97                  # extend full width across page

                                        ax.imshow(img, extent=[x_min, x_max, y_min, y_max],
                                                aspect='auto', transform=ax.transAxes)
                                        # plt.text(0, 0.10, "Disclaimer:  HealthTrack AI is an automated analysis tool for informational purposes only. Please consult a healthcare professional for clinical diagnoses.")
                                        
                                        plt.tight_layout()

                                        pdf.savefig(fig)
                                        plt.close(fig)
                                            
                                        # ----------HIGH---------------------------------------------------------------------------
                                        fig, ax = plt.subplots(figsize = (10, 6))
                                        plt.text(0, 1.05, s="Following parameters are HIGH:",
                                                    color="red", fontsize=20, fontweight="bold")
                                        ax.axis("off")

                                        high_params = st.session_state.abnormal_df[st.session_state.abnormal_df["Status"] == "🔴 HIGH"]["Parameter"].unique()
                                            
                                        if len(high_params) == 0:
                                                plt.text(0, 0.68, s = "None!\n\nPlease scroll down to review the status\nof the other parameters", fontsize = 20, fontweight="bold", color = "black")
                                        else:
                                                high_df = st.session_state.abnormal_df[st.session_state.abnormal_df["Status"] == "🔴 HIGH"]
                                                for i, p in enumerate(high_params):
                                                    v = high_df[high_df["Parameter"] == p]["Value"].iloc[0]
                                                    
                                                    # Correct Lookup Logic
                                                    lookup_key = p
                                                    if p in ["Hemoglobin", "Creatinine"]:
                                                        lookup_key = f"{p} ({st.session_state.user_gender})"
                                                    elif p == "Glucose":
                                                        lookup_key = "Glucose (Fasting)"
                                                    
                                                    row = df_standards_analysis[df_standards_analysis["Parameter"] == lookup_key]
                                                    ref_str = f": ({row['Min_Value'].values[0]} - {row['Max_Value'].values[0]})" if not row.empty else ""
                                                    
                                                    plt.text(0, 0.45 - i*0.08, s = f"{i+1}. {p} -------------> {v} {ref_str}", fontsize = 18, fontweight="bold", color = "black")

                                        pdf.savefig(fig)
                                        plt.close()

                                        # ---LOW PARAMETERS---
                                        fig, ax = plt.subplots(figsize=(10, 6))
                                        ax.axis('off')
                                            
                                        plt.text(0, 1.05, s="Following parameters are LOW:",
                                                    color="red", fontsize=20, fontweight="bold")
                                            
                                        low_df = st.session_state.abnormal_df[st.session_state.abnormal_df["Status"].astype(str) == "🔵 LOW"]
                                        low_params = low_df["Parameter"].unique()
                                            
                                        if len(low_params) == 0:
                                                plt.text(0, 0.75, s = "None!\n\nPlease scroll down to review the status\nof the other parameters", fontsize = 20, fontweight="bold", color = "black")
                                        else:
                                                for i, p in enumerate(low_params):
                                                    # 1. Get value for specific parameter
                                                    v = low_df[low_df["Parameter"] == p]["Value"].iloc[0]
                                                    
                                                    # 2. Determine correct lookup key for gender-specific parameters
                                                    lookup_key = p
                                                    if p in ["Hemoglobin", "Creatinine"]:
                                                        lookup_key = f"{p} ({st.session_state.user_gender})"
                                                    elif p == "Glucose":
                                                        lookup_key = "Glucose (Fasting)"
                                                    
                                                    # 3. Lookup standard and extract values safely
                                                    row = df_standards_analysis[df_standards_analysis["Parameter"] == lookup_key]
                                                    if not row.empty:
                                                        min_v, max_v = row["Min_Value"].values[0], row["Max_Value"].values[0]
                                                        plt.text(0, 0.90 - i*0.08, s=f"{i+1}. {p}  ------------->  {v}: ({min_v} - {max_v})", fontsize=18, fontweight="bold", color="black")
                                                    else:
                                                        plt.text(0, 0.90 - i*0.08, s=f"{i+1}. {p}  ------------->  {v}", fontsize=18, fontweight="bold", color="black")

                                        pdf.savefig(fig)
                                        plt.close()
                                            


                                        # ---NORMAL PARAMETERS DATAFRAME IN PDF---
                                    

                                        fig, ax = plt.subplots(figsize=(10, 6))
                                        ax.axis('off')

                                        plt.text(0, 1.05, s="Following Parameters are NORMAL:",
                                                    color="green", fontsize=20, fontweight="bold")
                                            
                                        nrml_df = st.session_state.normal_df[st.session_state.normal_df["Status"].astype(str) == "✅ Normal"]
                                        normal_params = nrml_df["Parameter"].unique()
                                            
                                        if len(normal_params) == 0:
                                                plt.text(0, 0.75, s = "None!\n\nPlease scroll down to review the status\nof the other parameters", fontsize = 20, fontweight="bold", color = "black")
                                        else:
                                                for i, p in enumerate(normal_params):
                                                        plt.text(0, 0.90 - i*0.08, s = f"{i+1}. {p}", fontsize = 18, fontweight="bold", color = "black")
                                                    

                                        pdf.savefig(fig)
                                        plt.close()


                                        # ---HISTORICAL TREND ANALYSIS PLOTS-------------------------
                                        for i, p in enumerate(st.session_state.params):
                                                fig = grph.generate_medical_plot(p, focused_files=st.session_state['current_analysis_files'])
                                                ax = fig.gca()  # get current axes of this figure

                                                
                                                if i == 0:
                                                    fig.subplots_adjust(top=0.80)
                                                    ax.text(0, 1.16, "Historical trend graphs",
                                                            color="darkblue", fontsize=22, fontweight="bold",
                                                            transform=ax.transAxes)  # position relative to axes

                                                pdf.savefig(fig)
                                                plt.close(fig)
                                    st.success(f"📋 **Active Session:** Currently viewing report data for **{st.session_state.user_name}**.")
                                    st.pdf(filename)
                            
        with report_tabs[1]:
                            with open(filename, "rb") as f:
                                pdf_content = f.read()
                            st.success(f"**Active Session:** Summary Report is ready to be downloaded for **{st.session_state.user_name}**.")
                            st.download_button(label = "📥 Download your analysis report", data = pdf_content, file_name = filename, mime = "application/pdf")
    else:
         with report_tabs[0]:
              st.info("**Please Analyse a report/s to view it's summary**")
         with report_tabs[1]:
              st.info("**Please Analyse a report/s to download it's summary**")
        
    st.divider()

# Custom CSS for a professional, low-profile glowing 

# 1. Define the custom Info style with a soft blue ambient glow
    custom_info_style = """
    <style>
    .glowing-info {
        /* Replicating Streamlit's native dark-mode info colors */
        background-color: rgba(28, 127, 239, 0.08); 
        border: 1px solid rgba(28, 127, 239, 0.3);
        border-radius: 8px;
        padding: 16px 20px;
        margin: 16px 0;
        
        /* The Glow Effect: Elegant blue ambient light */
        box-shadow: 0 0 15px rgba(28, 127, 239, 0.15);
        
        /* Smooth transition for interacting */
        transition: all 0.3s ease-in-out;
        animation-name: glow;
        animation-duration: 2s;
        animation-timing-function: ease;
        animation-iteration-count: infinite;
    }

    /* Subtle hover interaction to make it feel reactive */
    @keyframes glow 
    {
    0% {
        border-color: rgba(28, 127, 239, 0.6);
        box-shadow: 0 0 22px rgba(28, 127, 239, 0.3);
        background-color: #b59412
    }
    50%
    {
        border-color: rgba(28, 127, 239, 0.6);
        box-shadow: 0 0 22px rgba(28, 127, 239, 0.3);
        background-color: #917424
    }
    100% {
        border-color: rgba(28, 127, 239, 0.6);
        box-shadow: 0 0 22px rgba(28, 127, 239, 0.3);
        background-color: #b8812a;
    }
    }
    </style>
    """
    st.markdown(custom_info_style, unsafe_allow_html=True)

    # 2. Render your custom glowing info block
    # You can use standard Markdown formatting inside the HTML text
    st.markdown(
        """
        <div class="glowing-info">
            <span style="color: #ffffff; font-size: 17px; line-height: 1.6;">
                <strong>Disclaimer ⚠️: HealthTrack AI is an automated analysis tool for informational purposes only. Please consult a 👨‍⚕️ healthcare professional for clinical diagnoses.</strong>
            </span>
        </div>
        """,
        unsafe_allow_html=True
    )
        
    st.divider()
# -------------------------------------------------------------------------------------------------------------------
# --- PAGE: ANALYSE REPORT ---
elif selected == "📊 Analyse Report":
    st.markdown("""
        <div style="background-color: #ff4b4b; padding: 15px; border-radius: 20px; margin-bottom: 10px; box-shadow: 0 4px 6px rgba(0,0,0,0.1);">
            <h1 style="color: white; text-align: center; margin: 0; font-size: 2.2rem;">🔍 Report Analysis</h1>
        </div>
    """, unsafe_allow_html=True)
    st.divider()
    # if st.session_state.check == "Analysis_Done":
    st.markdown(f"### 👋 Welcome **{st.session_state.user_name}**")
    st.caption("Monitoring your health records with precision.")
    st.info("**Upload one or more medical PDFs to extract data and visualise trends.**")

    source_option = st.radio(
        "Select Report Source:",
        ["Upload New PDF", "Select from History"],
        horizontal=True
    )
    
    st.divider()
    
    uploaded_files=[]
    # list of uploaded file objects

    # --- OPTION A: UPLOAD NEW --------------
    if source_option == "Upload New PDF":
        uploaded_files = st.file_uploader(
            "Choose Blood Report PDF files", 
            type=["pdf"], 
            accept_multiple_files=True
        )

        if uploaded_files:
            if len(uploaded_files)==1:
                st.write(f"📁 {len(uploaded_files)} file ready for processing.")
            if len(uploaded_files)>1:
                st.write(f"📁 {len(uploaded_files)} files ready for processing.")
            
            if st.button("Analyse All Reports", type="primary"):
            # Primary button → It gets a highlighted look, here it's red to indicate it’s the main action on the page.
                
                st.session_state['current_analysis_files'] = [f.name for f in uploaded_files]
                # stores that list of names of all uploaded file objects under the key "current_analysis_files" 
                # of Streamlit’s session state dictionary
                
                with st.spinner('Processing new uploads...'):

                    for uploaded_file in uploaded_files:
                #   Save the file in the required file path = UPLOAD_DIR

                        file_path = os.path.join(UPLOAD_DIR, uploaded_file.name)
                        # creates the full file path which specifies that, the file will be stored inside
                        # UPLOAD_DIR under its original name

                        with open(file_path, "wb") as f:
                            f.write(uploaded_file.getbuffer())
                            # Medical report PDFs are non-plain-text binary documents.
                            # .getbuffer() retrieves the raw byte stream of the uploaded PDF file 
                            # from memory so it can be physically saved down onto the local machine server unchanged.

                        # analysis happening by calling the backend_cp.py and extraction.py code
                        try:
                            # Patil's extraction code gets the file object's messy/raw text directly
                            messy_text = patil.extract_report_text(uploaded_file)
                            
                            # Extract the date
                            report_date = bcd.extract_report_date(messy_text)
                            
                            # Analyze, write to CSV, and get detected gender
                            detected_gender = bcd.extract_values_with_regex(messy_text, report_date, uploaded_file.name)

                            st.write(f"✅ **{uploaded_file.name}** processed. Detected Gender: `{detected_gender}`")
                            
                            st.session_state['analysis_performed'] = True
                            #  it’s a switch that signals the UI to move from uploading to showing analysis output.
                            # st.session_state is just a Python dictionary that persists values across reruns

                            df_fix = pd.read_csv(RECORD_FILE)
                            # df_fix stores uploaded patient data of RECORD_FILE = "record.csv"

                            # Ensure the columns exist before assigning
                            if 'User' not in df_fix.columns:
                                df_fix['User'] = None
                            if 'FilePath' not in df_fix.columns:
                                df_fix['FilePath'] = None

                            # Fill the missing info for the rows just added
                            df_fix.loc[df_fix['Filename'] == uploaded_file.name, 'User'] = st.session_state.user_name
                            df_fix.loc[df_fix['Filename'] == uploaded_file.name, 'FilePath'] = file_path
                            df_fix.to_csv(RECORD_FILE, index=False)

                        except Exception as e:
                            st.error(f"Error processing {uploaded_file.name}: {e}")

                    if len(uploaded_files)==1:
                        st.success(f"Successfully processed {len(uploaded_files)} report!")
                    if len(uploaded_files)>1:
                        st.success(f"Successfully processed {len(uploaded_files)} reports!")

    # ---OPTION-B:SELECT FROM HISTORY--------------------------------------------------------------------------
    else:

        if os.path.exists(RECORD_FILE):
            df_hist = pd.read_csv(RECORD_FILE)
            # Get list of unique files previously uploaded by THIS user
            my_history = df_hist[df_hist['User'] == st.session_state.user_name]['Filename'].unique().tolist()
            
            if my_history:
                selected_history_files = st.multiselect(
                    "Select reports from your library to re-analyze/view:",
                    options=my_history )
                
                if st.button("Load Selected Reports", type="primary"):
                    # signal the display logic
                    st.session_state['current_analysis_files'] = selected_history_files
                    st.session_state['analysis_performed'] = True

                    if len(selected_history_files) > 0:
                        st.success(f"Loaded {len(selected_history_files)} report(s) from history.")
            else:
                st.info("Your history is empty. Please upload a new report first.")

        # ----------- DISPLAY RESULTS (Outside the button block) ----------------------------------------------
        # This part ensures that once record.csv is updated, the UI shows it and when value of st.session_state = True
        # for key = "analysis_performed".
        st.divider()
    if st.session_state['analysis_performed']:

        try:
                df_new = pd.read_csv('record.csv')
                
                # Filter the dataframe to only show the reports selected/uploaded in the current session
                if st.session_state['current_analysis_files']:
                    df_new = df_new[df_new['Filename'].isin(st.session_state['current_analysis_files'])]

                # Use a conditional inside the lambda to handle empty/NaN values safely
                df_new['FilePath'] = df_new['Filename'].apply(
                lambda x: os.path.join(UPLOAD_DIR, str(x)) if pd.notnull(x) else "")

                df_new['Report_Unit'] = df_new['Filename'] + " | " + df_new['Date'].astype(str)


                # ---Displaying the detailed analysis--------------------------------------------------------------
                st.subheader("📋 Detailed Analysis")

                # combined slicer
                report_options = df_new['Report_Unit'].unique().tolist()
                selected_unit = st.selectbox(
                    "📂 Select a Specific Report to View", 
                    options=report_options,
                    help="Choose a report by its filename and date"
                        )
                
                # defining filtered_df here first containing all the columns for a "paritcular selected filename"
                filtered_df = df_new[df_new['Report_Unit'] == selected_unit].copy()
                filtered_df['Status'] = filtered_df['Status'].map(lambda x: status_map.get(x, x))
                
                # adding a slicer for parameter for a particular file
                report_options_parameter = filtered_df['Parameter'].unique().tolist()
                select_options_parameter=st.selectbox("🧪 Select a specific parameter to view in this report",options=["All"]+report_options_parameter,help="Choose a parameter name to view its records")
                filtered_df_parameter = filtered_df[filtered_df['Parameter'] == select_options_parameter].copy()

                # adding a slicer for parameter for all files

                df_new['report_unit2']=df_new['Parameter'].astype(str)
                report_options_parameter_all=df_new['report_unit2'].unique().tolist()
                select_options_parameter_all=st.selectbox("🧪 Select a specific parameter to view in all reports",options=["None"]+report_options_parameter_all,help="Choose a parameter name to view its records across every uploaded")
                filtered_df2_parameter_all = df_new[df_new['Parameter'] == select_options_parameter_all].copy()

                # filtered_df2_parameter_all['Status'] = filtered_df2_parameter_all['Status'].map(lambda x: status_map.get(x, x))

                
                # Displaying the table
                # df_new = "record.csv"+("Report_Unit" column = filename + date)
                if not df_new.empty and len(df_new) > 1: # >1 to account for header

                    st.divider()
                    st.subheader("📋 Extracted Vitals") 
                    display_columns = ['Filename','Date','Parameter', 'Value', 'Status']
                    
                    # Logic to determine which target dataframe to use based on user slicers
                    if select_options_parameter_all != "None":
                        target_df = filtered_df2_parameter_all
                    elif select_options_parameter != "All":
                        target_df = filtered_df_parameter
                    else:
                        target_df = filtered_df
                        
                    # Split target data into Abnormal (HIGH/LOW)
                    abnormal_df = target_df[target_df['Status'].isin(["🔴 HIGH", "🔵 LOW"])]
                    st.session_state.abnormal_df = abnormal_df
                    
                    # ---SPLIT targte data in Normal Dataframe---
                    normal_df = target_df[target_df['Status'] == "✅ Normal"]
                    st.session_state.normal_df = normal_df

                    # --- Display Abnormal Parameters Section --------------------------------------------------------------------
                    st.markdown("""
                        <div style="background-color: #DC143C; padding: 10px; border-radius: 12px; margin-bottom: 10px; text-align: center; box-shadow: 0 2px 4px rgba(0,0,0,0.1);">
                            <h4 style="color: white; margin: 0; font-family: sans-serif;">⚠️ Abnormal Parameters Detected</h4>
                        </div>
                    """, unsafe_allow_html=True)

                    if not abnormal_df.empty:
                        st.dataframe(abnormal_df[display_columns], use_container_width=True, hide_index=True)
                        # def display_report(abn = abnormal_df[display_columns]):
                        #     return None if abn.empty else abn
                        
                    else:
                        st.info("No abnormal parameters detected in the selected records.")

                    # --- Display Normal Parameters Section ------------------------------------------------
                    st.markdown("""
                        <div style="background-color: #28a745; padding: 10px; border-radius: 12px; margin-top: 20px; margin-bottom: 10px; text-align: center; box-shadow: 0 2px 4px rgba(0,0,0,0.1);">
                            <h4 style="color: white; margin: 0; font-family: sans-serif;">✅ Normal Parameters</h4>
                        </div>
                    """, unsafe_allow_html=True)
                    if not normal_df.empty:
                        st.dataframe(normal_df[display_columns], use_container_width=True, hide_index=True)
                    else:
                        st.info("No parameters in the normal range found for this selection.")
                    
                    # ------------------------------------------------------------------------------------------------------------------------------
                    # enabling trend graphs
        
                    if st.session_state['current_analysis_files']: # Enable graphs if any files are selected/uploaded
                        st.markdown("---")
                        st.subheader("📈 Visual Historical Trends")
                        # Get unique parameters for the dropdown
                        params = df_new['Parameter'].unique().tolist()
                        st.session_state.params = params
                        selected_param = st.selectbox("Select Parameter to View Trend", options = params)
                        
                        # Call Shobhit's integrated plotting function
                        fig = grph.generate_medical_plot(selected_param, focused_files=st.session_state['current_analysis_files'])
                        if fig:
                            fig.tight_layout()
                            st.pyplot(fig, use_container_width=True)

                    # -------------------------------------------------------------------------------------------------------
                    st.divider()
                    st.subheader("Expected Diagnosis | Recommended Specialist")

                    # Expert System UI Integration
                    analysis_results = bcd.process_multiple_reports(st.session_state['current_analysis_files'])
                    
                    if analysis_results:
                        # Use tabs if there are multiple reports to keep the UI clean
                        report_tabs = st.tabs(list(analysis_results.keys()))
                        
                        for i, (filename, findings) in enumerate(analysis_results.items()):
                            with report_tabs[i]:
                                # Iterate through the list of finding dictionaries from Tiered Logic
                                for finding in findings:
                                    card_html = f"""
<div style="background: linear-gradient(to right, #0F172A, #334155); padding: 20px; border-radius: 15px; border-left: 5px solid #9999ff; margin: 10px 0;">
    <p style="color: #9999ff; font-weight: bold; margin: 0; text-transform: uppercase; font-size: 0.75rem;">Clinical Suspicion</p>
    <h3 style="color: white; margin: 5px 0 10px 0; font-size: 1.4rem;">{finding['suspicion']}</h3>
    <p style="color: #e6e9ef; font-size: 0.85rem; margin-bottom: 15px; font-style: italic;">{finding['note']}</p>
    <p style="color: #9999ff; font-weight: bold; margin: 0; text-transform: uppercase; font-size: 0.75rem;">Recommended Specialist</p>
    <h4 style="color: white; margin: 5px 0 0 0;">👨‍⚕️ {finding['specialist']}</h4>
</div>
"""
                                    st.markdown(card_html, unsafe_allow_html=True)
                                    st.divider()
                    else:
                        st.info("Complete an analysis to see clinical recommendations.")
                        

                    
        except FileNotFoundError:
            st.warning("No records found. Please upload and analyse a report.")
    custom_info_style = """
    <style>
    .glowing-info {
        /* Replicating Streamlit's native dark-mode info colors */
        background-color: rgba(28, 127, 239, 0.08); 
        border: 1px solid rgba(28, 127, 239, 0.3);
        border-radius: 8px;
        padding: 16px 20px;
        margin: 16px 0;
        
        /* The Glow Effect: Elegant blue ambient light */
        box-shadow: 0 0 15px rgba(28, 127, 239, 0.15);
        
        /* Smooth transition for interacting */
        transition: all 0.3s ease-in-out;
        animation-name: glow;
        animation-duration: 2s;
        animation-timing-function: ease;
        animation-iteration-count: infinite;
    }

    /* Subtle hover interaction to make it feel reactive */
    @keyframes glow 
    {
    0% {
        border-color: rgba(28, 127, 239, 0.6);
        box-shadow: 0 0 22px rgba(28, 127, 239, 0.3);
        background-color: #b59412
    }
    50%
    {
        border-color: rgba(28, 127, 239, 0.6);
        box-shadow: 0 0 22px rgba(28, 127, 239, 0.3);
        background-color: #917424
    }
    100% {
        border-color: rgba(28, 127, 239, 0.6);
        box-shadow: 0 0 22px rgba(28, 127, 239, 0.3);
        background-color: #b8812a;
    }
    }
    </style>
    """
    st.markdown(custom_info_style, unsafe_allow_html=True)

    # 2. Render your custom glowing info block
    # You can use standard Markdown formatting inside the HTML text
    st.markdown(
        """
        <div class="glowing-info">
            <span style="color: #ffffff; font-size: 17px; line-height: 1.6;">
                <strong>Disclaimer ⚠️: HealthTrack AI is an automated analysis tool for informational purposes only. Please consult a 👨‍⚕️ healthcare professional for clinical diagnoses.</strong>
            </span>
        </div>
        """,
        unsafe_allow_html=True
    )


#--PAGE-View history---------------------------------------------------------------------------------------------
else:
    st.markdown("""
        <div style="background-color: #e74c3c; padding: 15px; border-radius: 20px; margin-bottom: 10px; box-shadow: 0 4px 6px rgba(0,0,0,0.1);">
            <h1 style="color: white; text-align: center; margin: 0; font-size: 2.2rem;">📜 Patient Report History</h1>
        </div>
    """, unsafe_allow_html=True)
    st.divider()
    st.subheader(f"👋 Welcome **{st.session_state.user_name}**")
    st.caption("Monitoring your health records with precision.")
    
    if os.path.exists('record.csv'):
        df_history = pd.read_csv('record.csv')
        # Get unique files for the current user
        user_files = df_history[df_history['User'] == st.session_state.user_name]['Filename'].unique()
        
        if len(user_files) > 0:
            for filename in user_files:
                col1, col2, col3 = st.columns([3, 1, 1])
                col1.write(f"📄 {filename}")
                
                # Create a download button for each file
                file_path = os.path.join(UPLOAD_DIR, filename)
                if os.path.exists(file_path):
                    with open(file_path, "rb") as f:
                        col2.download_button(
                            label="Download PDF",
                            data=f,
                            file_name=filename,
                            mime="application/pdf",
                            key=f"dl_{filename}" 
                        )
                
                # Add Remove button to delete records and physical file
                remove_button = col3.button("🗑️ Remove", key=f"rm_{filename}")
                if remove_button:
                    # 1. Update record.csv by filtering out the removed file's data
                    df_update = pd.read_csv(RECORD_FILE)
                    df_update = df_update[~((df_update['Filename'] == filename) & (df_update['User'] == st.session_state.user_name))]
                    df_update.to_csv(RECORD_FILE, index=False)
                    
                    # 2. Delete physical file from storage
                    if os.path.exists(file_path):
                        os.remove(file_path)
                        
                    st.toast(f"Report '{filename}' removed.")
                    time.sleep(0.8) # Brief pause to allow toast to be seen
                    st.rerun()

                st.divider()
        else:
            st.info("No reports found in your history.")
        custom_info_style = """ <style>
    .glowing-info {
        /* Replicating Streamlit's native dark-mode info colors */
        background-color: rgba(28, 127, 239, 0.08); 
        border: 1px solid rgba(28, 127, 239, 0.3);
        border-radius: 8px;
        padding: 16px 20px;
        margin: 16px 0;
        
        /* The Glow Effect: Elegant blue ambient light */
        box-shadow: 0 0 15px rgba(28, 127, 239, 0.15);
        
        /* Smooth transition for interacting */
        transition: all 0.3s ease-in-out;
        animation-name: glow;
        animation-duration: 2s;
        animation-timing-function: ease;
        animation-iteration-count: infinite;
    }

    /* Subtle hover interaction to make it feel reactive */
    @keyframes glow 
    {
    0% {
        border-color: rgba(28, 127, 239, 0.6);
        box-shadow: 0 0 22px rgba(28, 127, 239, 0.3);
        background-color: #b59412
    }
    50%
    {
        border-color: rgba(28, 127, 239, 0.6);
        box-shadow: 0 0 22px rgba(28, 127, 239, 0.3);
        background-color: #917424
    }
    100% {
        border-color: rgba(28, 127, 239, 0.6);
        box-shadow: 0 0 22px rgba(28, 127, 239, 0.3);
        background-color: #b8812a;
    }
    }
    </style>
    """
    st.markdown(custom_info_style, unsafe_allow_html=True)

    # 2. Render your custom glowing info block
    # You can use standard Markdown formatting inside the HTML text
    st.markdown(
        """
        <div class="glowing-info">
            <span style="color: #ffffff; font-size: 17px; line-height: 1.6;">
                <strong>Disclaimer ⚠️: HealthTrack AI is an automated analysis tool for informational purposes only. Please consult a 👨‍⚕️ healthcare professional for clinical diagnoses.</strong>
            </span>
        </div>
        """,
        unsafe_allow_html=True
    )
