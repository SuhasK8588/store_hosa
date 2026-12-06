from datetime import datetime
import base64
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


# -----------------------------------------------------------------------------
# SERVICE INITIALIZATION & ADMIN SEEDING (FIXED)
# -----------------------------------------------------------------------------
@st.cache_resource
def get_services():
    auth = login()
    prod = product()
    order_svc = orders(auth_user=auth)

    # Ensure admin account exists in users_data.db regardless of register_user signature
    if not auth.authenticate(ADMIN_USERNAME, ADMIN_PASSWORD):
        try:
            auth.register_user(ADMIN_USERNAME, ADMIN_PASSWORD, ADMIN_EMAIL)
        except TypeError:
            auth.register_user(ADMIN_USERNAME, ADMIN_PASSWORD)

    return auth, prod, order_svc


auth_svc, prod_svc, order_svc = get_services()


def verify_and_get_admin(username: str, password: str):
    """Validates admin credentials and guarantees a non-None user tuple."""
    if username != ADMIN_USERNAME or password != ADMIN_PASSWORD:
        return None

    # Ensure DB record is present
    if not auth_svc.authenticate(ADMIN_USERNAME, ADMIN_PASSWORD):
        try:
            auth_svc.register_user(ADMIN_USERNAME, ADMIN_PASSWORD, ADMIN_EMAIL)
        except TypeError:
            auth_svc.register_user(ADMIN_USERNAME, ADMIN_PASSWORD)

    user_row = auth_svc.login_user(ADMIN_USERNAME, ADMIN_PASSWORD)
    if user_row:
        return user_row

    # Fallback tuple matching (id, username, password_hash, email_hash) if login_user differs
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
# MODERN E-COMMERCE HTML & CSS THEME
# -----------------------------------------------------------------------------
def apply_styles():
    is_admin_dark = st.session_state.is_admin_session and st.session_state.active_view == "admin"

    base_css = """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

    html, body, [class*="css"] {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    }

    /* Hide default Streamlit branding clutter */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}

    .hero-banner {
        background: linear-gradient(135deg, #0f172a 0%, #1e3a8a 55%, #2563eb 100%);
        color: #ffffff;
        padding: 2rem 2.25rem;
        border-radius: 18px;
        margin-bottom: 1.5rem;
        box-shadow: 0 12px 28px -8px rgba(37, 99, 235, 0.35);
        position: relative;
        overflow: hidden;
    }
    .hero-banner h1, .hero-banner h2 {
        color: #ffffff !important;
        font-weight: 800;
        letter-spacing: -0.02em;
        margin: 0 0 0.4rem 0;
    }
    .hero-banner p {
        color: #dbeafe !important;
        font-size: 1rem;
        margin: 0;
        max-width: 680px;
    }
    .hero-pill {
        display: inline-block;
        background: rgba(255, 255, 255, 0.16);
        backdrop-filter: blur(6px);
        color: #ffffff;
        font-size: 0.75rem;
        font-weight: 700;
        letter-spacing: 0.06em;
        text-transform: uppercase;
        padding: 4px 12px;
        border-radius: 999px;
        margin-bottom: 0.75rem;
        border: 1px solid rgba(255,255,255,0.25);
    }

    /* Product Card Styling */
    .product-meta-brand {
        font-size: 0.75rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        color: #2563eb;
        margin-bottom: 2px;
    }
    .product-title {
        font-size: 1.12rem;
        font-weight: 700;
        color: #0f172a;
        margin-bottom: 6px;
        line-height: 1.3;
    }
    .product-desc {
        font-size: 0.88rem;
        color: #475569;
        margin-bottom: 12px;
        min-height: 38px;
    }
    .price-row {
        display: flex;
        align-items: center;
        gap: 8px;
        margin-bottom: 12px;
    }
    .price-now {
        font-size: 1.35rem;
        font-weight: 800;
        color: #0f172a;
    }
    .price-old {
        text-decoration: line-through;
        color: #94a3b8;
        font-size: 0.92rem;
    }
    .discount-tag {
        background: #dcfce7;
        color: #15803d;
        font-size: 0.75rem;
        font-weight: 700;
        padding: 3px 9px;
        border-radius: 999px;
    }
    .status-pill {
        display: inline-block;
        padding: 4px 12px;
        border-radius: 999px;
        font-size: 0.78rem;
        font-weight: 700;
        background: #e0f2fe;
        color: #0369a1;
    }
    .badge-admin {
        display: inline-block;
        background: #f59e0b;
        color: #0f172a;
        font-weight: 800;
        font-size: 0.72rem;
        letter-spacing: 0.05em;
        padding: 4px 11px;
        border-radius: 999px;
        margin-bottom: 0.5rem;
    }
    .empty-img-box {
        height: 170px;
        background: linear-gradient(135deg, #f1f5f9 0%, #e2e8f0 100%);
        border-radius: 12px;
        display: flex;
        align-items: center;
        justify-content: center;
        color: #64748b;
        font-weight: 600;
        font-size: 0.85rem;
        margin-bottom: 10px;
    }
    </style>
    """
    st.markdown(base_css, unsafe_allow_html=True)

    if is_admin_dark:
        st.markdown(
            """
            <style>
            .stApp { background-color: #0b1120; color: #f1f5f9; }
            .hero-banner {
                background: linear-gradient(135deg, #1e293b 0%, #0f172a 100%);
                border: 1px solid #334155;
                box-shadow: 0 12px 28px -8px rgba(0, 0, 0, 0.6);
            }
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
        st.markdown("## 🛍️ Suhas Store")
        st.caption(f"Signed in as **{user_row[1]}**")
        if st.session_state.is_admin_session:
            st.markdown('<span class="badge-admin">ADMIN MANAGER</span>', unsafe_allow_html=True)
        else:
            st.markdown('<span class="status-pill">Verified Customer</span>', unsafe_allow_html=True)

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
# AUTHENTICATION VIEW (CUSTOMER + FIXED ADMIN LOGIN)
# -----------------------------------------------------------------------------
def view_login():
    st.markdown(
        """
        <div class="hero-banner">
            <span class="hero-pill">Official Storefront</span>
            <h1>Suhas Store</h1>
            <p>Curated essentials, instant discounts, and precision map-pinned doorstep delivery.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if st.session_state.user is not None:
        u = st.session_state.user
        st.success(f"Active session: **{u[1]}**")
        c1, c2 = st.columns(2)
        with c1:
            if st.button("Go to Storefront", type="primary", use_container_width=True):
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
            ["🔑 Customer Sign In", "📝 Create Account", "🛡️ Admin Console"]
        )

        with tab_login:
            with st.container(border=True):
                st.subheader("Welcome Back")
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
                                set_banner("success", f"Welcome back, Admin {clean_user}!")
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
                st.subheader("Create Customer Account")
                with st.form("register_form"):
                    reg_user = st.text_input("Username", placeholder="Choose a unique username")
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
                st.markdown('<span class="badge-admin">RESTRICTED ACCESS</span>', unsafe_allow_html=True)
                st.subheader("Admin & Store Manager Sign In")
                with st.form("admin_signin_form"):
                    adm_user = st.text_input("Admin Username", placeholder="suhas_k")
                    adm_pass = st.text_input("Admin Password", type="password", placeholder="Enter admin password")
                    submit_adm = st.form_submit_button("Enter Admin Studio", type="primary", use_container_width=True)

                    if submit_adm:
                        admin_user = verify_and_get_admin(adm_user.strip(), adm_pass)
                        if admin_user:
                            st.session_state.user = admin_user
                            st.session_state.is_admin_session = True
                            st.session_state.active_view = "admin"
                            set_banner("success", f"Authenticated as Admin Manager ({ADMIN_USERNAME}).")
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
        <div class="hero-banner">
            <span class="hero-pill">Featured Catalog</span>
            <h2>Explore Products</h2>
            <p>Shop the latest arrivals with instant discounts and live map delivery tracking.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    m1, m2, m3 = st.columns(3)
    m1.metric("Available Products", len(products_list))
    m2.metric("Items in Cart", cart_total_items())
    m3.metric("Your Orders", active_orders_count)

    st.write("")

    if not products_list:
        st.info("No products available in the catalog yet.")
        if st.session_state.is_admin_session:
            if st.button("➕ Add First Product in Admin Studio", type="primary"):
                st.session_state.active_view = "admin"
                st.rerun()
        return

    f_col1, f_col2, f_col3 = st.columns([2.2, 1, 1])
    with f_col1:
        search_q = st.text_input("Search products", placeholder="Search by name or keyword...").strip().lower()
    with f_col2:
        brands = ["All Brands"] + sorted({p[2] for p in products_list if p[2]})
        chosen_brand = st.selectbox("Brand", brands)
    with f_col3:
        sort_by = st.selectbox("Sort by", ["Featured", "Price: Low to High", "Price: High to Low", "Highest Discount"])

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
        st.warning("No products match your search or filter.")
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
                else:
                    st.markdown('<div class="empty-img-box">No Image Available</div>', unsafe_allow_html=True)

                price_html = f'<span class="price-now">₹{now_price:,.2f}</span>'
                if disc_val > 0:
                    price_html += (
                        f'<span class="price-old">₹{base_val:,.2f}</span>'
                        f'<span class="discount-tag">{disc_val:.0f}% OFF</span>'
                    )

                st.markdown(
                    f"""
                    <div class="product-meta-brand">{p_brand or "Suhas Select"}</div>
                    <div class="product-title">{p_name}</div>
                    <div class="price-row">{price_html}</div>
                    <div class="product-desc">{(p_desc or "Quality assured product.")[:95]}</div>
                    """,
                    unsafe_allow_html=True,
                )

                qty = st.number_input("Qty", min_value=1, max_value=99, value=1, step=1, key=f"prod_qty_{p_id}")
                b1, b2 = st.columns(2)
                with b1:
                    if st.button("🛒 Add", key=f"add_cart_{p_id}", use_container_width=True):
                        add_item_to_cart(p_id, int(qty))
                        set_banner("success", f"Added {int(qty)} × {p_name} to cart.")
                        st.rerun()
                with b2:
                    if st.button("⚡ Buy Now", key=f"buy_now_{p_id}", type="primary", use_container_width=True):
                        open_buy_now(p_id, int(qty))
                        st.rerun()


# -----------------------------------------------------------------------------
# CART VIEW
# -----------------------------------------------------------------------------
def view_cart():
    st.header("🛒 Shopping Cart")
    prod_map = get_product_map()
    active_entries = [(pid, qty) for pid, qty in st.session_state.cart.items() if pid in prod_map and qty > 0]

    if not active_entries:
        st.info("Your shopping cart is empty.")
        if st.button("Browse Storefront", type="primary"):
            st.session_state.active_view = "storefront"
            st.rerun()
        return

    for pid, qty in active_entries:
        p_row = prod_map[pid]
        u_price = unit_price_for(p_row)
        line_sum = round(u_price * qty, 2)

        with st.container(border=True):
            c_img, c_info, c_qty, c_tot, c_rem = st.columns([1.2, 3, 1.4, 1.4, 1])
            with c_img:
                if p_row[7]:
                    st.image(p_row[7], use_container_width=True)
            with c_info:
                st.markdown(f"**{p_row[1]}**")
                st.caption(f"{p_row[2] or 'Standard'} · Unit Price: ₹{u_price:,.2f}")
            with c_qty:
                new_qty = st.number_input("Qty", min_value=1, max_value=99, value=int(qty), key=f"cart_edit_{pid}")
                if int(new_qty) != int(qty):
                    st.session_state.cart[pid] = int(new_qty)
                    st.rerun()
            with c_tot:
                st.markdown(f"**₹{line_sum:,.2f}**")
            with c_rem:
                if st.button("✕", key=f"cart_rm_{pid}"):
                    st.session_state.cart.pop(pid, None)
                    st.rerun()

    st.divider()
    subtotal = cart_subtotal(prod_map)
    st.subheader(f"Subtotal: ₹{subtotal:,.2f}")
