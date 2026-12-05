import folium
import streamlit as st
from streamlit_folium import st_folium

from login import login
from orders import orders
from product import product

st.set_page_config(page_title="Suhas Store — Shop & Orders", page_icon="🛍️", layout="wide")

ADMIN_USERNAME = "suhas_k"
ADMIN_PASSWORD = "Suhas@123"


@st.cache_resource
def get_services():
    auth = login()
    prod = product()
    order_svc = orders(auth_user=auth)
    # Seed admin account once if not already present in USERS table
    if not auth.authenticate(ADMIN_USERNAME, ADMIN_PASSWORD):
        auth.register_user(ADMIN_USERNAME, ADMIN_PASSWORD, "9999999999")
    return auth, prod, order_svc


auth_svc, prod_svc, order_svc = get_services()


def init_state():
    defaults = {
        "user": None,              # Tuple from USERS: (id, username, password_hash, phone_number)
        "is_admin_session": False, # True only when logged in via Admin portal as suhas_k
        "active_view": "login",    # "login" | "storefront" | "checkout" | "my_orders" | "admin"
        "cart": {},                # {product_id: quantity}
        "checkout_items": [],      # List of (product_id, quantity) for Buy Now or Cart checkout
        "map_lat": 12.9716,
        "map_lng": 77.5946,
        "street_address": "",
        "status_banner": None,     # ("success" | "info" | "warning" | "error", message)
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


init_state()


def set_banner(kind: str, msg: str):
    st.session_state.status_banner = (kind, msg)


def show_banner():
    if st.session_state.status_banner:
        kind, msg = st.session_state.status_banner
        getattr(st, kind)(msg)
        st.session_state.status_banner = None


def apply_theme():
    if st.session_state.is_admin_session and st.session_state.active_view == "admin":
        st.markdown(
            """
            <style>
            .stApp { background-color: #0f172a; color: #f8fafc; }
            .admin-badge {
                display: inline-block;
                background: #f59e0b;
                color: #111827;
                font-weight: 700;
                padding: 4px 10px;
                border-radius: 999px;
                font-size: 0.8rem;
                letter-spacing: 0.04em;
                margin-bottom: 8px;
            }
            .admin-card {
                background: #1e293b;
                border: 1px solid #334155;
                border-radius: 12px;
                padding: 16px;
                margin-bottom: 12px;
            }
            </style>
            """,
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            """
            <style>
            .hero-box {
                background: linear-gradient(120deg, #eef2ff 0%, #f8fafc 100%);
                border: 1px solid #e2e8f0;
                border-radius: 14px;
                padding: 18px 22px;
                margin-bottom: 16px;
            }
            .price-tag {
                font-size: 1.2rem;
                font-weight: 700;
                color: #0f172a;
            }
            .strike-price {
                text-decoration: line-through;
                color: #64748b;
                font-size: 0.95rem;
                margin-left: 6px;
            }
            .disc-pill {
                background: #dcfce7;
                color: #166534;
                font-weight: 600;
                padding: 2px 8px;
                border-radius: 999px;
                font-size: 0.8rem;
                margin-left: 6px;
            }
            </style>
            """,
            unsafe_allow_html=True,
        )


apply_theme()


def get_product_map():
    return {p[0]: p for p in prod_svc.get_all_products()}


def effective_unit_price(p_row):
    # Schema: id, product_name, product_brand, product_price, discount, present_price, product_description, product_image
    _, _, _, base_price, discount, present_price, _, _ = p_row
    if present_price is not None:
        return float(present_price)
    return round(float(base_price) - (float(base_price) * float(discount or 0.0) / 100.0), 2)


def add_to_cart(product_id: int, qty: int = 1):
    st.session_state.cart[product_id] = st.session_state.cart.get(product_id, 0) + int(qty)


def start_buy_now(product_id: int, qty: int = 1):
    st.session_state.checkout_items = [(product_id, int(qty))]
    st.session_state.active_view = "checkout"


def start_cart_checkout():
    if not st.session_state.cart:
        set_banner("warning", "Your cart is empty.")
        return
    st.session_state.checkout_items = list(st.session_state.cart.items())
    st.session_state.active_view = "checkout"


def logout_user():
    st.session_state.user = None
    st.session_state.is_admin_session = False
    st.session_state.cart = {}
    st.session_state.checkout_items = []
    st.session_state.active_view = "login"
    set_banner("info", "You have been logged out.")


def render_top_nav():
    if not st.session_state.user:
        return

    user_row = st.session_state.user
    cart_count = sum(st.session_state.cart.values())

    cols = st.columns([3, 1.5, 1.5, 1.5, 1.5, 1.2])
    with cols[0]:
        role_label = "ADMIN MANAGER" if st.session_state.is_admin_session else "CUSTOMER"
        st.markdown(f"**Suhas Store** · `{user_row[1]}` (`{role_label}`)")
    with cols[1]:
        if st.button("🛍️ Products", use_container_width=True):
            st.session_state.active_view = "storefront"
            st.rerun()
    with cols[2]:
        if st.button(f"🛒 Cart ({cart_count})", use_container_width=True):
            if cart_count > 0:
                start_cart_checkout()
            else:
                set_banner("info", "Your cart is empty. Click Add to Cart on any product.")
            st.rerun()
    with cols[3]:
        if st.button("📦 My Orders", use_container_width=True):
            st.session_state.active_view = "my_orders"
            st.rerun()
    with cols[4]:
        if st.session_state.is_admin_session:
            if st.button("⚙️ Admin Studio", use_container_width=True):
                st.session_state.active_view = "admin"
                st.rerun()
        else:
            if st.button("🔐 Login Status", use_container_width=True):
                st.session_state.active_view = "login"
                st.rerun()
    with cols[5]:
        if st.button("Logout", use_container_width=True):
            logout_user()
            st.rerun()
    st.divider()


def view_login():
    # Check if the user is ALREADY logged in
    if st.session_state.user is not None:
        u = st.session_state.user
        st.success(f"You are already logged in as **{u[1]}** (User ID: `{u[0]}`).")
        col_a, col_b, col_c = st.columns(3)
        with col_a:
            if st.button("Continue to Products", type="primary", use_container_width=True):
                st.session_state.active_view = "storefront"
                st.rerun()
        with col_b:
            if st.session_state.is_admin_session and st.button("Open Admin Studio", use_container_width=True):
                st.session_state.active_view = "admin"
                st.rerun()
        with col_c:
            if st.button("Log Out / Switch Account", use_container_width=True):
                logout_user()
                st.rerun()
        return

    st.title("Welcome to Suhas Store")
    st.caption("Please sign in to browse products, add items to your cart, and place orders.")

    mode = st.radio(
        "Choose Sign-In Mode",
        ["Customer Login", "Register New Customer", "Admin / Manager Login (Suhas K)"],
        horizontal=True,
    )

    if mode == "Customer Login":
        with st.container(border=True):
            st.subheader("Customer Sign In")
            with st.form("customer_login_form"):
                username = st.text_input("Username")
                password = st.text_input("Password", type="password")
                submitted = st.form_submit_button("Sign In", type="primary")
                if submitted:
                    existing = auth_svc.login_user(username.strip(), password)
                    if existing:
                        st.session_state.user = existing
                        st.session_state.is_admin_session = (
                            existing[1] == ADMIN_USERNAME
                            and auth_svc.authenticate(ADMIN_USERNAME, ADMIN_PASSWORD)
                        )
                        st.session_state.active_view = "storefront"
                        set_banner("success", f"Welcome back, {existing[1]}!")
                        st.rerun()
                    else:
                        st.error("Invalid username or password.")

    elif mode == "Register New Customer":
        with st.container(border=True):
            st.subheader("Create Customer Account")
            with st.form("register_customer_form"):
                r_user = st.text_input("Username")
                r_pass = st.text_input("Password", type="password")
                r_phone = st.text_input("10-digit Phone Number", max_chars=10)
                r_sub = st.form_submit_button("Register & Enter Store", type="primary")
                if r_sub:
                    if not r_user.strip() or not r_pass:
                        st.error("Username and password are required.")
                    elif not (len(r_phone.strip()) == 10 and r_phone.strip().isdigit()):
                        st.error("Phone number must be exactly 10 digits.")
                    elif auth_svc.register_user(r_user.strip(), r_pass, r_phone.strip()):
                        logged_in = auth_svc.login_user(r_user.strip(), r_pass)
                        st.session_state.user = logged_in
                        st.session_state.is_admin_session = False
                        st.session_state.active_view = "storefront"
                        set_banner("success", f"Account created! Welcome, {r_user.strip()}.")
                        st.rerun()
                    else:
                        st.error("That username is already taken.")

    else:
        # Distinct Admin / Manager Login UI
        st.markdown('<span class="admin-badge">RESTRICTED MANAGER PORTAL</span>', unsafe_allow_html=True)
        with st.container(border=True):
            st.subheader("Admin Console Authentication")
            st.caption("Restricted exclusively to **Suhas K** (`suhas_k`) for product & order management.")
            with st.form("admin_login_form"):
                adm_user = st.text_input("Admin Username", placeholder="suhas_k")
                adm_pass = st.text_input("Admin Password", type="password")
                adm_sub = st.form_submit_button("Authenticate as Admin", type="primary")
                if adm_sub:
                    if adm_user.strip() == ADMIN_USERNAME and auth_svc.authenticate(adm_user.strip(), adm_pass):
                        adm_row = auth_svc.login_user(adm_user.strip(), adm_pass)
                        st.session_state.user = adm_row
                        st.session_state.is_admin_session = True
                        st.session_state.active_view = "admin"
                        set_banner("success", "Admin authenticated. Welcome to Suhas K's Admin Studio.")
                        st.rerun()
                    else:
                        st.error("Unauthorized: Admin credentials are invalid.")


def view_storefront():
    st.markdown(
        """
        <div class="hero-box">
            <h2 style="margin:0 0 4px 0;">Featured Products</h2>
            <p style="margin:0;color:#475569;">Add items to your cart or click <strong>Buy Now</strong> to pick your delivery location on the map.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    products_list = prod_svc.get_all_products()
    if not products_list:
        st.info("No products have been added to the catalog yet.")
        if st.session_state.is_admin_session:
            if st.button("Go to Admin Studio to Add Products"):
                st.session_state.active_view = "admin"
                st.rerun()
        return

    search_col, brand_col = st.columns([3, 1])
    with search_col:
        query = st.text_input("Search products", placeholder="Search by name or description...").strip().lower()
    with brand_col:
        brands = ["All Brands"] + sorted({p[2] for p in products_list if p[2]})
        selected_brand = st.selectbox("Brand", brands)

    filtered = [
        p for p in products_list
        if (not query or query in (p[1] or "").lower() or query in (p[6] or "").lower())
        and (selected_brand == "All Brands" or p[2] == selected_brand)
    ]

    if not filtered:
        st.warning("No matching products found.")
        return

    grid_cols = st.columns(3)
    for idx, p in enumerate(filtered):
        p_id, p_name, p_brand, p_price, p_disc, _, p_desc, p_img = p
        unit_price = effective_unit_price(p)
        with grid_cols[idx % 3]:
            with st.container(border=True):
                if p_img:
                    st.image(p_img, use_container_width=True)
                st.markdown(f"### {p_name}")
                if p_brand:
                    st.caption(f"Brand: {p_brand}")
                if p_disc and float(p_disc) > 0:
                    st.markdown(
                        f'<span class="price-tag">₹{unit_price:.2f}</span>'
                        f'<span class="strike-price">₹{float(p_price):.2f}</span>'
                        f'<span class="disc-pill">{float(p_disc):.0f}% OFF</span>',
                        unsafe_allow_html=True,
                    )
                else:
                    st.markdown(f'<span class="price-tag">₹{unit_price:.2f}</span>', unsafe_allow_html=True)

                if p_desc:
                    st.write(p_desc)

                qty = st.number_input("Qty", min_value=1, max_value=50, value=1, step=1, key=f"qty_{p_id}")
                c1, c2 = st.columns(2)
                with c1:
                    if st.button("Add to Cart", key=f"cart_btn_{p_id}", use_container_width=True):
                        add_to_cart(p_id, int(qty))
                        set_banner("success", f"Added {int(qty)} × {p_name} to cart.")
                        st.rerun()
                with c2:
                    if st.button("Buy Now", key=f"buy_btn_{p_id}", type="primary", use_container_width=True):
                        start_buy_now(p_id, int(qty))
                        st.rerun()


def render_buying_map():
    """Rendered ONLY during buying/checkout so users can pick their map address."""
    st.markdown("### Select Delivery Location on Map")
    st.caption("Click anywhere on the map to move your delivery marker, or fine-tune coordinates below.")

    c_lat, c_lng = st.columns(2)
    with c_lat:
        lat_val = st.number_input("Latitude", value=float(st.session_state.map_lat), format="%.6f", key="buy_lat")
    with c_lng:
        lng_val = st.number_input("Longitude", value=float(st.session_state.map_lng), format="%.6f", key="buy_lng")

    if lat_val != st.session_state.map_lat or lng_val != st.session_state.map_lng:
        st.session_state.map_lat = lat_val
        st.session_state.map_lng = lng_val

    m = folium.Map(location=[st.session_state.map_lat, st.session_state.map_lng], zoom_start=15)
    folium.Marker(
        [st.session_state.map_lat, st.session_state.map_lng],
        popup="Delivery Pin",
        tooltip="Click map to change pin",
        icon=folium.Icon(color="red", icon="home"),
    ).add_to(m)
    m.add_child(folium.LatLngPopup())

    map_out = st_folium(m, width=760, height=380, key="checkout_delivery_map")
    if map_out and map_out.get("last_clicked"):
        new_lat = round(float(map_out["last_clicked"]["lat"]), 6)
        new_lng = round(float(map_out["last_clicked"]["lng"]), 6)
        if new_lat != st.session_state.map_lat or new_lng != st.session_state.map_lng:
            st.session_state.map_lat = new_lat
            st.session_state.map_lng = new_lng
            st.rerun()

    addr_text = st.text_input(
        "House / Flat / Street / Landmark Details",
        value=st.session_state.street_address,
        placeholder="e.g., Flat 4B, 12th Cross, Koramangala, Bengaluru",
    )
    st.session_state.street_address = addr_text.strip()

    pin_str = f"Map Pin: ({st.session_state.map_lat:.6f}, {st.session_state.map_lng:.6f})"
    final_address = f"{st.session_state.street_address} | {pin_str}" if st.session_state.street_address else pin_str
    st.info(f"**Delivery Address:** {final_address}")
    return final_address


def view_checkout():
    st.header("Checkout & Delivery Map")
    if not st.session_state.user:
        st.session_state.active_view = "login"
        st.rerun()

    prod_map = get_product_map()
    valid_items = [(pid, qty) for pid, qty in st.session_state.checkout_items if pid in prod_map and qty > 0]

    if not valid_items:
        st.warning("No items selected for purchase.")
        if st.button("Back to Products"):
            st.session_state.active_view = "storefront"
            st.rerun()
        return

    st.subheader("Order Summary")
    grand_total = 0.0
    for pid, qty in valid_items:
        p_row = prod_map[pid]
        unit_p = effective_unit_price(p_row)
        line_total = round(unit_p * qty, 2)
        grand_total = round(grand_total + line_total, 2)
        st.write(f"- **{p_row[1]}** × `{qty}` @ ₹{unit_p:.2f} = **₹{line_total:.2f}**")

    st.markdown(f"### Total Payable: ₹{grand_total:.2f}")
    st.divider()

    # Map is shown exclusively during buying/checkout
    delivery_address = render_buying_map()

    col_confirm, col_back = st.columns([2, 1])
    with col_confirm:
        if st.button("Confirm & Place Order", type="primary", use_container_width=True):
            user_id = st.session_state.user[0]
            all_ok = True
            for pid, qty in valid_items:
                res = order_svc.place_order(user_id, pid, qty, delivery_address)
                if "successfully" not in res.lower():
                    all_ok = False
                    st.error(res)

            if all_ok:
                # Remove bought items from cart if present
                for pid, _ in valid_items:
                    st.session_state.cart.pop(pid, None)
                st.session_state.checkout_items = []
                st.session_state.active_view = "my_orders"
                set_banner("success", "Your order has been placed successfully!")
                st.rerun()

    with col_back:
        if st.button("Continue Shopping", use_container_width=True):
            st.session_state.active_view = "storefront"
            st.rerun()


def view_my_orders():
    st.header("My Orders")
    if not st.session_state.user:
        st.session_state.active_view = "login"
        st.rerun()

    user_id = st.session_state.user[0]
    rows = order_svc.get_user_orders(user_id)
    if isinstance(rows, str):
        st.info(rows)
        return

    prod_map = get_product_map()
    for r in rows:
        # Schema: id, user_id, product_id, quantity, total_price, order_date, address
        o_id, _, p_id, qty, total, o_date, addr = r
        p_name = prod_map[p_id][1] if p_id in prod_map else f"Product #{p_id}"
        with st.container(border=True):
            c1, c2 = st.columns([4, 1])
            with c1:
                st.markdown(f"**Order #{o_id}** · {p_name} × `{qty}` · **₹{float(total):.2f}**")
                st.caption(f"Date: {o_date} | Address: {addr}")
            with c2:
                if st.button("Cancel Order", key=f"cancel_ord_{o_id}", use_container_width=True):
                    msg = order_svc.cancel_order(o_id, user_id)
                    set_banner("info", msg)
                    st.rerun()


def view_admin_studio():
    if not (st.session_state.user and st.session_state.is_admin_session):
        st.error("Access Denied: Only **suhas_k** can access the Admin Studio.")
        if st.button("Go to Admin Login"):
            st.session_state.active_view = "login"
            st.rerun()
        return

    st.markdown('<span class="admin-badge">SUHAS K · ADMIN STUDIO</span>', unsafe_allow_html=True)
    st.title("Admin Product & Order Manager")

    tab_add, tab_edit, tab_orders = st.tabs(["➕ Add Product", "✏️ Edit / Remove Products", "📋 All Store Orders"])

    with tab_add:
        with st.form("admin_add_product_form", clear_on_submit=True):
            name = st.text_input("Product Name*")
            brand = st.text_input("Brand")
            col1, col2 = st.columns(2)
            with col1:
                price = st.number_input("Base Price (₹)*", min_value=0.0, value=499.0, step=10.0)
            with col2:
                discount = st.number_input("Discount (%)", min_value=0.0, max_value=100.0, value=0.0, step=1.0)
            description = st.text_area("Description")
            image_file = st.file_uploader("Upload Product Image", type=["png", "jpg", "jpeg", "webp"])
            submitted = st.form_submit_button("Publish Product", type="primary")

            if submitted:
                if not name.strip():
                    st.error("Product name cannot be empty.")
                else:
                    img_bytes = image_file.getvalue() if image_file is not None else None
                    prod_svc.add_product(
                        name=name.strip(),
                        price=float(price),
                        description=description.strip(),
                        brand=brand.strip(),
                        image=img_bytes,
                        discount=float(discount),
                    )
                    st.success(f"Added product: **{name.strip()}**")

    with tab_edit:
        all_prods = prod_svc.get_all_products()
        if not all_prods:
            st.info("No products in catalog.")
        for p in all_prods:
            p_id, p_name, p_brand, p_price, p_disc, p_present, p_desc, _ = p
            with st.container(border=True):
                st.markdown(f"**#{p_id} — {p_name}** ({p_brand or 'No Brand'}) · Price: ₹{float(p_price):.2f} · Discount: {float(p_disc):.1f}%")
                c1, c2, c3 = st.columns([2, 2, 1])
                with c1:
                    field = st.selectbox(
                        "Field",
                        ["name", "product_price", "product_discount", "product_description"],
                        key=f"adm_field_{p_id}",
                    )
                with c2:
                    new_val = st.text_input("New Value", key=f"adm_val_{p_id}")
                with c3:
                    st.write("")
                    st.write("")
                    if st.button("Save", key=f"adm_save_{p_id}", use_container_width=True):
                        try:
                            prod_svc.update_product(p_id, field, new_val)
                            st.success("Product updated.")
                            st.rerun()
                        except Exception as e:
                            st.error(str(e))

                if st.button(f"Remove Product #{p_id}", key=f"adm_del_{p_id}"):
                    prod_svc.remove_product(p_id)
                    st.warning(f"Removed product #{p_id}")
                    st.rerun()

    with tab_orders:
        class ManagerAccount:
            username = ADMIN_USERNAME
            password = ADMIN_PASSWORD

        # Ensure orders.py passes manager_user.username, manager_user.password to authenticate()
        with order_svc.get_connection() as conn:
            all_ord = conn.execute("SELECT * FROM orders ORDER BY id DESC").fetchall()

        if not all_ord:
            st.info("No orders placed in the system yet.")
        else:
            st.dataframe(
                [
                    {
                        "Order ID": r[0],
                        "User ID": r[1],
                        "Product ID": r[2],
                        "Quantity": r[3],
                        "Total (₹)": r[4],
                        "Order Date": r[5],
                        "Address": r[6],
                    }
                    for r in all_ord
                ],
                use_container_width=True,
            )


show_banner()

# Enforce login screen first when unauthenticated
if st.session_state.user is None:
    view_login()
else:
    render_top_nav()
    current_view = st.session_state.active_view
    if current_view == "login":
        view_login()
    elif current_view == "checkout":
        view_checkout()
    elif current_view == "my_orders":
        view_my_orders()
    elif current_view == "admin":
        view_admin_studio()
    else:
        view_storefront()