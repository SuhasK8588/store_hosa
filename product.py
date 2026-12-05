from login import login
import sqlite3
from pathlib import Path

class product:
    def __init__(
    self,
    product_name="",
    product_price=0.0,
    product_description="",
    product_brand="",
    product_image=None,
    discount=0.0,
):
        self.db_name = str(Path(__file__).resolve().parent / "products.db")
        self.create_table()
    def create_table(self):
        conn=sqlite3.connect(self.db_name)
        cursor=conn.cursor()
        cursor.execute('''CREATE TABLE IF NOT EXISTS products(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_name TEXT NOT NULL,
            product_brand TEXT,
            product_price REAL NOT NULL,
            discount REAL NOT NULL,
            present_price REAL,
            product_description TEXT,
            product_image blob
        )''')
        conn.commit()
        conn.close()
    def add_product(self,name,price,description,brand,image,discount):
        conn=sqlite3.connect(self.db_name)
        cursor=conn.cursor()
        present_price=price-(price*discount/100)
        cursor.execute('''INSERT INTO products(product_name,product_brand,product_price,discount,present_price,product_description,product_image) VALUES(?,?,?,?,?,?,?)'''
                       ,(name,brand,price,discount,present_price,description,image))
        conn.commit()
        conn.close()
    def get_all_products(self):
        conn=sqlite3.connect(self.db_name)
        cursor=conn.cursor()
        cursor.execute('''SELECT * FROM products''')
        products=cursor.fetchall()
        conn.close()
        return products
    def remove_product(self,product_id):
        conn=sqlite3.connect(self.db_name)
        cursor=conn.cursor()
        cursor.execute('''DELETE FROM products WHERE id=?''',(product_id,))
        conn.commit()
        conn.close()
    def update_product(self, product_id, what, new_value):
        conn = sqlite3.connect(self.db_name)
        cursor = conn.cursor()

        try:
            if what == "name":
                cursor.execute(
                    "UPDATE products SET product_name = ? WHERE id = ?",
                    (new_value, product_id),
                )
            elif what == "product_price":
                new_price = float(new_value)
                row = cursor.execute(
                    "SELECT discount FROM products WHERE id = ?",
                    (product_id,),
                ).fetchone()
                if row is not None:
                    discount = row[0]
                    present_price = new_price - (new_price * discount / 100)
                    cursor.execute(
                        "UPDATE products SET product_price = ?, present_price = ? WHERE id = ?",
                        (new_price, present_price, product_id),
                    )
            elif what == "product_discount":
                new_discount = float(new_value)
                if new_discount < 0 or new_discount > 100:
                    raise ValueError("Discount must be between 0 and 100.")
                else:
                    row = cursor.execute(
                    "SELECT product_price FROM products WHERE id = ?",
                    (product_id,),
                ).fetchone()
                    if row is not None:
                        product_price = row[0]
                        present_price = product_price - (product_price * new_discount / 100)
                        cursor.execute(
                            "UPDATE products SET discount = ?, present_price = ? WHERE id = ?",
                            (new_discount, present_price, product_id),
                        )
            elif what == "product_description":
                new_value = new_value.strip()
                cursor.execute(
                    "UPDATE products SET product_description = ? WHERE id = ?",
                    (new_value, product_id),
                )
            else:
                raise ValueError("Unknown product field")

            conn.commit()
        finally:
            conn.close()
    