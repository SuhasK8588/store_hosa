import sqlite3
from login import Path, login
from product import product
class orders:
    def __init__(self,auth_user=None):
        self.db_name = str(Path(__file__).resolve().parent / "orders.db")
        self.auth_user= auth_user if auth_user is not None else login()
        self.create_table()
    def get_connection(self):
        return sqlite3.connect(self.db_name)
    def create_table(self):
        with self.get_connection() as conn:
            conn.execute('''CREATE TABLE IF NOT EXISTS orders(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                product_id INTEGER NOT NULL,
                quantity INTEGER NOT NULL,
                total_price REAL NOT NULL,
                order_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                delivery_status TEXT DEFAULT 'Pending',
                address TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES USERS(id),
                FOREIGN KEY (product_id) REFERENCES products(id)
                
            )''')
    def input_address(self,pin_code,city,state,country,phone_number,
                      alternate_number,landmark,name):
        address=f"{name}, {landmark}, {city}, {state}, {country} - {pin_code},Phone: {phone_number} , Alternate: {alternate_number}"
        
        return address
    
        
    def place_order(self, user_id, product_id, quantity,address):
        products_db_path = str(Path(__file__).resolve().parent / "products.db")
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("ATTACH DATABASE ? AS prod_db", (products_db_path,))
            try:
                cursor.execute(
                    "SELECT product_price, discount FROM prod_db.products WHERE id=?",
                    (product_id,),
                )
                row = cursor.fetchone()
                if not row:
                    return "product not found"

                product_price, discount = row
                unit_price = product_price - (product_price * (discount or 0.0) / 100.0)
                total_price = round(unit_price * int(quantity), 2)

                cursor.execute(
                    """
                    INSERT INTO orders(user_id, product_id, quantity, total_price, address)
                    VALUES(?, ?, ?, ?, ?)
                    """,
                    (user_id, product_id, int(quantity), total_price, address),
                )
                return "your order has been placed successfully"
            finally:
                cursor.execute("DETACH DATABASE prod_db")
    def get_user_orders(self,user_id):
        with self.get_connection() as conn:
            cursor=conn.cursor()
            cursor.execute('''SELECT * FROM orders WHERE user_id=?''',(user_id,))
            
            user=cursor.fetchall()
            if user:
                return user
            return ("no orders placed yet or found")
    def get_all_orders(self,manager_user):
        if self.auth_user.authenticate(manager_user.username=="suhas_k",manager_user.password=="Suhas@123"):
            with self.get_connection() as conn:
                cursor=conn.cursor()
                cursor.execute('''SELECT * FROM orders''')
                user=cursor.fetchall()
                if user:
                    return user
                return ("no orders placed yet or found")
    def cancel_order(self,order_id,user_id):
        with self.get_connection() as conn:
            cursor=conn.cursor()
            cursor.execute('''SELECT * FROM orders WHERE id=? AND user_id=?''',(order_id,user_id))
            order=cursor.fetchall()
            if order:
                cursor.execute('''DELETE FROM orders WHERE id=? and user_id=?''',(order_id,user_id))
                return("order cancelled successfully")
            return("order not found or you are not authorized to cancel this order")
        
                           
        
            
        
                           
        
            
