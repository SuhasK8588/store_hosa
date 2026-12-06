from datetime import datetime
import folium
import streamlit as st
from streamlit_folium import st_folium

from login import login
from orders import orders
from product import product

# -----------------------------------------------------------------------------
# PAGE CONFIGURATION
# -----------------------------------------------------------------------------
st.set_page_config(
    page_title="Suhas Store — Official Web Store",
    page_icon="🛍️",
    layout="wide",
    initial_sidebar_state="expanded",
)

ADMIN_USERNAME = "suhas_k"
ADMIN_PASSWORD = "Suhas@123"
ADMIN_EMAIL = "admin@suhasstore.com"


class AdminCredentials:
    def __init__(self, username: str, password: str):
        self.username = username
        self.password = password


def _seed_admin_if_needed(auth_client):
    """Ensures the admin user exists without breaking on signature differences."""
    if not auth_client.authenticate(ADMIN_USERNAME, ADMIN_PASSWORD):
        try:
            auth_client.register_user(ADMIN_USERNAME, ADMIN_PASSWORD, ADMIN_EMAIL)
        except TypeError:
            try:
                auth_client.register_user(ADMIN_USERNAME, ADMIN_PASSWORD, email=ADMIN_EMAIL)
            except TypeError:
                auth_client.register_user(ADMIN_USERNAME, ADMIN_PASSWORD)


# -----------------------------------------------------------------------------
# SERVICE INITIALIZATION
# -----------------------------------------------------------------------------
@st.cache_resource
def get_services():
    auth = login()
    prod = product()
    order_svc = orders(auth_user=auth)
    _seed_admin_if_needed(auth)
    return auth, prod, order_svc


auth_svc, prod_svc, order_svc = get_services()


def verify_and_get_admin(username: str, password: str):
    """Validates admin credentials and guarantees a non-None user tuple."""
    if username != ADMIN_USERNAME or password != ADMIN_PASSWORD:
        return None

    _seed_admin_if_needed(auth_svc)

    user_row = auth_svc.login_user(ADMIN_USERNAME, ADMIN_PASSWORD)
    if user_row:
        return user_row

    return (0, ADMIN_USERNAME, "admin_verified", ADMIN_EMAIL)


# -----------------------------------------------------------------------------
# SESSION STATE
# -----------------------------------------------------------------------------
def init_state():
    defaults = {
        "user": None,
        "is_admin_session": False,
        "active_view": "login",
        "cart": {},
        "checkout_items": [],
        "map_lat": 12.9716,
        "map_lng": 77.5946,
        "status_banner": None,
    }
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val


init_state()


def set_banner(level: str, message: str):
    st.session_state.status_banner = (level, message)


def show_banner():
    if st.session_state.status_banner:
        level, message = st.session_state.status_banner
        getattr(st, level)(message)
        st.session_state.status_banner = None


# -----------------------------------------------------------------------------
# BALANCED UI STYLING
# -----------------------------------------------------------------------------
def apply_styles():
    is_admin = st.session_state.is_admin_session and st.session_state.active_view == "admin"
    banner_bg = (
        "linear-gradient(135deg, #111827 0%, #1f2937 100%)"
        if is_admin
        else "linear-gradient(135deg, #0f172a 0%, #1d4ed8 100%)"
    )

    st.markdown(
        f"""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

        html, body, [class*="css"] {{
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
        }}
        .store-header {{
            background: {banner_bg};
            color: #ffffff;
            padding: 1.5rem 1.85rem;
            border-radius: 14px;
            margin-bottom: 1.25rem;
        }}
        .store-header h1, .store-header h2 {{
            color: #ffffff !important;
            margin: 0.25rem 0 0.35rem 0;
            font-weight: 800;
        }}
        .store-header p {{
            color: #e2e8f0 !important;
            margin: 0;
            font-size: 0.95rem;
        }}
        .store-tag {{
            display: inline-block;
            background: rgba(255, 255, 255, 0.16);
            color: #ffffff;
            font-size: 0.72rem;
            font-weight: 700;
            letter-spacing: 0.05em;
            text-transform: uppercase;
            padding: 3px 10px;
            border-radius: 999px;
        }}
        .card-brand {{
            font-size: 0.72rem;
            font-weight: 700;
            text-transform: uppercase;
            color: #2563eb;
            letter-spacing: 0.04em;
        }}
        .card-title {{
            font-size: 1.05rem;
            font-weight: 700;
            margin: 2px 0 6px 0;
        }}
        .card-price {{
            font-size: 1.2rem;
            font-weight: 800;
            margin-bottom: 6px;
        }}
        .card-mrp {{
            text-decoration: line-through;
            color: #64748b;
            font-size: 0.88rem;
            font-weight: 500;
            margin-left: 6px;
        }}
        .card-off {{
            background: #dcfce7;
            color: #166534;
            font-size: 0.72rem;
            font-weight: 700;
            padding: 2px 8px;
            border-radius: 999px;
            margin-left: 6px;
        }}
        .card-desc {{
            font-size: 0.86rem;
            color: #475569;
            margin-bottom: 10px;
            min-height: 36px;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


apply_styles()


# -----------------------------------------------------------------------------
# HELPERS
# -----------------------------------------------------------------------------
def get_product_map():
    return {row[0]: row for row in prod_svc.get_all_products()}


def unit_price_for(p_row):
    _, _, _, base_price, discount, present_price, _, _ = p_row
    if present_price is not None:
        return round(float(present_price), 2)
    return round(float(base_price) - (float(base_price) * float(discount or 0.0) / 100.0), 2)


def cart_total_items():
    return sum(st.session_state.cart.values())


def cart_subtotal(prod_map):
    total = 0.0
    for pid, qty in st.session_state.cart.items():
        if pid in prod_map and qty > 0:
            total += unit_price_for(prod_map[pid]) * int(qty)
    return round(total, 2)


def add_item_to_cart(product_id: int, qty: int = 1):
    st.session_state.cart[product_id] = st.session_state.cart.get(product_id, 0) + int(qty)


def open_buy_now(product_id: int, qty: int = 1):
    st.session_state.checkout_items = [(product_id, int(qty))]
    st.session_state.active_view = "checkout"


def open_cart_checkout():
    items = [(pid, qty) for pid, qty in st.session_state.cart.items() if qty > 0]
    if not items:
        set_banner("warning", "Your cart is empty.")
        return
    st.session_state.checkout_items = items
    st.session_state.active_view = "checkout"


def sign_out():
    st.session_state.user = None
    st.session_state.is_admin_session = False
    st.session_state.cart = {}
    st.session_state.checkout_items = []
    st.session_state.active_view = "login"
    set_banner("info", "Signed out successfully.")


# -----------------------------------------------------------------------------
# SIDEBAR NAVIGATION
# -----------------------------------------------------------------------------
def render_navigation():
    if not st.session_state.user:
        return

    user_row = st.session_state.user
    prod_map = get_product_map()
    item_count = cart_total_items()
    subtotal = cart_subtotal(prod_map)

    with st.sidebar:
        st.markdown("### 🛍️ Suhas Store")
        role_label = "Admin Manager" if st.session_state.is_admin_session else "Customer"
        st.caption(f"**{user_row[1]}** · {role_label}")
        st.divider()

        nav_options = [
            ("storefront", "🏠 Storefront"),
            ("cart", f"🛒 Cart ({item_count})"),
            ("my_orders", "📦 My Orders"),
        ]
        if st.session_state.is_admin_session:
            nav_options.append(("admin", "⚙️ Admin Studio"))

        for view_key, label in nav_options:
            is_current = st.session_state.active_view == view_key
            if st.button(
                label,
                key=f"nav_{view_key}",
                type="primary" if is_current else "secondary",
                use_container_width=True,
            ):
                st.session_state.active_view = view_key
                st.rerun()

        st.divider()
        st.metric("Cart Subtotal", f"₹{subtotal:,.2f}")
        if st.button("🚪 Sign Out", use_container_width=True):
            sign_out()
            st.rerun()


# -----------------------------------------------------------------------------
# AUTHENTICATION VIEW
# -----------------------------------------------------------------------------
def view_login():
    st.markdown(
        """
        <div class="store-header">
            <span class="store-tag">Official Web Store</span>
            <h1>Suhas Store</h1>
            <p>Browse quality products, apply instant discounts, and pin exact delivery locations.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if st.session_state.user is not None:
        u = st.session_state.user
        st.success(f"Signed in as **{u[1]}**")
        c1, c2 = st.columns(2)
        with c1:
            if st.button("Open Storefront", type="primary", use_container_width=True):
                st.session_state.active_view = "storefront"
                st.rerun()
        with c2:
            if st.button("Sign Out", use_container_width=True):
                sign_out()
                st.rerun()
        return

    _, center_col, _ = st.columns([1, 2.2, 1])
    with center_col:
        tab_login, tab_register, tab_admin = st.tabs(
            ["🔑 Sign In", "📝 Register", "🛡️ Admin Login"]
        )

        with tab_login:
            with st.container(border=True):
                st.subheader("Customer Sign In")
                with st.form("signin_form"):
                    username = st.text_input("Username", placeholder="Enter your username")
                    password = st.text_input("Password", type="password", placeholder="Enter your password")
                    submit_login = st.form_submit_button("Sign In", type="primary", use_container_width=True)

                    if submit_login:
                        clean_user = username.strip()
                        if not clean_user or not password:
                            st.error("Please enter both username and password.")
                        elif clean_user == ADMIN_USERNAME:
                            admin_user = verify_and_get_admin(clean_user, password)
                            if admin_user:
                                st.session_state.user = admin_user
                                st.session_state.is_admin_session = True
                                st.session_state.active_view = "admin"
                                set_banner("success", f"Welcome back, {clean_user}!")
                                st.rerun()
                            else:
                                st.error("Invalid admin password.")
                        else:
                            user_record = auth_svc.login_user(clean_user, password)
                            if user_record:
                                st.session_state.user = user_record
                                st.session_state.is_admin_session = False
                                st.session_state.active_view = "storefront"
                                set_banner("success", f"Welcome back, {clean_user}!")
                                st.rerun()
                            else:
                                st.error("Invalid username or password.")

        with tab_register:
            with st.container(border=True):
                st.subheader("Create Account")
                with st.form("register_form"):
                    reg_user = st.text_input("Username", placeholder="Choose a username")
                    reg_email = st.text_input("Email Address", placeholder="name@example.com")
                    reg_pass = st.text_input("Password", type="password", placeholder="Create a password")
                    reg_pass_confirm = st.text_input("Confirm Password", type="password", placeholder="Re-enter password")
                    submit_reg = st.form_submit_button("Create Account", type="primary", use_container_width=True)

                    if submit_reg:
                        u_clean = reg_user.strip()
                        e_clean = reg_email.strip()
                        if not u_clean or not e_clean or not reg_pass:
                            st.error("All fields are required.")
                        elif u_clean == ADMIN_USERNAME:
                            st.error("That username is reserved.")
                        elif reg_pass != reg_pass_confirm:
                            st.error("Passwords do not match.")
                        elif not auth_svc.validate_email(e_clean):
                            st.error("Please enter a valid email address.")
                        elif auth_svc.email_exists(auth_svc.Hash_email(e_clean)) or auth_svc.email_exists(e_clean):
                            st.error("An account with this email already exists.")
                        else:
                            created = auth_svc.register_user(u_clean, reg_pass, e_clean)
                            if created:
                                logged_in = auth_svc.login_user(u_clean, reg_pass)
                                st.session_state.user = logged_in
                                st.session_state.is_admin_session = False
                                st.session_state.active_view = "storefront"
                                set_banner("success", f"Account created for {u_clean}!")
                                st.rerun()
                            else:
                                st.error("Registration failed. Username or email already exists.")

        with tab_admin:
            with st.container(border=True):
                st.subheader("Admin Login")
                st.caption("Restricted to store administrator account.")
                with st.form("admin_signin_form"):
                    adm_user = st.text_input("Admin Username", placeholder="suhas_k")
                    adm_pass = st.text_input("Admin Password", type="password", placeholder="Enter admin password")
                    submit_adm = st.form_submit_button("Sign In to Admin Studio", type="primary", use_container_width=True)

                    if submit_adm:
                        admin_user = verify_and_get_admin(adm_user.strip(), adm_pass)
                        if admin_user:
                            st.session_state.user = admin_user
                            st.session_state.is_admin_session = True
                            st.session_state.active_view = "admin"
                            set_banner("success", f"Signed in as {ADMIN_USERNAME}.")
                            st.rerun()
                        else:
                            st.error("Invalid admin credentials.")


# -----------------------------------------------------------------------------
# STOREFRONT VIEW
# -----------------------------------------------------------------------------
def view_storefront():
    products_list = prod_svc.get_all_products()
    user_orders = order_svc.get_user_orders(st.session_state.user[0])
    active_orders_count = 0 if isinstance(user_orders, str) else len(user_orders)

    st.markdown(
        """
        <div class="store-header">
            <span class="store-tag">Catalog</span>
            <h2>Explore Products</h2>
            <p>Compare prices, apply item quantities, and check out with map-based delivery.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    m1, m2, m3 = st.columns(3)
    m1.metric("Products", len(products_list))
    m2.metric("Cart Items", cart_total_items())
    m3.metric("Your Orders", active_orders_count)

    st.write("")

    if not products_list:
        st.info("No products are listed yet.")
        if st.session_state.is_admin_session:
            if st.button("Add Product in Admin Studio", type="primary"):
                st.session_state.active_view = "admin"
                st.rerun()
        return

    f_col1, f_col2, f_col3 = st.columns([2.2, 1, 1])
    with f_col1:
        search_q = st.text_input("Search", placeholder="Search product name or description...").strip().lower()
    with f_col2:
        brands = ["All Brands"] + sorted({p[2] for p in products_list if p[2]})
        chosen_brand = st.selectbox("Brand", brands)
    with f_col3:
        sort_by = st.selectbox("Sort", ["Featured", "Price: Low to High", "Price: High to Low", "Highest Discount"])

    filtered = [
        p for p in products_list
        if (not search_q or search_q in (p[1] or "").lower() or search_q in (p[6] or "").lower())
        and (chosen_brand == "All Brands" or p[2] == chosen_brand)
    ]

    if sort_by == "Price: Low to High":
        filtered.sort(key=unit_price_for)
    elif sort_by == "Price: High to Low":
        filtered.sort(key=unit_price_for, reverse=True)
    elif sort_by == "Highest Discount":
        filtered.sort(key=lambda r: float(r[4] or 0.0), reverse=True)

    if not filtered:
        st.warning("No matching products found.")
        return

    cols = st.columns(3)
    for idx, p_row in enumerate(filtered):
        p_id, p_name, p_brand, p_price, p_disc, _, p_desc, p_img = p_row
        now_price = unit_price_for(p_row)
        disc_val = float(p_disc or 0.0)
        base_val = float(p_price or 0.0)

        with cols[idx % 3]:
            with st.container(border=True):
                if p_img:
                    st.image(p_img, use_container_width=True)

                price_extra = ""
                if disc_val > 0:
                    price_extra = (
                        f'<span class="card-mrp">₹{base_val:,.2f}</span>'
                        f'<span class="card-off">{disc_val:.0f}% OFF</span>'
                    )

                st.markdown(
                    f"""
                    <div class="card-brand">{p_brand or "Suhas Store"}</div>
                    <div class="card-title">{p_name}</div>
                    <div class="card-price">₹{now_price:,.2f}{price_extra}</div>
                    <div class="card-desc">{(p_desc or "Available now.")[:95]}</div>
                    """,
                    unsafe_allow_html=True,
                )

                qty = st.number_input("Qty", min_value=1, max_value=99, value=1, step=1, key=f"prod_qty_{p_id}")
                b1, b2 = st.columns(2)
                with b1:
                    if st.button("Add to Cart", key=f"add_cart_{p_id}", use_container_width=True):
                        add_item_to_cart(p_id
