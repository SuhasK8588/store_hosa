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
    page_title="Store",
    page_icon="🛍️",
    layout="wide",
    initial_sidebar_state="expanded",
)

ADMIN_USERNAME = "suhas_k"
ADMIN_PASSWORD = "Suhas@123"
ADMIN_EMAIL = "admin@store.local"


class AdminCredentials:
    def __init__(self, username: str, password: str):
        self.username = username
        self.password = password


def _seed_admin_if_needed(auth_client):
    """Ensures the admin user exists safely without raising signature/DB errors."""
    try:
        if not auth_client.authenticate(ADMIN_USERNAME, ADMIN_PASSWORD):
            try:
                auth_client.register_user(ADMIN_USERNAME, ADMIN_PASSWORD, ADMIN_EMAIL)
            except TypeError:
                try:
                    auth_client.register_user(ADMIN_USERNAME, ADMIN_PASSWORD, email=ADMIN_EMAIL)
                except TypeError:
                    auth_client.register_user(ADMIN_USERNAME, ADMIN_PASSWORD)
    except Exception:
        pass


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

    try:
        user_row = auth_svc.login_user(ADMIN_USERNAME, ADMIN_PASSWORD)
        if user_row:
            return user_row
    except Exception:
        pass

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
# REFINED STORE UI STYLING
# -----------------------------------------------------------------------------
def apply_styles():
    is_admin = st.session_state.is_admin_session and st.session_state.active_view == "admin"
    header_gradient = (
        "linear-gradient(120deg, #18181b 0%, #27272a 55%, #3f3f46 100%)"
        if is_admin
        else "linear-gradient(120deg, #0f172a 0%, #1e40af 60%, #2563eb 100%)"
    )

    st.markdown(
        f"""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

        html, body, [class*="css"] {{
            font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
        }}

        .block-container {{
            padding-top: 1.5rem;
            padding-bottom: 2.5rem;
        }}

        .store-banner {{
            background: {header_gradient};
            color: #ffffff;
            padding: 1.65rem 2rem;
            border-radius: 16px;
            margin-bottom: 1.35rem;
            border: 1px solid rgba(255, 255, 255, 0.12);
            box-shadow: 0 10px 25px -10px rgba(15, 23, 42, 0.35);
        }}
        .store-banner h1, .store-banner h2 {{
            color: #ffffff !important;
            margin: 0.35rem 0 0.35rem 0;
            font-weight: 800;
            letter-spacing: -0.02em;
        }}
        .store-banner p {{
            color: #e2e8f0 !important;
            margin: 0;
            font-size: 0.96rem;
        }}
        .store-pill {{
            display: inline-block;
            background: rgba(255, 255, 255, 0.16);
            color: #ffffff;
            font-size: 0.72rem;
            font-weight: 700;
            letter-spacing: 0.06em;
            text-transform: uppercase;
            padding: 4px 11px;
            border-radius: 999px;
        }}

        div[data-testid="stMetric"] {{
            background: #ffffff;
            border: 1px solid #e2e8f0;
            border-radius: 12px;
            padding: 0.85rem 1rem;
            box-shadow: 0 2px 8px rgba(15, 23, 42, 0.04);
        }}
        div[data-testid="stMetric"] label,
        div[data-testid="stMetric"] [data-testid="stMetricValue"] {{
            color: #0f172a !important;
        }}

        .p-brand {{
            font-size: 0.72rem;
            font-weight: 700;
            letter-spacing: 0.06em;
            text-transform: uppercase;
            color: #2563eb;
            margin-top: 0.35rem;
        }}
        .p-name {{
            font-size: 1.08rem;
            font-weight: 700;
            color: #0f172a;
            margin: 2px 0 6px 0;
            line-height: 1.3;
        }}
        .p-price-wrap {{
            display: flex;
            align-items: center;
            flex-wrap: wrap;
            gap: 6px;
            margin-bottom: 8px;
        }}
        .p-price {{
            font-size: 1.22rem;
            font-weight: 800;
            color: #0f172a;
        }}
        .p-mrp {{
            text-decoration: line-through;
            color: #94a3b8;
            font-size: 0.88rem;
            font-weight: 500;
        }}
        .p-off {{
            background: #dcfce7;
            color: #15803d;
            font-size: 0.72rem;
            font-weight: 700;
            padding: 2px 8px;
            border-radius: 999px;
        }}
        .p-desc {{
            font-size: 0.86rem;
            color: #475569;
            margin-bottom: 10px;
            min-height: 36px;
        }}
        .p-placeholder {{
            height: 150px;
            border-radius: 10px;
            background: linear-gradient(135deg, #f8fafc 0%, #e2e8f0 100%);
            display: flex;
            align-items: center;
            justify-content: center;
            color: #64748b;
            font-size: 0.85rem;
            font-weight: 600;
            margin-bottom: 6px;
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
    try:
        rows = prod_svc.get_all_products() or []
    except Exception:
        rows = []
    return {row[0]: row for row in rows}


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
        st.markdown("### 🛍️ Store")
        role_label = "Admin" if st.session_state.is_admin_session else "Customer"
        st.caption(f"**{user_row[1]}** · {role_label}")
        st.divider()

        nav_options = [
            ("storefront", "🏠 Storefront"),
            ("cart", f"🛒 Cart ({item_count})"),
            ("my_orders", "📦 My Orders"),
        ]
        if st.session_state.is_admin_session:
            nav_options.append(("admin", "⚙️ Admin"))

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
        <div class="store-banner">
            <span class="store-pill">Welcome</span>
            <h1>Store</h1>
            <p>Shop products, apply discounts, and set your delivery location on the map.</p>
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
                st.subheader("Sign In")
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
                                set_banner("success", f"Signed in as {clean_user}.")
                                st.rerun()
                            else:
                                st.error("Invalid admin password.")
                        else:
                            try:
                                user_record = auth_svc.login_user(clean_user, password)
                            except Exception:
                                user_record = None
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
                        elif (
    (hasattr(auth_svc, "hash_email") and auth_svc.email_exists(auth_svc.hash_email(e_clean)))
    or (hasattr(auth_svc, "Hash_email") and auth_svc.email_exists(auth_svc.Hash_email(e_clean)))
    or auth_svc.email_exists(e_clean)
):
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
                st.caption("Sign in with administrator credentials.")
                with st.form("admin_signin_form"):
                    adm_user = st.text_input("Admin Username", placeholder="Enter admin username")
                    adm_pass = st.text_input("Admin Password", type="password", placeholder="Enter admin password")
                    submit_adm = st.form_submit_button("Sign In", type="primary", use_container_width=True)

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
    try:
        products_list = prod_svc.get_all_products() or []
    except Exception:
        products_list = []

    try:
        user_orders = order_svc.get_user_orders(st.session_state.user[0])
        active_orders_count = 0 if isinstance(user_orders, str) or not user_orders else len(user_orders)
    except Exception:
        active_orders_count = 0

    st.markdown(
        """
        <div class="store-banner">
            <span class="store-pill">Catalog</span>
            <h2>Explore Products</h2>
            <p>Browse items, check discounts, add to cart, or order directly.</p>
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
            if st.button("Add Product", type="primary"):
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
                else:
                    st.markdown('<div class="p-placeholder">No Image</div>', unsafe_allow_html=True)

                mrp_html = f'<span class="p-mrp">₹{base_val:,.2f}</span>' if disc_val > 0 else ""
                off_html = f'<span class="p-off">{disc_val:.0f}% OFF</span>' if disc_val > 0 else ""

                st.markdown(
                    f"""
                    <div class="p-brand">{p_brand or "Store"}</div>
                    <div class="p-name">{p_name}</div>
                    <div class="p-price-wrap">
                        <span class="p-price">₹{now_price:,.2f}</span>
                        {mrp_html}
                        {off_html}
                    </div>
                    <div class="p-desc">{(p_desc or "Available now.")[:95]}</div>
                    """,
                    unsafe_allow_html=True,
                )

                qty = st.number_input("Qty", min_value=1, max_value=99, value=1, step=1, key=f"prod_qty_{p_id}")
                b1, b2 = st.columns(2)
                with b1:
                    if st.button("Add to Cart", key=f"add_cart_{p_id}", use_container_width=True):
                        add_item_to_cart(p_id, int(qty))
                        set_banner("success", f"Added {int(qty)} × {p_name} to cart.")
                        st.rerun()
                with b2:
                    if st.button("Buy Now", key=f"buy_now_{p_id}", type="primary", use_container_width=True):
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
        st.info("Your cart is empty.")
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
                st.caption(f"{p_row[2] or 'Store'} · ₹{u_price:,.2f} each")
            with c_qty:
                new_qty = st.number_input("Qty", min_value=1, max_value=99, value=int(qty), key=f"cart_edit_{pid}")
                if int(new_qty) != int(qty):
                    st.session_state.cart[pid] = int(new_qty)
                    st.rerun()
            with c_tot:
                st.markdown(f"**₹{line_sum:,.2f}**")
            with c_rem:
                if st.button("Remove", key=f"cart_rm_{pid}"):
                    st.session_state.cart.pop(pid, None)
                    st.rerun()

    st.divider()
    subtotal = cart_subtotal(prod_map)
    st.subheader(f"Subtotal: ₹{subtotal:,.2f}")

    a1, a2, a3 = st.columns([2, 1, 1])
    with a1:
        if st.button("Proceed to Checkout", type="primary", use_container_width=True):
            open_cart_checkout()
            st.rerun()
    with a2:
        if st.button("Continue Shopping", use_container_width=True):
            st.session_state.active_view = "storefront"
            st.rerun()
    with a3:
        if st.button("Clear Cart", use_container_width=True):
            st.session_state.cart = {}
            st.rerun()


# -----------------------------------------------------------------------------
# CHECKOUT & MAP VIEW
# -----------------------------------------------------------------------------
def render_delivery_address_builder():
    st.subheader("📍 Delivery Address & Map Location")
    st.caption("Enter delivery details and click on the map to set your pin.")

    r1_c1, r1_c2 = st.columns(2)
    with r1_c1:
        full_name = st.text_input("Recipient Name*", placeholder="Enter full name")
        phone = st.text_input("Phone Number*", placeholder="10-digit mobile number")
        alt_phone = st.text_input("Alternate Phone (Optional)", placeholder="Optional contact number")
        landmark = st.text_input("Landmark*", placeholder="Nearby landmark")
    with r1_c2:
        street = st.text_input("Street / Area*", placeholder="House or street details")
        city = st.text_input("City*", value="Bengaluru")
        state = st.text_input("State*", value="Karnataka")
        country = st.text_input("Country*", value="India")
        pin_code = st.text_input("PIN Code*", placeholder="e.g., 560037")

    c_lat, c_lng = st.columns(2)
    with c_lat:
        lat_in = st.number_input("Latitude", value=float(st.session_state.map_lat), format="%.6f")
    with c_lng:
        lng_in = st.number_input("Longitude", value=float(st.session_state.map_lng), format="%.6f")

    if lat_in != st.session_state.map_lat or lng_in != st.session_state.map_lng:
        st.session_state.map_lat = float(lat_in)
        st.session_state.map_lng = float(lng_in)

    m = folium.Map(location=[st.session_state.map_lat, st.session_state.map_lng], zoom_start=15)
    folium.Marker(
        [st.session_state.map_lat, st.session_state.map_lng],
        popup="Delivery Location",
        tooltip="Click map to move pin",
        icon=folium.Icon(color="red", icon="home"),
    ).add_to(m)
    m.add_child(folium.LatLngPopup())

    map_data = st_folium(m, width=780, height=340, key="order_delivery_map")
    if map_data and map_data.get("last_clicked"):
        clicked_lat = round(float(map_data["last_clicked"]["lat"]), 6)
        clicked_lng = round(float(map_data["last_clicked"]["lng"]), 6)
        if clicked_lat != st.session_state.map_lat or clicked_lng != st.session_state.map_lng:
            st.session_state.map_lat = clicked_lat
            st.session_state.map_lng = clicked_lng
            st.rerun()

    base_addr = order_svc.input_address(
        pin_code=pin_code.strip() or "000000",
        city=city.strip() or "City",
        state=state.strip() or "State",
        country=country.strip() or "India",
        phone_number=phone.strip() or "N/A",
        alternate_number=alt_phone.strip() or "None",
        landmark=landmark.strip() or street.strip() or "N/A",
        name=full_name.strip() or st.session_state.user[1],
    )
    street_part = f"Street: {street.strip()}, " if street.strip() else ""
    coord_part = f"GPS: ({st.session_state.map_lat:.6f}, {st.session_state.map_lng:.6f})"
    combined_address = f"{street_part}{base_addr} | {coord_part}"
    is_valid = bool(full_name.strip() and phone.strip() and (city.strip() or street.strip()))
    return combined_address, is_valid


def view_checkout():
    st.header("🧾 Checkout")
    prod_map = get_product_map()
    items = [(pid, qty) for pid, qty in st.session_state.checkout_items if pid in prod_map and qty > 0]

    if not items:
        st.warning("No checkout items selected.")
        if st.button("Return to Storefront"):
            st.session_state.active_view = "storefront"
            st.rerun()
        return

    with st.container(border=True):
        st.subheader("Order Summary")
        grand_total = 0.0
        for pid, qty in items:
            p_row = prod_map[pid]
            u_price = unit_price_for(p_row)
            line_total = round(u_price * qty, 2)
            grand_total = round(grand_total + line_total, 2)
            st.write(f"- **{p_row[1]}** × `{qty}` @ ₹{u_price:,.2f} = **₹{line_total:,.2f}**")
        st.markdown(f"### Total: ₹{grand_total:,.2f}")

    st.divider()
    address_str, addr_valid = render_delivery_address_builder()
    st.info(f"**Delivery Address:** {address_str}")

    c_place, c_cancel = st.columns([2, 1])
    with c_place:
        if st.button("Place Order", type="primary", use_container_width=True):
            if not addr_valid:
                st.error("Please enter Recipient Name, Phone Number, and City or Street.")
            else:
                uid = st.session_state.user[0]
                all_succeeded = True
                for pid, qty in items:
                    result = order_svc.place_order(uid, pid, int(qty), address_str)
                    if "successfully" not in str(result).lower():
                        all_succeeded = False
                        st.error(result)
                if all_succeeded:
                    for pid, _ in items:
                        st.session_state.cart.pop(pid, None)
                    st.session_state.checkout_items = []
                    st.session_state.active_view = "my_orders"
                    set_banner("success", "Order placed successfully!")
                    st.rerun()
    with c_cancel:
        if st.button("Cancel", use_container_width=True):
            st.session_state.active_view = "storefront"
            st.rerun()


# -----------------------------------------------------------------------------
# MY ORDERS VIEW
# -----------------------------------------------------------------------------
def view_my_orders():
    st.header("📦 My Orders")
    uid = st.session_state.user[0]
    try:
        result = order_svc.get_user_orders(uid)
    except Exception as exc:
        st.error(f"Could not load orders: {exc}")
        return

    if isinstance(result, str) or not result:
        st.info(result if isinstance(result, str) else "No orders found.")
        if st.button("Browse Storefront", type="primary"):
            st.session_state.active_view = "storefront"
            st.rerun()
        return

    prod_map = get_product_map()
    for row in result:
        order_id, _, prod_id, qty, total_price, order_date, status, addr = row
        prod_title = prod_map[prod_id][1] if prod_id in prod_map else f"Product #{prod_id}"

        with st.container(border=True):
            top_l, top_r = st.columns([4, 1])
            with top_l:
                st.markdown(f"**Order #{order_id} — {prod_title}**")
                st.write(f"Qty: `{qty}` · Total: **₹{float(total_price):,.2f}** · Status: `{status or 'Pending'}`")
                st.caption(f"Date: {order_date} · Address: {addr}")
            with top_r:
                if st.button("Cancel Order", key=f"cancel_order_{order_id}", use_container_width=True):
                    msg = order_svc.cancel_order(order_id, uid)
                    set_banner("info", msg)
                    st.rerun()


# -----------------------------------------------------------------------------
# ADMIN VIEW
# -----------------------------------------------------------------------------
def view_admin_studio():
    if not (st.session_state.user and st.session_state.is_admin_session):
        st.error("Access restricted to Admin.")
        if st.button("Go to Login"):
            st.session_state.active_view = "login"
            st.rerun()
        return

    st.markdown(
        """
        <div class="store-banner">
            <span class="store-pill">Admin</span>
            <h2>Catalog & Orders</h2>
            <p>Add products, update prices or discounts, and review customer orders.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    tab_add, tab_manage, tab_all_orders = st.tabs(
        ["➕ Add Product", "🛠️ Manage Products", "📋 All Orders"]
    )

    with tab_add:
        with st.form("create_product_form", clear_on_submit=True):
            p_name = st.text_input("Product Name*")
            p_brand = st.text_input("Brand Name")
            c1, c2 = st.columns(2)
            with c1:
                p_price = st.number_input("Base Price (₹)*", min_value=0.0, value=299.0, step=10.0)
            with c2:
                p_discount = st.number_input("Discount (%)", min_value=0.0, max_value=100.0, value=0.0, step=1.0)
            p_desc = st.text_area("Description")
            p_image = st.file_uploader("Product Image", type=["png", "jpg", "jpeg", "webp"])
            submitted = st.form_submit_button("Save Product", type="primary", use_container_width=True)

            if submitted:
                if not p_name.strip():
                    st.error("Product name is required.")
                else:
                    img_bytes = p_image.getvalue() if p_image is not None else None
                    prod_svc.add_product(
                        name=p_name.strip(),
                        price=float(p_price),
                        description=p_desc.strip(),
                        brand=p_brand.strip(),
                        image=img_bytes,
                        discount=float(p_discount),
                    )
                    st.success(f"Added **{p_name.strip()}**.")

    with tab_manage:
        catalog = prod_svc.get_all_products() or []
        if not catalog:
            st.info("No products in catalog.")
        for p_row in catalog:
            pid, pname, pbrand, pprice, pdisc, _, pdesc, _ = p_row
            with st.container(border=True):
                st.markdown(
                    f"**#{pid} · {pname}** ({pbrand or 'No Brand'}) — "
                    f"Base: ₹{float(pprice):,.2f} · Discount: {float(pdisc):.1f}% · "
                    f"Final: ₹{unit_price_for(p_row):,.2f}"
                )
                if pdesc:
                    st.caption(pdesc)

                u1, u2, u3, u4 = st.columns([2, 2, 1.2, 1.2])
                with u1:
                    field_choice = st.selectbox(
                        "Field",
                        ["name", "product_price", "product_discount", "product_description"],
                        key=f"upd_field_{pid}",
                    )
                with u2:
                    new_value_in = st.text_input("New Value", key=f"upd_val_{pid}")
                with u3:
                    st.write("")
                    st.write("")
                    if st.button("Update", key=f"upd_btn_{pid}", use_container_width=True):
                        try:
                            prod_svc.update_product(pid, field_choice, new_value_in)
                            set_banner("success", f"Updated {field_choice} for Product #{pid}.")
                            st.rerun()
                        except Exception as exc:
                            st.error(f"Update failed: {exc}")
                with u4:
                    st.write("")
                    st.write("")
                    if st.button("Delete", key=f"del_btn_{pid}", use_container_width=True):
                        prod_svc.remove_product(pid)
                        set_banner("warning", f"Deleted Product #{pid}.")
                        st.rerun()

    with tab_all_orders:
        manager = AdminCredentials(ADMIN_USERNAME, ADMIN_PASSWORD)
        try:
            orders_data = order_svc.get_all_orders(manager)
        except Exception as exc:
            st.error(f"Could not fetch orders: {exc}")
            orders_data = None

        if not orders_data or isinstance(orders_data, str):
            st.info(orders_data if isinstance(orders_data, str) else "No orders found.")
        else:
            table_rows = [
                {
                    "Order ID": r[0],
                    "User ID": r[1],
                    "Product ID": r[2],
                    "Qty": r[3],
                    "Total (₹)": r[4],
                    "Order Date": r[5],
                    "Status": r[6],
                    "Address": r[7],
                }
                for r in orders_data
            ]
            st.dataframe(table_rows, use_container_width=True, hide_index=True)


# -----------------------------------------------------------------------------
# ROUTER
# -----------------------------------------------------------------------------
show_banner()

if st.session_state.user is None:
    view_login()
else:
    render_navigation()
    page = st.session_state.active_view
    if page == "storefront":
        view_storefront()
    elif page == "cart":
        view_cart()
    elif page == "checkout":
        view_checkout()
    elif page == "my_orders":
        view_my_orders()
    elif page == "admin":
        view_admin_studio()
    else:
        view_login()
