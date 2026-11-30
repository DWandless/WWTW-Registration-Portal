
import streamlit as st
import pandas as pd
import os
from uuid import uuid4
from authlib.integrations.requests_client import OAuth2Session
import base64
from pathlib import Path
from helpers import hide_sidebar, remove_st_branding, apply_header_font, render_logo, verify_microsoft_id_token, get_authenticated_supabase

# ---------------------------------------------
# Icon loading
# ---------------------------------------------

BASE_DIR = Path(__file__).resolve().parent
ASSETS_DIR = BASE_DIR / "assets"
ICON_PATH = ASSETS_DIR / "page_icon.png"

# ---------------------------------------------
# Page Setup
# ---------------------------------------------

st.set_page_config(page_icon= ICON_PATH, layout="wide")
remove_st_branding()
hide_sidebar()
apply_header_font()

st.markdown(
    """
    <style>
    div.stButton > button[data-testid="baseButton-primary"],
    div.stButton > button[kind="primary"] {
        background-color: #6399F0 !important;
        color: white !important;
        border: 1px solid #6399F0 !important;
    }
    div.stButton > button[data-testid="baseButton-primary"]:hover,
    div.stButton > button[kind="primary"]:hover {
        background-color: #4D86EE !important;
        color: white !important;
        border: 1px solid #4D86EE !important;
    }
    div.stButton > button[data-testid="baseButton-primary"]:focus,
    div.stButton > button[kind="primary"]:focus {
        box-shadow: 0 0 0 0.2rem rgba(99, 153, 240, 0.35) !important;
    }

    [data-testid="stLinkButton"] a[data-testid="baseLinkButton-primary"],
    [data-testid="stLinkButton"] a[kind="primary"] {
        background-color: #6399F0 !important;
        color: white !important;
        border: 1px solid #6399F0 !important;
    }
    [data-testid="stLinkButton"] a[data-testid="baseLinkButton-primary"]:hover,
    [data-testid="stLinkButton"] a[kind="primary"]:hover {
        background-color: #4D86EE !important;
        color: white !important;
        border: 1px solid #4D86EE !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# Azure Credentials
azure = st.secrets["azure"]
CLIENT_ID = azure["client_id"]
CLIENT_SECRET = azure["client_secret"]
TENANT_ID = azure.get("tenant_id", "common")

# Azure OAuth Config
AUTHORITY = f"https://login.microsoftonline.com/{TENANT_ID}"
AUTHORIZE_URL = f"{AUTHORITY}/oauth2/authorize"
TOKEN_URL = f"{AUTHORITY}/oauth2/token"
REDIRECT_URI = "https://wwtw-registration.streamlit.app/"

oauth = OAuth2Session(
    client_id=CLIENT_ID,
    client_secret=CLIENT_SECRET,
    scope=["openid", "profile", "email"],
    redirect_uri=REDIRECT_URI,
)

LOGOUT_URL = f"{AUTHORITY}/oauth2/logout?post_logout_redirect_uri={REDIRECT_URI}"

# ---------------------------------------------
# Handle Microsoft redirect
# ---------------------------------------------
if "token" not in st.session_state:
    st.session_state["token"] = None

query_params = st.query_params

if "code" in query_params and st.session_state["token"] is None:
    token = oauth.fetch_token(
        url=TOKEN_URL,
        grant_type="authorization_code",
        code=query_params["code"],
        client_id=CLIENT_ID,
        client_secret=CLIENT_SECRET,
        redirect_uri=REDIRECT_URI,
    )
    st.session_state["token"] = token
    st.query_params.clear()
    st.rerun()

# ---------------------------------------------
# Logged-in flow
# ---------------------------------------------

token = st.session_state["token"]

if token and "id_token" in token:

    # Decode Microsoft ID Token
    try:
        decoded = verify_microsoft_id_token(token["id_token"])
    except Exception:
        st.error("Invalid login session. Please sign in again.")
        st.session_state.clear()
        st.stop()

    # Extract name + email from v1 token
    user_name_raw = decoded.get("name", "Unknown User")
    user_email = (
        decoded.get("preferred_username")
        or decoded.get("email")
        or decoded.get("upn")
        or decoded.get("unique_name")
        or ""
    )

    # Format full name
    if "," in user_name_raw:
        last, first = [x.strip() for x in user_name_raw.split(",", 1)]
        user_name = f"{first} {last}"
    else:
        user_name = user_name_raw.strip()

    st.session_state["user_name"] = user_name
    st.session_state["user_email"] = user_email

    st.set_page_config(page_title="Home", page_icon= ICON_PATH, layout="wide")

    # ---- Session bootstrap ----
    st.session_state.setdefault("SessionID", str(uuid4()))

    render_logo()

    st.title("Register for the Cumbrian Challenge with DXC Technology")
    st.write("---")

    # ---- Helpers ----
    def get_next_page():
        csv_file = "registrations.csv"
        sid = st.session_state.get("SessionID")
        if os.path.exists(csv_file):
            try:
                df = pd.read_csv(csv_file)
                if "SessionID" in df.columns and sid in df["SessionID"].values:
                    row = df[df["SessionID"] == sid].iloc[0]
                    def _val(key): return row[key] if key in row.index else None
                    personal_complete = all(_val(k) not in [None, "", float('nan')] for k in ["Name", "Email", "Employee ID", "Organisation"]) if any(k in row.index for k in ["Name", "Email", "Employee ID", "Organisation"]) else False
                    team_complete = all(_val(k) not in [None, "", float('nan')] for k in ["Team", "Captain", "Registered Team"]) if any(k in row.index for k in ["Team", "Captain", "Registered Team"]) else False
                    route_complete = (_val("Route") not in [None, "", float('nan')]) if ("Route" in row.index) else False
                    logistics_complete = any(_val(k) not in [None, "", float('nan')] for k in ["T-shirt", "Travelling From", "Notes", "Experience"]) if any(k in row.index for k in ["T-shirt", "Travelling From", "Notes", "Experience"]) else False
                    if not personal_complete: return "pages/3_Personal.py"
                    if not team_complete: return "pages/4_Team.py"
                    if not route_complete: return "pages/5_Route.py"
                    if not logistics_complete: return "pages/6_Logistics.py"
                    return "pages/7_Review.py"
            except Exception:
                pass
        return "pages/3_Personal.py"
    
    # ---- Intro Section ----
    st.markdown("""
    ### Join DXC Technology in Supporting Walking With The Wounded

    Welcome to DXC Technology’s official registration portal for the Cumbrian Challenge,
    the flagship fundraising event organised by Walking With The Wounded.

    Set in the stunning Lake District, this inspiring challenge brings teams together to tackle one of three scenic routes,
    raising vital funds to support veterans with their mental health, employment and housing needs.

    This year, unlike previous years, DXC will be sponsoring the event in partnership with Sunbelt,
    with a limited number of team places available.

    **Please only register your team once you have secured all 5 team members and collectively committed to achieving 100% of the recommended fundraising target.**
    """)

    st.write("") # spacing

    # Check if user is registered in Supabase
    client = get_authenticated_supabase()
    member_result = (
        client.table("members")
        .select("id, role, team_id, volunteering_area")
        .eq("employee_email", user_email.lower())
        .execute()
    )
    member_data = member_result.data[0] if member_result.data else None
    
   
    if member_data and (member_data.get("volunteering_area") or "").strip():
        st.info("You have signed up to be a volunteer for this years event, thank you!")

    # ---- Split Layout: New vs Existing ----
    if member_data is None:
        # User not registered - show registration button
        st.markdown("#### Register Here")
        st.write("Start your registration to join a team, volunteer, or both.")
        if st.button("Start New Registration", type="primary"):
            st.session_state["SessionID"] = str(uuid4())
            st.switch_page("pages/1_Agreement.py")
    elif str(member_data.get("role", "")).strip().lower() == "leader":
        # User is a Leader - show WWTW link
        st.markdown("#### Please make sure to register your team on the official Walking with the Wounded site.")
        st.write("**Please only register your team once you have secured all 5 team members and collectively committed to achieving 100% of the recommended fundraising target.**")

        registration_code = None
        team_route = None
        officially_registered = False
        try:
            team_id = member_data.get("team_id")
            if team_id:
                team_rows = (
                    client.table("teams")
                    .select("route, officially_registered")
                    .eq("id", team_id)
                    .limit(1)
                    .execute()
                    .data
                    or []
                )
                if team_rows:
                    team_route = team_rows[0].get("route")
                    officially_registered = bool(team_rows[0].get("officially_registered"))

            route_to_code = {
                "Peak": "DXCPEAK100",
                "Tough": "DXCTOUGH100",
                "Tougher": "DXCTOUGHER100",
                "Toughest": "DXCTOUGHEST100",
            }
            registration_code = route_to_code.get(team_route)
        except Exception:
            registration_code = None

        if registration_code:
            st.write("Team Leaders, please register your team on the official WWTW website using the button below.")
            st.write("After you have registered the team, tick the confirmation checkbox on this page.")
            st.write(f"Your team's registration code: {registration_code}")
        else:
            st.write("Your team registration code is not available yet. Please ensure your team route has been set.")

        if member_data.get("team_id"):
            checkbox_key = f"officially_registered_{member_data.get('team_id')}"
            if checkbox_key not in st.session_state:
                st.session_state[checkbox_key] = officially_registered

            confirmed = st.checkbox(
                "I confirm I have registered my team on the official Walking With The Wounded website",
                key=checkbox_key,
            )

            if bool(confirmed) != bool(officially_registered):
                try:
                    client.table("teams").update({"officially_registered": bool(confirmed)}).eq("id", member_data.get("team_id")).execute()
                    st.success("Updated team registration confirmation.")
                    st.rerun()
                except Exception as e:
                    st.error("Could not update team registration confirmation.")
                    st.exception(e)

        st.link_button("Register Team Here", "https://cumbrian-challenge.walkingwiththewounded.org.uk/users/sign_up", type="primary")

    elif str(member_data.get("role", "")).strip().lower() == "member":
        st.info("You have already registered, to update your details & manage your team please navigate to the Update Resistrations page or contact an admin")

    st.divider()
    
    # ---- Split Layout: New vs Existing ----
    col3, col4, col5, col6 = st.columns(4)

    with col3:
        st.markdown("#### Update Registrations")
        st.write("View/Edit your current team and registration details.")
        if st.button("View Details", type="secondary"):
            st.session_state["SessionID"] = str(uuid4())
            st.switch_page("pages/10_Registration_Details.py")
    
    with col4:
        st.markdown("#### Admin Panel")
        st.write("Access administrative functions and manage registrations.")
        if st.button("Admin Panel", type="secondary"):
            st.session_state["SessionID"] = str(uuid4())
            st.switch_page("pages/9_Admin.py")

    with col5:
        st.markdown("#### Learn More")
        st.write("Learn more about the Cumbrian Challenge")
        st.link_button("Learn More", "https://walkingwiththewounded.org.uk/", type="secondary")
    
    with col6:
        st.markdown("#### Logout")
        st.write("Click below to securely log out of the portal.")
        if st.button("Logout", type="secondary"):
            # 1) Clear app-side state & caches
            st.session_state.clear()
            try:
                st.cache_data.clear()
                st.cache_resource.clear()
            except Exception:
                pass
            # 2) Clear any query parameters that might re-trigger auth flow
            try:
                st.query_params.clear()
            except Exception:
                pass
            # 3) Redirect the browser to Microsoft logout to end IdP session
            st.markdown(
                f"""
                <script>
                window.location.href = "{LOGOUT_URL}";
                </script>
                """,
                unsafe_allow_html=True,
            )

# ---------------------------------------------
# Login button (not logged in)
# ---------------------------------------------
else:
    auth_url, _ = oauth.create_authorization_url(
        AUTHORIZE_URL,
        prompt="select_account",
        resource=CLIENT_ID,
    )

    # Get image
    BASE_DIR = Path(__file__).resolve().parent
    ASSETS_DIR = BASE_DIR / "assets"
    LOGO_PATH = ASSETS_DIR / "WWTW_2025.jpg"

    # Convert image to base64
    with open(LOGO_PATH, "rb") as img_file:
        encoded = base64.b64encode(img_file.read()).decode()

    st.markdown(
        f"""
        <style>
        html, body {{
            height: 100%;
            overflow: hidden;
        }}

        .stApp {{
            background-image:
                linear-gradient(rgba(0,0,0,0.4), rgba(0,0,0,0.4)),
                url("data:image/jpg;base64,{encoded}");
            background-size: cover;
            background-position: center;
            background-repeat: no-repeat;
            height: 100vh;
            overflow: hidden;
        }}

        [data-testid="stAppViewContainer"],
        [data-testid="stMain"],
        section.main,
        .main,
        .block-container {{
            height: 100vh;
            overflow: hidden !important;
        }}

        * {{
            -ms-overflow-style: none;
            scrollbar-width: none;
        }}
        *::-webkit-scrollbar {{
            width: 0 !important;
            height: 0 !important;
        }}

        .login-wrap {{
            min-height: 80vh;
            display: flex;
            align-items: center;
            justify-content: center;
            padding: 2rem 1rem;
        }}

        .glass-card {{
            width: min(560px, 92vw);
            background: rgba(255, 255, 255, 0.12);
            border: 1px solid rgba(255, 255, 255, 0.28);
            border-radius: 18px;
            padding: 2.25rem 2rem;
            backdrop-filter: blur(12px);
            -webkit-backdrop-filter: blur(12px);
            box-shadow: 0 16px 40px rgba(0,0,0,0.35);
        }}

        .glass-title {{
            color: white;
            font-size: 2.2rem;
            font-weight: 700;
            margin-bottom: 0.75rem;
            text-align: center;
        }}

        .glass-subtitle {{
            color: rgba(255, 255, 255, 0.88);
            font-size: 1.05rem;
            line-height: 1.55;
            text-align: center;
            margin: 0 0 1.75rem 0;
        }}

        .login-btn {{
            display: inline-block;
            width: 100%;
            text-align: center;
            padding: 14px 18px;
            background: rgba(255, 255, 255, 0.85);
            color: black;
            border-radius: 14px;
            text-decoration: none;
            font-weight: 600;
            font-size: 1.05rem;
            transition: all 0.25s ease;
        }}

        .login-btn:visited,
        .login-btn:active,
        .login-btn:focus {{
            color: black;
            text-decoration: none;
        }}

        .login-btn:hover {{
            background: rgba(0, 123, 255, 1);
            color: white;
            text-decoration: none;
            transform: scale(1.05);
        }}
        </style>
        """,
        unsafe_allow_html=True
    )

    st.markdown(
        f"""
        <div class="login-wrap">
          <div class="glass-card">
            <div class="glass-title">DXC's WWTW Registration Portal</div>
            <div class="glass-subtitle">Sign in with your Microsoft account to register for the Cumbrian Challenge, manage your team, or volunteer.</div>
            <a href="{auth_url}" class="login-btn">Login</a>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    


